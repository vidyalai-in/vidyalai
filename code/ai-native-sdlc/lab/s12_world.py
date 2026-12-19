"""Part 12, demo 2: build the incidents. Runs every case through the simulator and saves what an on-call agent would get.

    python s12_world.py prefix          two quiet weeks on the unchanged app, shared by all cases
    python s12_world.py case c01 ...    the week of each case: repository, metrics, log, alert, and the checks below

For each case the week is run twice with the same traffic: as it happened, and with the faulty change left out (or
without the outside cause). The case is accepted only if the alert fires in the first run and not in the second, and
if the app's tests pass at every deploy.
"""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import s12_cases as C

S12 = Path(__file__).resolve().parents[1] / "s12"
APP, CASES, WORLD = S12 / "app19", S12 / "cases", S12 / "world"
sys.path.insert(0, str(S12 / "template"))
import bands  # noqa: E402

DRIVER = Path(__file__).with_name("s12_driver.py")
ZERO = datetime(2026, 11, 23, tzinfo=timezone.utc)
MONDAY = 14 * 24                                    # 7 December, in hours from ZERO
MIN_SPREAD = {"error_rate": 0.001, "messages_queued": 15, "holds_expired": 5, "fines_charged": 2, "requests": 5, "p95_ms": 15, "catalogue_calls_per_request": 0.02}
COLUMNS = ["requests", "error_rate", "refused_rate", "p95_ms", "catalogue_calls_per_request", "catalogue_p95_ms",
           "messages_queued", "holds_expired", "fines_charged"]
