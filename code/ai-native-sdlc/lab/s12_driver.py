"""Runs one version of Lendline through a stretch of simulated traffic. Started by s12_world.py, one process a version.

    python s12_driver.py CODE_DIR DB STATE.json OUT.jsonl FROM_HOUR TO_HOUR [OUTSIDE FROM]

Real: the app's code, SQLite and its locks, HTTP to a small catalogue server on localhost, four copies of the app on
one database. Simulated: the traffic, the clock, the catalogue's response times, and the time a query takes (counted in
SQLite steps). Hours count from Monday 23 November 2026, 00:00 UTC, and may have a fraction.
"""
import heapq
import json
import logging
import math
import random
import sqlite3
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

ZERO = datetime(2026, 11, 23, tzinfo=timezone.utc)
MEMBERS, WORKS, COPIES = 3000, 4000, 12000
US_PER_STEP = 2.0                       # a slow shared disk
KINDS = [("loans", 28), ("member", 14), ("history", 9), ("copy", 30), ("holds", 5), ("overdue", 7), ("fines", 5),
         ("place_hold", 2.5), ("cancel_hold", 0.3), ("pay", 0.7), ("borrow", 3.4), ("collect", 0.8), ("return", 3.3)]


def season(t):
    """Requests an hour. The library is at UTC-5 and opens 09:00 to 20:00; the app works all day."""
    h, dow = (t - 5) % 24, int((t - 5) // 24) % 7
    level = 25 + 620 * math.exp(-((h - 11.5) / 2.8) ** 2) + 760 * math.exp(-((h - 17.5) / 2.4) ** 2)
    return level * (0.35 if dow == 6 else 0.8 if dow == 5 else 1.0)


class World:
    def __init__(self, code, db, a, b, outside, since):
        self.a, self.b, self.outside, self.since, self.t = a, b, outside, since, a
        self.steps, self.lines, self.reqs, self.calls, self.n, self.busy = 0, [], [], [], 0, set()
        self.seed = json.load(open(sys.argv[3]))["seed"]
        self.queue, self.seq = [], 0
        sys.path.insert(0, code)
        import lendline.catalogue, lendline.jobs
        from lendline import create_app
        from lendline.clock import Clock
        from lendline.web import Client
        world = self

        class Virtual(Clock):
            def now(self):
                return ZERO + timedelta(hours=world.t)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.catalogue())
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        lendline.catalogue.Catalogue.__init__.__defaults__ = (f"http://127.0.0.1:{self.server.server_port}", 21600, 0.4)
        lendline.catalogue.time = SimpleNamespace(time=lambda: self.t * 3600)
        if hasattr(lendline.jobs, "time"):
            lendline.jobs.time = SimpleNamespace(sleep=self.sleep)
        handler = logging.Handler()
        handler.emit = lambda r: self.lines.append((self.t, "app", f"{r.levelname} {r.name}: {r.getMessage()}"))
        logging.getLogger("lendline").addHandler(handler)
        logging.getLogger("lendline").setLevel(logging.INFO)
        self.apps = []
        for _ in range(4):
            app = create_app(db, clock=Virtual())
            c = app.ctx.db
            c.execute("PRAGMA busy_timeout = 0"); c.execute("PRAGMA synchronous = OFF")
            c.set_progress_handler(self.tick, 100)
            self.apps.append(Client(app))
        self.own = sqlite3.connect(db, isolation_level=None)

    def tick(self):
        self.steps += 100

    def catalogue(self):
        world = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_GET(self):
                ids = self.path.split("ids=")[1].split(",")
                r = random.Random(f"{world.seed}-{world.n}-{len(world.calls)}")
                slow = world.outside == "slow_catalogue" and world.t >= world.since
                ms = r.lognormvariate(math.log(1150 if slow else 85), 0.45) + 2 * len(ids)
                if r.random() < 0.003:                  # now and then no answer at all
                    ms = 2000.0
                world.calls.append((world.t, len(ids), min(ms, 2000.0)))
                if ms >= 2000:                          # longer than the client waits
                    time.sleep(0.5)
                    self.close_connection = True
                    return
                body = json.dumps([{"work_id": i, "title": f"Title {i}", "author": f"Author {i}"} for i in ids]).encode()
                cut = r.random() < 0.004                # now and then a reply breaks off
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body[:len(body) // 2] if cut else body)
                self.close_connection = cut
        return Handler

    def push(self, t, kind, r, member=None):
        self.seq += 1
        heapq.heappush(self.queue, (t, self.seq, kind, r, member))

    def arrivals(self):
        names, weights = zip(*KINDS)
        for h in range(int(self.a), math.ceil(self.b)):
            r = random.Random(f"{self.seed}-{h}")
            for _ in range(int(r.gauss(season(h + 0.5), season(h + 0.5) ** 0.5))):
                t, kind, s = h + r.random(), r.choices(names, weights)[0], r.random()
                if self.a <= t < self.b:
                    self.push(t, kind, random.Random(s))
            if h % 24 == 14 and not (self.outside == "no_jobs" and h >= self.since):
                for k, job in enumerate(("expire-holds", "reminders", "overdue-notices")):
                    for minute in (0, 30):
                        t = h + (minute + 0.05 + 0.02 * k) / 60
                        if self.a <= t < self.b:
                            self.push(t, "job:" + job, r)
            if self.outside == "one_caller" and h >= self.since:
                for i in range(1900):
                    t = h + (i + r.random()) / 1900
                    if self.a <= t < self.b:
                        self.push(t, "walk", r, 1 + int((t - self.since) * 1900))

    def one(self, sql, *a):
        return self.own.execute(sql, a).fetchone()

    def send(self, method, path, body=None, member=None, staff=None):
        k = self.n % 4
        while k in self.busy:
            k = (k + 1) % 4
        self.n += 1
        self.busy.add(k)
        t0, steps, calls, self.slept = self.t, self.steps, len(self.calls), 0.0
        nlines = len(self.lines)
        reply = self.apps[k].call(method, path, body, member=member, staff=staff)
        self.busy.discard(k)
        ms = 6 + (self.steps - steps) * US_PER_STEP / 1000 + sum(c[2] for c in self.calls[calls:]) + (self.t - t0) * 3.6e6
        if self.t == t0 and any("database is locked" in l[2] for l in self.lines[nlines:]):
            ms += 5000                                  # it waited for the lock first
        who = f"member={member}" if member is not None else f"staff={staff}"
        self.lines.append((self.t, "gateway", f"{method} {path} {who} {reply.status} {ms:.0f}ms"))
        self.reqs.append((t0, reply.status, ms, len(self.calls) - calls))
        return reply

    def sleep(self, seconds):
        """time.sleep as the app sees it: the world goes on, served by the other copies."""
        end = self.t + seconds / 3600
        while self.queue and self.queue[0][0] <= end:
            self.step()
        self.t = end

    def step(self):
        t, _, kind, r, extra = heapq.heappop(self.queue)
        self.t = max(self.t, t)
        m = 1 + int(MEMBERS * r.random() ** 1.6)
        if kind.startswith("job:"):
            return self.send("POST", "/jobs/" + kind[4:], {}, staff="scheduler")
        if kind == "walk":
            return self.send("GET", f"/copies/{extra}", member=2417)
        if kind == "poll":
            m, until = extra
            reply = self.send("GET", f"/members/{m}/holds", member=m)
            wait = max(reply.data.get("refresh_ms", 30000), 1000) / 3.6e6 if reply.status == 200 else 30 / 3600
            if self.t + wait < until:
                self.push(self.t + wait, "poll", r, (m, until))
            return
        hot = 1 + int(MEMBERS * r.random() ** 5)          # a few members open their loans page all the time
        simple = dict(loans=f"/members/{hot}/loans", member=f"/members/{m}", fines=f"/members/{m}/fines",
                      history=f"/members/{m}/history", copy=f"/copies/{1 + int(COPIES * r.random() ** 8)}")
        if kind in simple:
            return self.send("GET", simple[kind], member=hot if kind == "loans" else m)
        if kind == "holds":
            return self.push(self.t, "poll", r, (m, self.t + r.expovariate(1 / 2.5) / 60))
        if kind == "overdue":
            return self.send("GET", "/reports/overdue", staff=f"s{1 + int(6 * r.random())}")
        if kind == "place_hold":
            return self.send("POST", "/holds", dict(member_id=m, work_id=f"w{1 + int(WORKS * r.random() ** 2)}"), member=m)
        if kind == "pay":
            f = self.one("SELECT id, amount_cents - paid_cents, member_id FROM fines WHERE paid_cents < amount_cents ORDER BY id LIMIT 1 OFFSET ?", int(40 * r.random()))
            return f and self.send("POST", f"/fines/{f[0]}/pay", dict(amount_cents=f[1]), staff="s2")
        if kind == "cancel_hold":
            h = self.one("SELECT id, member_id FROM holds WHERE status = 'waiting' ORDER BY id LIMIT 1 OFFSET ?", int(200 * r.random()))
            return h and self.send("DELETE", f"/holds/{h[0]}", member=h[1])
        local = (self.t - 5) % 24
        if not 9 <= local < 20 or int((self.t - 5) // 24) % 7 == 6:
            return                                      # the rest happens at the desk
        if kind == "borrow":
            c = self.one("SELECT id FROM copies WHERE id >= ? AND status = 'available' ORDER BY id LIMIT 1", 1 + int(COPIES * r.random()))
            return c and self.send("POST", "/loans", dict(member_id=m, copy_id=c[0]), member=m)
        if kind == "collect":
            h = self.one("SELECT copy_id, member_id FROM holds WHERE status = 'ready' ORDER BY id LIMIT 1 OFFSET ?", int(60 * r.random()))
            return h and self.send("POST", "/loans", dict(member_id=h[1], copy_id=h[0]), member=h[1])
        day = (ZERO + timedelta(hours=self.t - 5)).date()
        x, pick = r.random(), r.random()
        if x < 0.72:                                    # most come back on the due date
            l = self.one("SELECT id FROM loans WHERE returned_at IS NULL AND due_on = ? ORDER BY id LIMIT 1 OFFSET ?", day.isoformat(), int(pick * 100))
        elif x < 0.86:
            l = self.one("SELECT id FROM loans WHERE returned_at IS NULL AND due_on < ? ORDER BY due_on DESC LIMIT 1 OFFSET ?", day.isoformat(), int(pick * 60))
        else:
            l = self.one("SELECT id FROM loans WHERE returned_at IS NULL AND due_on > ? ORDER BY due_on LIMIT 1 OFFSET ?", day.isoformat(), int(pick * 900))
        return l and self.send("POST", f"/loans/{l[0]}/return", {}, staff=f"s{1 + int(6 * r.random())}")

    def run(self):
        self.arrivals()
        while self.queue and self.queue[0][0] < self.b:
            self.step()
        self.server.shutdown()


def seed_db(path, code, seed):
    """The library as it stood on 23 November: members, copies, 60,000 old loans, open loans and holds."""
    sys.path.insert(0, code)
    from lendline import create_app
    db = create_app(path).ctx.db
    r = random.Random(seed)
    iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
    db.execute("PRAGMA synchronous = OFF"); db.execute("BEGIN")
    for i in range(1, MEMBERS + 1):
        db.execute("INSERT INTO members VALUES (?,?,?,?,?)", (i, f"Member {i}", f"m{i}@example.org", f"C{i:05d}", "2024-01-15"))
    for i in range(1, COPIES + 1):
        db.execute("INSERT INTO copies (id, work_id) VALUES (?,?)", (i, f"w{1 + (i * 7919) % WORKS}"))
    opening = lambda back: ZERO - timedelta(days=back) + timedelta(hours=14 + 11 * r.random())
    rows = []
    for _ in range(60000):
        b = opening(r.randint(40, 700))
        if (b - timedelta(hours=5)).weekday() != 6:
            rows.append((1 + int(MEMBERS * r.random() ** 1.6), r.randint(1, COPIES), b, b + timedelta(days=r.randint(3, 21))))
    for m, c, b, back in sorted(rows, key=lambda x: x[2]):
        db.execute("INSERT INTO loans (member_id, copy_id, borrowed_at, due_on, returned_at) VALUES (?,?,?,?,?)",
                   (m, c, iso(b), (b + timedelta(days=21)).date().isoformat(), iso(back)))
    copy, per = iter(r.sample(range(1, COPIES + 1), 9000)), {}
    for back in range(34, 0, -1):
        for _ in range(330 if back <= 21 else 14):
            b = opening(back)
            m = 1 + int(MEMBERS * r.random() ** 1.6)
            if (b - timedelta(hours=5)).weekday() == 6 or per.get(m, 0) >= 9 or (back <= 21 and r.random() < 0.15):
                continue
            per[m] = per.get(m, 0) + 1
            c = next(copy)
            db.execute("UPDATE copies SET status = 'on_loan' WHERE id = ?", (c,))
            db.execute("INSERT INTO loans (member_id, copy_id, borrowed_at, due_on) VALUES (?,?,?,?)", (m, c, iso(b), (b + timedelta(days=21)).date().isoformat()))
    for i in range(700):
        placed = ZERO - timedelta(days=60 * r.random())
        db.execute("INSERT INTO holds (member_id, work_id, placed_at) VALUES (?,?,?)", (r.randint(1, MEMBERS), f"w{1 + int(WORKS * r.random() ** 2)}", iso(placed)))
    for i in range(70):
        ready = ZERO - timedelta(days=1 + int(7 * r.random()))
        c = next(copy)
        db.execute("UPDATE copies SET status = 'on_hold_shelf' WHERE id = ?", (c,))
        db.execute("INSERT INTO holds (member_id, work_id, placed_at, status, copy_id, ready_on) SELECT ?, work_id, ?, 'ready', id, ? FROM copies WHERE id = ?",
                   (r.randint(1, MEMBERS), iso(ready - timedelta(days=30 * r.random())), ready.date().isoformat(), c))
    db.execute("COMMIT")


if __name__ == "__main__":
    if sys.argv[1] == "seed":
        seed_db(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    else:
        code, db, _, out, a, b = sys.argv[1:7]
        w = World(code, db, float(a), float(b), *(sys.argv[7], float(sys.argv[8])) if len(sys.argv) > 7 else (None, 0))
        w.run()
        with open(out, "a") as f:
            f.write(json.dumps(dict(a=w.a, b=w.b, reqs=w.reqs, calls=w.calls, lines=w.lines)) + "\n")
