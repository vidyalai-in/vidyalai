"""Part 11, demo 3: run the twelve cases in GitHub Actions and save the failing logs. Usage: LAB_REPO=.. s11_ci_logs.py local|push|collect|clean"""
import json, os, re, subprocess, sys, time, shutil
from pathlib import Path
from s11_cases import CASES
S = Path.home() / ".cache/vidyalai-scratch/sdlc"; OUT = S / "s11/triage"; CLONE = OUT / "repo"; R = os.environ["LAB_REPO"]; BASE = "9f4aa26"

def sh(*a, check=True, cwd=CLONE, env=None):
    r = subprocess.run(a, capture_output=True, text=True, cwd=cwd, env=env)
    if check and r.returncode: raise RuntimeError(f"{a}: {r.stderr or r.stdout}")
    return r.stdout.strip()
def api(path, *a): return json.loads(sh("gh", "api", f"repos/{R}/{path}", *a) or "null")

def build():
    for c, (title, base, change, *_ ) in CASES.items():
        sh("git", "checkout", "-q", "-f", "-B", f"lab/s11-base-{c}", BASE); base(CLONE); sh("git", "commit", "-qam", "Lendline", "--allow-empty")
        sh("git", "checkout", "-q", "-B", f"lab/s11-{c}"); change(CLONE); sh("git", "commit", "-qam", title)

def local():
    py = str(S / "s11/tia/venv/bin/python")
    for c, case in CASES.items():
        for side in ("base-", ""):
            sh("git", "checkout", "-q", "-f", f"lab/s11-{side}{c}"); fails = 0; last = ""
            for k in range(8):
                r = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line"], cwd=CLONE, capture_output=True, text=True); fails += r.returncode != 0; last = r.stdout.strip().splitlines()[-1] if r.returncode else last
            print(c, case[3], side or "pr", f"fails {fails}/8", last, flush=True)

def push():
    for c, (title, *_rest) in CASES.items():
        sh("git", "push", "-q", "-f", "origin", f"lab/s11-base-{c}", f"lab/s11-{c}")
        print(c, sh("gh", "pr", "create", "-R", R, "-H", f"lab/s11-{c}", "-B", f"lab/s11-base-{c}", "-t", title, "-b", "Lab case. Not for merging."), flush=True)

def wait(run_id, attempt):
    for _ in range(200):
        r = api(f"actions/runs/{run_id}")
        if r["run_attempt"] == attempt and r["status"] == "completed": return r["conclusion"]
        time.sleep(4)
    raise RuntimeError("timed out")

def collect():
    """Rerun each case until it has failed once, save that log, then rerun three more times: the rerun rule's evidence."""
    state = {}
    for c in CASES:
        sha = sh("git", "rev-parse", f"lab/s11-{c}"); runs = []
        while not runs: runs = api(f"actions/workflows/tests.yml/runs?head_sha={sha}&event=pull_request")["workflow_runs"]; time.sleep(1)
        state[c] = dict(run=runs[0]["id"], attempts=[], failed_at=None)
    while any(s["failed_at"] is None or len(s["attempts"]) < s["failed_at"] + 3 for s in state.values()):
        todo = {c: s for c, s in state.items() if s["failed_at"] is None or len(s["attempts"]) < s["failed_at"] + 3}
        for c, s in todo.items():
            if s["attempts"]: sh("gh", "api", "-X", "POST", f"repos/{R}/actions/runs/{s['run']}/rerun")
        for c, s in todo.items():
            n = len(s["attempts"]) + 1; res = wait(s["run"], n); s["attempts"].append(res)
            if res == "failure" and s["failed_at"] is None:
                s["failed_at"] = n; (OUT / "logs").mkdir(exist_ok=True)
                (OUT / "logs" / f"{c}.raw.txt").write_text(sh("gh", "run", "view", str(s["run"]), "-R", R, "--attempt", str(n), "--log-failed"))
            print(c, n, res, flush=True)
        (OUT / "reruns.json").write_text(json.dumps(state, indent=1))

def clean():
    for c in CASES:
        sh("gh", "pr", "close", f"lab/s11-{c}", "-R", R, check=False)
        sh("git", "push", "-q", "origin", "--delete", f"lab/s11-{c}", f"lab/s11-base-{c}", check=False)
    print("branches left:", sh("gh", "api", f"repos/{R}/branches", "--jq", ".[].name"), "| open PRs:", sh("gh", "pr", "list", "-R", R) or "none")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if not CLONE.exists():
        subprocess.run(["git", "clone", "-q", f"https://github.com/{R}.git", str(CLONE)], check=True)
        sh("git", "config", "user.name", "lab"); sh("git", "config", "user.email", "lab@example.invalid")
    {"build": build, "local": lambda: (build(), local()), "push": push, "collect": collect, "clean": clean}[sys.argv[1]]()