iso = lambda h: (ZERO + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")


def apply(root, name, fault, number):
    title, edits = C.change(name, fault)
    for path, old, new in edits:
        path = path.format(n=number) if "{" in path else path
        p = root / path
        if old is None:
            p.write_text(new)
        else:
            s = p.read_text()
            assert s.count(old) == 1, (name, path, s.count(old), old[:60])
            p.write_text(s.replace(old, new))
    return title


def build(case, root, omit=False):
    """A git repository with one commit a deploy, and a copy of the code as it stood after each one."""
    spec = C.CASES[case]
    repo = root / "repo"
    shutil.copytree(APP, repo, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    git = lambda *a, when=None: subprocess.run(["git", "-C", str(repo), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid", *a],
        check=True, capture_output=True, text=True, env={**os.environ, **({"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when} if when else {})}).stdout
    git("init", "-q", "-b", "main"); git("add", "-A"); git("commit", "-qm", "Lendline 1.9.0", when="2026-11-20T10:00:00Z")
    out, r = [(None, shutil.copytree(repo, root / "v0", ignore=shutil.ignore_patterns(".git")), None)], random.Random(case)
    for i, (name, (d, h, m)) in enumerate(zip(spec["deploys"], spec["at"]), 1):
        live = MONDAY + d * 24 + h + m / 60
        if omit and name == "*":
            continue
        title = apply(repo, name, spec["fault"], 2 + i)
        git("add", "-A"); git("commit", "-qm", title, when=iso(live - r.uniform(0.4, 1.4)))
        out.append((live, shutil.copytree(repo, root / f"v{i}", ignore=shutil.ignore_patterns(".git")),
                    dict(version=f"1.9.{i}", live_at=iso(live), commit=git("rev-parse", "--short=8", "HEAD").strip(), title=title, fault=name == "*")))
    return repo, out


def drive(code, db, state, out, a, b, outside=None, since=0):
    cmd = [sys.executable, str(DRIVER), str(code), str(db), str(state), str(out), str(a), str(b)] + ([outside, str(since)] if outside else [])
    p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert p.returncode == 0, p.stderr[-3000:]


def prefix():
    shutil.rmtree(WORLD, ignore_errors=True); WORLD.mkdir()
    (WORLD / "state.json").write_text(json.dumps(dict(seed="prefix")))
    subprocess.run([sys.executable, str(DRIVER), "seed", str(WORLD / "base.db"), str(APP), "5"], check=True)
    drive(APP, WORLD / "base.db", WORLD / "state.json", WORLD / "prefix.jsonl", 0, MONDAY)
    shutil.copy(WORLD / "base.db", WORLD / "monday.db")


def read(*paths):
    reqs, calls, lines = [], [], []
    for p in paths:
        for l in open(p):
            d = json.loads(l); reqs += d["reqs"]; calls += d["calls"]; lines += map(tuple, d["lines"])
    return reqs, calls, lines


def p95(v):
    v = sorted(v)
    return round(v[min(int(0.95 * len(v)), len(v) - 1)]) if v else 0


def metrics(db, reqs, calls, hours):
    import sqlite3
    by = [[] for _ in range(hours)]; cat = [[] for _ in range(hours)]
    for t, status, ms, n in reqs:
        if t < hours: by[int(t)].append((status, ms, n))
    for t, _, ms in calls:
        if t < hours: cat[int(t)].append(ms)
    con = sqlite3.connect(db)
    count = lambda table: {h: n for h, n in con.execute(f"SELECT substr(created_at, 1, 13), COUNT(*) FROM {table} GROUP BY 1")}
    queued, fines = count("outbox"), count("fines")
    rows = []
    for h in range(hours):
        n = len(by[h]) or 1
        rows.append(dict(hour=iso(h), requests=len(by[h]), error_rate=round(sum(s >= 500 for s, _, _ in by[h]) / n, 4),
                         refused_rate=round(sum(400 <= s < 500 for s, _, _ in by[h]) / n, 4), p95_ms=p95([ms for _, ms, _ in by[h]]),
                         catalogue_calls_per_request=round(len(cat[h]) / n, 3), catalogue_p95_ms=p95(cat[h]),
                         messages_queued=queued.get(iso(h)[:13], 0), holds_expired=0, fines_charged=fines.get(iso(h)[:13], 0)))
    return rows


def fill_expired(rows, lines):
    for t, src, text in lines:
        m = re.search(r"job expire-holds.*'expired': (\d+)", text)
        if m and int(t) < len(rows):
            rows[int(t)]["holds_expired"] += int(m.group(1))


def alert(rows, metric, since):
    """The first hour from `since` on that the published bands.py puts above "none"."""
    v = [r[metric] for r in rows]
    for h in range(int(since), len(rows)):
        if metric == "messages_queued" and h % 24 == 14 and v[h] < bands.score(ZERO, v, h, None, 1)[1] / 5:     # a job that didn't run
            return h, dict(tier="diagnose", reading=v[h], normal=bands.score(ZERO, v, h, None, 1)[1], score=None)
        got = bands.tier(ZERO, v[:h + 1], [r["requests"] for r in rows[:h + 1]] if metric == "error_rate" else None, MIN_SPREAD.get(metric, 1e-9))
        if got["tier"] != "none":
            return h, got
    return None, None


def week(case, root, omit):
    """Run the case's week; omit leaves the fault out. Returns repo, versions, rows, lines."""
    spec = C.CASES[case]
    (root / "state.json").write_text(json.dumps(dict(seed=case)))
    repo, versions = build(case, root, omit)
    db, out = root / "lib.db", root / "out.jsonl"
    shutil.copy(WORLD / "monday.db", db)
    end = MONDAY + 24 * 4 + 14
    if case != "c13":
        last = max(v[0] for v in versions if v[0])
        end = min(end, MONDAY + 24 * (int((last - MONDAY) // 24) + 1) + 16)
    if case in ("c01", "c05", "c06", "c07", "c10", "c11", "c12", "c02"):            # visible within hours
        start = spec["outside"][0] * 24 + spec["outside"][1] if "outside" in spec else spec["at"][spec["deploys"].index("*")][0] * 24 + spec["at"][spec["deploys"].index("*")][1]
        end = min(end, MONDAY + start + 12)
    outside, since = (spec["fault"], MONDAY + spec["outside"][0] * 24 + spec["outside"][1]) if "outside" in spec and not omit else (None, 0)
    for i, (live, code, _) in enumerate(versions):
        a = live or MONDAY
        b = versions[i + 1][0] if i + 1 < len(versions) else end
        if a < b:
            drive(code, db, root / "state.json", out, a, b, outside, since)
    reqs, calls, lines = read(WORLD / "prefix.jsonl", out)
    rows = metrics(db, reqs, calls, int(end))
    fill_expired(rows, lines)
    return repo, versions, rows, lines


def excerpt(lines, h):
    """The log as the agent gets it, by one rule for every case: what the app and the scheduler logged in the hour of the
    alert (at most 40 lines) and 120 gateway lines in a row from the middle of that hour."""
    hour = [l for l in lines if int(l[0]) == h]
    special = [l for l in hour if l[1] == "app" or "/jobs/" in l[2]]
    special = [special[int(i * len(special) / 40)] for i in range(40)] if len(special) > 40 else special
    gate = [l for l in hour if l[1] == "gateway"]
    mid = max(len(gate) // 2 - 60, 0)
    keep = sorted(set(special) | set(gate[mid:mid + 120]))
    stamp = lambda t: (ZERO + timedelta(hours=t)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    return "\n".join(f"{stamp(t)} {src:7s} {text}" for t, src, text in keep) + "\n"


def tests_pass(code):
    p = subprocess.run([str(Path("/tmp") / f"cc-lab-{os.getuid()}" / "venv/bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", str(code / "tests")],
                       cwd=code, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return p.returncode == 0


def case(name):
    spec = C.CASES[name]
    metric = (C.GUILTY.get(spec["fault"]) or C.OUTSIDE[spec["fault"]])["metric"]
    tmp = Path(tempfile.mkdtemp(prefix=f"s12-{name}-", dir="/dev/shm"))
    try:
        (tmp / "a").mkdir(); (tmp / "b").mkdir()
        repo, versions, rows, lines = week(name, tmp / "a", False)
        _, _, rows0, _ = week(name, tmp / "b", True)
        start = MONDAY + (spec["outside"][0] * 24 + spec["outside"][1] if "outside" in spec else 0)
        guilty = next((v[2] for v in versions if v[2] and v[2]["fault"]), None)
        since = start if guilty is None else next(v[0] for v in versions if v[2] is guilty)
        h, got = alert(rows, metric, since)
        h0, _ = alert(rows0, metric, since)
        ok = all(tests_pass(v[1]) for v in versions)
        if h is None:
            print(name, spec["fault"], "NO ALERT", [r[metric] for r in rows[int(since):]][:30], flush=True)
            return
        before = [v for v in versions if v[2] and v[0] <= h + 1]
        out = CASES / name
        shutil.rmtree(out, ignore_errors=True); (out / "work/incident").mkdir(parents=True)
        head = before[-1][2]["commit"]
        # the repository as it stood at the alert: no later commits
        subprocess.run(["git", "-C", str(repo), "reset", "-q", "--hard", head], check=True)
        subprocess.run(["git", "-C", str(repo), "reflog", "expire", "--expire=now", "--all"], check=True)
        subprocess.run(["git", "-C", str(repo), "gc", "-q", "--prune=now"], check=True)
        (repo / ".git/ORIG_HEAD").unlink(missing_ok=True)
        shutil.copytree(repo, out / "work", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        inc = out / "work/incident"
        (inc / "deploys.json").write_text(json.dumps([{k: v[2][k] for k in ("version", "live_at", "commit", "title")} for v in before], indent=1) + "\n")
        (inc / "alert.json").write_text(json.dumps(dict(metric=metric, hour=iso(h), raised_at=iso(h + 1), reading=got["reading"], normal_for_this_hour=got["normal"],
            rule="less than a fifth of the normal number in the 14:00 hour" if got["score"] is None else "bands: the same hour on weekdays over the last six weeks, median and spread",
            spreads_above_normal=got["score"]), indent=1) + "\n")
        first = max(h - 6 * 24, 0)
        (inc / "metrics.csv").write_text("\n".join([",".join(["hour"] + COLUMNS)] + [",".join(str(r[c]) for c in ["hour"] + COLUMNS) for r in rows[first:h + 1]]) + "\n")
        (inc / "app.log").write_text(excerpt(lines, h))
        answer = dict(case=name, fault=spec["fault"], where="code" if guilty else "outside", metric=metric, commit=guilty and guilty["commit"],
                      files=[f.format(n=2 + versions.index(next(v for v in versions if v[2] is guilty))) if "{" in f else f for f in (C.GUILTY.get(spec["fault"]) or {}).get("files", [])],
                      innocent=[v[2]["commit"] for v in before if not v[2]["fault"]], last_deploy=head, alert_hour=iso(h), reading=got["reading"], normal=got["normal"],
                      hours_from_cause=round(h + 1 - since, 1), alert_without_cause=h0 is not None and h0 <= h, reading_without_cause=rows0[h][metric], tests_pass_at_every_deploy=ok)
        (out / "answer.json").write_text(json.dumps(answer, indent=1) + "\n")
        print(name, spec["fault"], metric, "alert", iso(h), got, "| without cause", rows0[h][metric], "alarm" if answer["alert_without_cause"] else "quiet",
              "| tests", ok, "| last deploy guilty", bool(guilty) and head == guilty["commit"], "| log lines", (inc / "app.log").read_text().count("\n"), flush=True)
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    if sys.argv[1] == "prefix":
        prefix()
        reqs, calls, lines = read(WORLD / "prefix.jsonl")
        rows = metrics(WORLD / "monday.db", reqs, calls, MONDAY); fill_expired(rows, lines)
        for r in rows[8 * 24:10 * 24]:
            print(*r.values())
    else:
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(case, sys.argv[2:] or list(C.CASES)))
