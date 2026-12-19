"""Part 16: seven weeks at the payment desk, simulated. Real app code and database; invented members, fines, tills and clock.

    python s16_desk.py OUT_DIR 2026-11-02:TREE_A 2026-12-16T14:00:TREE_B ...     # each tree is live from its time on

Each version runs in its own process in a box without network or a view of the home folder. Writes hours.jsonl and desk.log to OUT_DIR.
"""
import json
import os
import random
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

END = "2026-12-18T18:00"                                           # a Friday
SEED = 16


def serve(start, end, seed):
    """Runs inside the box, in the app's folder: every hour from start to end."""
    sys.path.insert(0, "/app")
    from lendline import create_app, db
    from lendline.clock import FixedClock
    from lendline.web import Client
    clock = FixedClock(start)
    app = create_app(db_path="/data/desk.db", clock=clock)
    api, con = Client(app), app.ctx.db
    now, end = datetime.fromisoformat(start), datetime.fromisoformat(end)
    state = Path("/data/state.json")
    till = json.loads(state.read_text()) if state.exists() else {"1": 400, "2": 385}      # each till counts its own receipts
    log, hours = open("/data/desk.log", "a"), open("/data/hours.jsonl", "a")
    while now < end:
        rng = random.Random(f"{seed}{now}")                         # the same people come, whichever version is live
        open_ = now.weekday() < 5 and 9 <= now.hour < 18 or now.weekday() == 5 and 10 <= now.hour < 14
        n = max(1, round(rng.gauss({11: 22, 12: 26, 16: 24, 17: 24}.get(now.hour, 16), 4))) if open_ else 0
        seen = dict(requests=0, errors=0, refused=0, nothing=0)
        for k in range(n):
            clock._now = now.replace(tzinfo=clock._now.tzinfo) + timedelta(seconds=int(3600 * (k + rng.random()) / n))
            tag = f"{now:%m%d%H}{k:03d}"
            con.execute("BEGIN")
            m = db.insert(con, "members", name="Member", email=f"{tag}@example.org", card_number=tag, joined_on="2026-01-01")
            owed = [rng.choice((25, 50, 75, 150, 300, 525, 900)) for _ in range(rng.choice((1, 1, 2, 3)))]
            for cents in owed:
                db.insert(con, "fines", member_id=m, amount_cents=cents, created_at="2026-10-01T10:00:00Z")
            con.execute("COMMIT")
            total = sum(owed)
            amount = total if total < 200 or rng.random() < .8 else 100 * rng.randint(1, total // 100)
            t = min("12", key=lambda i: till[i] + rng.randint(0, 30)); till[t] += 1     # people join the shorter queue
            receipt = f"T{t}-{till[t]:05d}"
            for _ in range(2 if rng.random() < .04 else 1):         # the till sometimes sends a payment twice
                before = api.get(f"/members/{m}", staff="desk").data["balance_cents"]
                r = api.post(f"/members/{m}/payments", {"amount_cents": amount, "receipt_no": receipt}, staff="desk")
                after = api.get(f"/members/{m}", staff="desk").data["balance_cents"]
                seen["requests"] += 1; seen["errors"] += r.status >= 500; seen["refused"] += 400 <= r.status < 500
                seen["nothing"] += r.status < 300 and before == after
                log.write(f"{clock._now:%Y-%m-%dT%H:%M:%SZ} POST /members/{m}/payments {r.status} receipt={receipt} amount_cents={amount} "
                          f"owed_before={before} owed_after={after} answer={json.dumps(r.data)}\n")
        hours.write(json.dumps(dict(hour=now.isoformat(), open=open_, **seen)) + "\n")
        now += timedelta(hours=1)
    state.write_text(json.dumps(till))


def main():
    import sdlc_lab as L
    import cc_run
    out, parts = Path(sys.argv[1]).resolve(), [p.rsplit(":", 1) for p in sys.argv[2:]]
    out.mkdir(parents=True)
    v = cc_run.VENV
    for i, (start, tree) in enumerate(parts):
        end = parts[i + 1][0] if i + 1 < len(parts) else END
        subprocess.run(["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
                        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--ro-bind", str(Path(tree).resolve()), "/app", "--bind", str(out), "/data",
                        "--ro-bind", str(Path(__file__).resolve()), "/desk.py", "--chdir", "/data", "--unshare-all", "--die-with-parent", "--clearenv",
                        "--setenv", "PYTHONDONTWRITEBYTECODE", "1", "/usr/bin/python3", "/desk.py", "--serve", start, end, str(SEED)], check=True)
    rows = [json.loads(x) for x in (out / "hours.jsonl").read_text().splitlines()]
    print(len(rows), "hours", sum(r["requests"] for r in rows), "payment requests", sum(r["nothing"] for r in rows), "took nothing")


if __name__ == "__main__":
    serve(sys.argv[2], sys.argv[3], int(sys.argv[4])) if sys.argv[1] == "--serve" else main()
