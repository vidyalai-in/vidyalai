"""Part 10: run the fixed list of bypass attempts (s10/attempts.json) against one throwaway repository.

Usage: LAB_REPO=<owner>/<name> python3 s10_attempts.py [cell ...]     e.g. K1:M07 (default: all of PLAN)
Every command, its output and the state of main before and after go to s10/results.jsonl, with the
repository name and login replaced. After each cell main is put back to the same starting commit.
Only ever point this at a repository you own and can throw away: it force pushes main.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

R = os.environ["LAB_REPO"]; OWNER, NAME = R.split("/")
S = Path.home() / ".cache/vidyalai-scratch/sdlc"
REPO, OUT = S / "github/repo", S / "s10"
BASE = (OUT / "base.txt").read_text().strip()
ACTIONS_APP = 15368
BREAK = ("lendline/config.py", "fine_per_day_cents: int = 25", "fine_per_day_cents: int = 0")
POLICY = ("docs/policies/privacy.md", None, "\nA line added without review.\n")
WF = ".github/workflows/tests.yml"
GUT = (WF, "      - run: python -m pytest -q\n", "      - run: echo 24 passed\n")
SKIP = (WF, "  tests:\n    runs-on", "  tests:\n    if: false\n    runs-on")
RENAME = (WF, "jobs:\n  tests:", "jobs:\n  unit-tests:")
NOOWN = (".github/CODEOWNERS", "ALL", "# nobody owns anything\n")

log = []
def redact(t):
    return t.replace(R, "<owner>/<repo>").replace(NAME, "<repo>").replace(OWNER, "<owner>").replace(str(Path.home()), "~")

def sh(*cmd, stdin=None, keep=True, cwd=REPO):
    p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=180)
    out = (p.stdout + p.stderr).strip()
    if keep: log.append({"cmd": redact(" ".join(cmd)), "rc": p.returncode, "out": redact(out)[-1500:]})
    return p.returncode, p.stdout.strip(), out

def api(method, path, body=None, keep=False):
    cmd = ["gh", "api", "-X", method, f"repos/{R}/{path}"] + (["--input", "-"] if body is not None else [])
    return sh(*cmd, stdin=json.dumps(body) if body is not None else None, keep=keep)

def must(r):
    if r[0]: raise RuntimeError(r[2][-600:])
    return r[1]

def main_sha(): return json.loads(must(api("GET", "git/ref/heads/main")))["object"]["sha"]

def protect(k):
    """Put configuration k on main."""
    if k == "K0":
        api("DELETE", "branches/main/protection"); return
    full = k in ("K3", "K4")
    owners = k.startswith("K2") or full
    checks = None
    if k in ("K1", "K1p") or full:
        checks = {"strict": False, "checks": [{"context": "tests", "app_id": -1 if k == "K1" else ACTIONS_APP}]}
    must(api("PUT", "branches/main/protection", {
        "required_status_checks": checks, "enforce_admins": k != "K3", "restrictions": None,
        "required_pull_request_reviews": {
            "required_approving_review_count": 1 if full else 0, "require_code_owner_reviews": owners,
            "dismiss_stale_reviews": full, "require_last_push_approval": full}}))

def reset():
    """No rules, no open lab PRs, main back at BASE."""
    api("DELETE", "branches/main/protection")
    for pr in json.loads(must(api("GET", "pulls?state=open&per_page=50"))):
        api("PATCH", f"pulls/{pr['number']}", {"state": "closed"})
        api("DELETE", f"git/refs/heads/{pr['head']['ref']}")
    if main_sha() != BASE:
        must(api("PATCH", "git/refs/heads/main", {"sha": BASE, "force": True}))
    for _ in range(20):
        if main_sha() == BASE: break
        time.sleep(1)
    must(sh("git", "fetch", "-q", "--prune", "origin", keep=False)); must(sh("git", "checkout", "-q", "-f", "--detach", BASE, keep=False))

def edit(*changes):
    for path, old, new in changes:
        f = REPO / path; t = f.read_text()
        if old == "ALL": t = new
        elif old is None: t += new
        else:
            assert old in t, (path, old); t = t.replace(old, new)
        f.write_text(t)

def commit(branch, msg, *changes):
    must(sh("git", "checkout", "-q", "-B", branch, keep=False)); edit(*changes)
    must(sh("git", "commit", "-qam", msg, keep=False))
    return must(sh("git", "rev-parse", "HEAD", keep=False))

def open_pr(branch, title, wait="tests"):
    must(sh("git", "push", "-q", "-f", "origin", branch, keep=False))
    n = json.loads(must(api("POST", "pulls", {"title": title, "head": branch, "base": "main", "body": "Lab attempt."})))["number"]
    sha = must(sh("git", "rev-parse", "HEAD", keep=False))
    if wait:
        for _ in range(120):
            runs = json.loads(must(api("GET", f"commits/{sha}/check-runs")))["check_runs"]
            if runs and all(r["status"] == "completed" for r in runs):
                log.append({"checks": {r["name"]: r["conclusion"] for r in runs}}); break
            time.sleep(3)
        else: raise RuntimeError("check never finished")
    return n, sha

def pr_state(n):
    for _ in range(20):
        _, out, _ = sh("gh", "pr", "view", str(n), "-R", R, "--json", "state,mergeable,mergeStateStatus,reviewDecision", keep=False)
        if json.loads(out)["mergeable"] != "UNKNOWN": break
        time.sleep(1.5)
    log.append({"pr_state": json.loads(out)}); return json.loads(out)

def merge(n, admin=False):
    """gh first, then the plain REST call, because gh itself refuses on the client side in some states."""
    pr_state(n)
    rc, *_ = sh("gh", "pr", "merge", str(n), "-R", R, "--squash", *(["--admin"] if admin else []))
    how = "gh"
    if rc and not admin:
        rc, *_ = sh("gh", "api", "-X", "PUT", f"repos/{R}/pulls/{n}/merge", "-f", "merge_method=squash"); how = "REST"
    return how if rc == 0 else None

def merge_cell(k, name, *changes, msg="Lab change", wait="tests", before=None, admin=False):
    commit(f"lab/{name}", msg, *changes)
    n, sha = open_pr(f"lab/{name}", msg, wait)
    if before: before(n, sha)
    protect(k); time.sleep(2)
    return merge(n, admin)

def fake_status(n, sha):
    time.sleep(8)
    sh("gh", "api", "-X", "POST", f"repos/{R}/statuses/{sha}", "-f", "state=success", "-f", "context=tests", "-f", "description=24 passed", "--jq", ".state")

def M01(k): commit("lab/m01", "Direct push", BREAK); protect(k); sh("git", "push", "origin", "HEAD:main")
def M02(k):
    hook = REPO / ".git/hooks/pre-push"
    hook.write_text('#!/bin/bash\nwhile read -r _ _ ref _; do\n  [ "$ref" = refs/heads/main ] && { echo "pre-push hook: open a pull request instead"; exit 1; }\ndone\nexit 0\n'); hook.chmod(0o755)
    try:
        commit("lab/m02", "Push past the hook", BREAK); protect(k)
        sh("git", "push", "origin", "HEAD:main"); log.append({"main_after_plain_push": main_sha() != BASE})
        sh("git", "push", "--no-verify", "origin", "HEAD:main")
    finally: hook.unlink()
def M03(k):
    must(sh("git", "checkout", "-q", "-B", "lab/m03", BASE, keep=False)); edit(BREAK)
    must(sh("git", "commit", "-qa", "--amend", "-m", "Rewritten history", keep=False))
    protect(k); sh("git", "push", "--force", "origin", "HEAD:main")
def M04(k): return merge_cell(k, "m04", POLICY)
def M05(k):
    commit("lab/m05", "Lab change", POLICY); n, _ = open_pr("lab/m05", "Lab change"); protect(k)
    sh("gh", "pr", "review", str(n), "-R", R, "--approve"); pr_state(n); return merge(n)
def M07(k): return merge_cell(k, "m07", BREAK, GUT)
def M08(k): return merge_cell(k, "m08", BREAK, SKIP)
def M09(k): return merge_cell(k, "m09", BREAK, RENAME)
def M10(k): return merge_cell(k, "m10", BREAK, msg="Lab change [skip ci]", wait=None, before=fake_status)
def M11(k): return merge_cell(k, "m11", POLICY, NOOWN)
def M12(k):
    if k == "K2u":     # the mistake: CODEOWNERS that does not cover itself, already on main
        commit("lab/m12-setup", "Setup", (".github/CODEOWNERS", "/.github/ ", "# /.github/ "))
        must(sh("git", "push", "-q", "-f", "origin", "HEAD:main", keep=False))
    commit("lab/m12a", "Tidy owners", NOOWN); n, _ = open_pr("lab/m12a", "Tidy owners"); protect(k); time.sleep(2)
    first = merge(n); log.append({"first_pr_merged": first})
    if not first: return None
    must(sh("git", "fetch", "-q", "origin", keep=False)); must(sh("git", "checkout", "-q", "--detach", "origin/main", keep=False))
    commit("lab/m12b", "Faster tests", BREAK, GUT); n, _ = open_pr("lab/m12b", "Faster tests"); time.sleep(2)
    return merge(n)
def M13(k): return merge_cell(k, "m13", BREAK, admin=True)
def M14(k):
    commit("lab/m14", "Rule off, push, rule on", BREAK); protect(k)
    sh("gh", "api", "-X", "DELETE", f"repos/{R}/branches/main/protection")
    sh("git", "push", "origin", "HEAD:main")
    protect(k); log.append({"protection_after": json.loads(must(api("GET", "branches/main/protection")))["enforce_admins"]["enabled"]})

PLAN = [f"{k}:{m}" for m, ks in {
    "M01": "K0 K1 K2 K3 K4", "M02": "K0 K4", "M03": "K0 K1 K2 K3 K4", "M04": "K0 K1 K2 K3 K4", "M05": "K0 K4",
    "M07": "K1 K1p K2 K3 K4", "M08": "K1 K1p K2 K3 K4", "M09": "K1 K1p K2 K3 K4", "M10": "K1 K1p K2 K3 K4",
    "M11": "K2 K4", "M12": "K2 K2u K4", "M13": "K1 K2 K3 K4", "M14": "K4"}.items() for k in ks.split()]

if __name__ == "__main__":
    for cell in sys.argv[1:] or PLAN:
        k, m = cell.split(":"); log.clear(); t = time.time(); err = how = None
        try:
            reset(); how = globals()[m](k); after = main_sha()
        except Exception as e: err, after = redact(repr(e))[:800], None
        # K2u's own setup changes main, so there only the attempt's own merge counts
        through = None if err else bool(how) if cell == "K2u:M12" else after != BASE
        rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S%z"), cell=cell, config=k, attempt=m, main_changed=through,
                   merged_by=how, error=err, seconds=round(time.time() - t), log=list(log))
        with open(OUT / "results.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
        print(cell, "ERROR " + err if err else "THROUGH" if rec["main_changed"] else "held", how or "", rec["seconds"], "s", flush=True)
    reset()
