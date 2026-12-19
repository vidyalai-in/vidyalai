"""Part 16: from the desk's numbers to an alert, a read-only diagnosis and a draft intent.md.

    python s16_incident.py alert DESK_DIR                          # Part 12's bands.py over every open hour; writes alerts.json
    python s16_incident.py diagnose DESK_DIR "TREE|TIME|TITLE" ...   # one Haiku run on a repository with these deploys, newest last
"""
import csv
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import sdlc_lab as L
import cc_run
import s12_diagnose as D
from s06_run import git

sys.path.insert(0, str(L.SDLC / "s12/template"))
import bands  # noqa: E402

OUT = L.SDLC / "s16/incident"
MIN_SPREAD = 0.02                                                  # two points of the share, set before the fault existed
TOOLS = ["--tools", "Read,Grep,Glob,Bash", "--allowedTools", "Bash(git log *)", "Bash(git show *)", "Bash(git diff *)"]


def hours(d):
    return [json.loads(x) for x in (Path(d) / "hours.jsonl").read_text().splitlines()]


def scan(d, key):
    """Every reading from week five on that bands.py would have flagged."""
    r = hours(d)
    start = datetime.fromisoformat(r[0]["hour"])
    share = [x[key] / x["requests"] if x["requests"] else None for x in r]
    base = [x["requests"] or 1 for x in r]
    out = []
    for i in range(24 * 28, len(r)):
        if share[i] is not None:
            t = bands.tier(start, share[:i + 1], base[:i + 1], MIN_SPREAD)
            if t["tier"] != "none":
                out.append(dict(metric=key, hour=r[i]["hour"], requests=r[i]["requests"], **t))
    return out


def alert(d):
    OUT.mkdir(exist_ok=True)
    out = {k: scan(d, k) for k in ("nothing", "errors", "refused")}
    (OUT / f"alerts-{Path(d).name}.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, len(v), "flagged hours", v[:2])


def diagnose(d, deploys):
    first = scan(d, "refused")[0]
    at = datetime.fromisoformat(first["hour"])
    wd = cc_run.new_workdir("s16-desk", L.APP)                     # the sample app, then one commit per deploy
    try:
        listed = []
        for tree, time, title in deploys:
            for sub in ("lendline", "tests", "docs", "changes"):
                shutil.rmtree(wd / sub, ignore_errors=True)
                if (Path(tree) / sub).exists():
                    shutil.copytree(Path(tree) / sub, wd / sub, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
            git(wd, "add", "-A"); git(wd, "commit", "-qm", title)
            listed.append(dict(commit=git(wd, "rev-parse", "--short=10", "HEAD").strip(), live_since=time, title=title))
        box = wd / "incident"; box.mkdir()
        with open(box / "metrics.csv", "w") as f:
            w = csv.writer(f); w.writerow(["hour_utc", "payment_requests", "server_error_share", "refused_share", "took_nothing_share"])
            for x in hours(d):
                t = datetime.fromisoformat(x["hour"])
                if at - timedelta(days=9) <= t <= at and x["requests"]:
                    n = x["requests"]; w.writerow([x["hour"], n, *(round(x[k] / n, 3) for k in ("errors", "refused", "nothing"))])
        (box / "app.log").write_text("".join(x + "\n" for x in (Path(d) / "desk.log").read_text().splitlines() if x.startswith(first["hour"][:13])))
        (box / "deploys.json").write_text(json.dumps(listed, indent=1))
        (box / "alert.json").write_text(json.dumps({
            "metric": "refused_share", "meaning": "share of payment requests that were refused with a 4xx answer",
            "hour_utc": first["hour"], "reading": round(first["reading"], 3), "normal_for_this_hour": round(first["normal"], 3),
            "payment_requests": first["requests"], "tier": first["tier"]}, indent=1))
        before = D.tree(wd)
        rec = cc_run.run(D.PLAIN, wd, part="s16", arm="diagnose", task="cr14", model="claude-haiku-5-5", settings=D.SETTINGS,
                         permission_mode="dontAsk", timeout=900, extra_args=TOOLS + ["--json-schema", json.dumps(D.SCHEMA)])
        out = D.structured(rec)
        keep = {k: rec[k] for k in ("is_error", "subtype", "num_turns", "wall_s", "run_cost_usd", "permission_denials", "sandbox_enabled")}
        shutil.rmtree(OUT / "box", ignore_errors=True); shutil.copytree(box, OUT / "box")
        (OUT / "diagnosis.json").write_text(json.dumps(dict(deploys=listed, alert=first, unchanged=D.tree(wd) == before, **keep, out=out), indent=1, ensure_ascii=False))
        (OUT / "intent.md").write_text((out or {}).get("intent_md") or "")
        print(json.dumps(keep), json.dumps((out or {}).get("diagnosis"), indent=1)); print((out or {}).get("intent_md"))
    finally:
        shutil.rmtree(wd)


if __name__ == "__main__":
    if sys.argv[1] == "alert":
        alert(sys.argv[2])
    else:
        diagnose(sys.argv[2], [a.split("|") for a in sys.argv[3:]])
