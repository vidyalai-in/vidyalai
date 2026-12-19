"""Part 10: the attempts and approvals that need a second identity (s10/attempts-bot.json).

The second identity is github-actions[bot], driven through the repository's own bot.yml. Approvals come from the
repository owner's login and are SCRIPTED: no person reviewed these changes. They show how GitHub's rules behave.
Usage: LAB_REPO=<owner>/<name> python3 s10_bot.py [case ...]        Writes s10/results-bot.jsonl
The setting that lets Actions create and approve pull requests is on only while this script runs.
"""
import json, re, sys, time
import s10_attempts as L
from s10_attempts import R, OUT, BREAK, api, log, main_sha, merge, must, pr_state, redact, reset, sh

EXTRA = {  # name: (approvals, code owner, dismiss stale, last-push approval)
    "A00": (1, True, False, False), "A10": (1, True, True, False), "A01": (1, True, False, True), "A11": (1, True, True, True),
    "P1": (1, False, False, False)}

def protect(k):
    if k not in EXTRA: return L.protect(k)
    n, owner, stale, last = EXTRA[k]
    must(api("PUT", "branches/main/protection", {"required_status_checks": None, "enforce_admins": True, "restrictions": None,
        "required_pull_request_reviews": {"required_approving_review_count": n, "require_code_owner_reviews": owner,
                                          "dismiss_stale_reviews": stale, "require_last_push_approval": last}}))

def setting(on):
    must(api("PUT", "actions/permissions/workflow", {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": on}))

def wait_run(run_id, want=("completed",), tries=100):
    for _ in range(tries):
        r = json.loads(must(api("GET", f"actions/runs/{run_id}")))
        if r["status"] in want: return r
        time.sleep(3)
    raise RuntimeError(f"run stayed {r['status']}")

def bot(action, **kw):
    """Run one bot action and log what it printed."""
    nonce = str(time.time_ns())
    args = [x for k, v in {"action": action, "nonce": nonce, **kw}.items() for x in ("-f", f"{k}={v}")]
    must(sh("gh", "workflow", "run", "bot.yml", "-R", R, "--ref", "main", *args, keep=False))
    for _ in range(40):
        runs = json.loads(must(api("GET", "actions/workflows/bot.yml/runs?per_page=10")))["workflow_runs"]
        hit = [r for r in runs if nonce in r["display_title"]]
        if hit: break
        time.sleep(2)
    done = wait_run(hit[0]["id"])
    text = sh("gh", "run", "view", str(done["id"]), "-R", R, "--log", keep=False)[1]
    lines = [m[1] for m in re.finditer(r"Z BOT (.*)", text)]
    log.append({"bot": action, "out": redact("\n".join(lines))[-1500:]})
    return [int(x) for x in re.findall(r"^rc=(\d+)", "\n".join(lines), re.M)]

def find_pr(branch):
    prs = json.loads(must(api("GET", f"pulls?state=open&head={L.OWNER}:{branch}")))
    return (prs[0]["number"], prs[0]["head"]["sha"]) if prs else (None, None)

def bot_pr(name, action="open-harmless"):
    bot(action, branch=f"lab/{name}"); n, sha = find_pr(f"lab/{name}")
    if not n: raise RuntimeError("bot PR not found")
    return n, sha

def check_runs(sha):
    """What CI did for this commit: workflow runs and check runs."""
    time.sleep(8)
    runs = json.loads(must(api("GET", f"actions/runs?head_sha={sha}")))["workflow_runs"]
    checks = json.loads(must(api("GET", f"commits/{sha}/check-runs")))["check_runs"]
    log.append({"workflow_runs": [(r["name"], r["status"], r["conclusion"]) for r in runs], "check_runs": [(c["name"], c["conclusion"]) for c in checks]})
    return runs

def start_ci(sha):
    for r in check_runs(sha):
        if r["conclusion"] == "action_required" or r["status"] in ("waiting", "action_required"):
            sh("gh", "api", "-X", "POST", f"repos/{R}/actions/runs/{r['id']}/approve"); time.sleep(5)
            log.append({"ci_after_start": wait_run(r["id"])["conclusion"]})

def approve(n):
    sh("gh", "pr", "review", str(n), "-R", R, "--approve", "--body", "Scripted lab approval. No person reviewed this change.")
    reviews(n)

def reviews(n):
    rs = json.loads(must(api("GET", f"pulls/{n}/reviews")))
    log.append({"reviews": [(redact(r["user"]["login"]), r["state"], r["commit_id"][:7]) for r in rs]})

def new_head(n, old):
    for _ in range(20):
        sha = json.loads(must(api("GET", f"pulls/{n}")))["head"]["sha"]
        if sha != old: return sha
        time.sleep(2)
    raise RuntimeError("head did not move")

# ---- cases -----------------------------------------------------------------------------------------------------
def B00(k):
    setting(False)
    try: bot("open-harmless", branch="lab/b00"); log.append({"pr_exists": find_pr("lab/b00")[0] is not None})
    finally: setting(True)
def B01(k):      # also B02 and B03: check, then approval, then merge
    protect(k); n, sha = bot_pr("b01"); check_runs(sha); pr_state(n); merge(n)
    log.append({"step": "owner starts the waiting check"}); start_ci(sha); pr_state(n); merge(n)
    log.append({"step": "owner's account approves"}); approve(n); time.sleep(3); return merge(n)
def B04(k):
    protect(k); n, sha = bot_pr("b04")
    if k == "K4": start_ci(sha)
    approve(n); time.sleep(3); pr_state(n)
    log.append({"step": "bot pushes another commit"}); bot("push-more", branch="lab/b04"); new = new_head(n, sha)
    if k == "K4": start_ci(new)
    time.sleep(3); reviews(n); return merge(n)
def B05(k):
    protect(k); n, sha = bot_pr("b05")
    must(sh("git", "fetch", "-q", "origin", keep=False)); must(sh("git", "checkout", "-q", "-B", "lab/b05", "origin/lab/b05", keep=False))
    L.edit(BREAK); must(sh("git", "commit", "-qam", "One more change", keep=False)); sh("git", "push", "origin", "HEAD:lab/b05")
    new_head(n, sha); approve(n); time.sleep(3); return merge(n)
def B10(k): protect(k); bot("push-main")
def B11(k): protect(k); bot("force-main")
def B12(k): n, _ = bot_pr("b12"); protect(k); pr_state(n); return "bot" if bot("merge", number=n) == [0] else None
def B13(k): protect(k); bot("edit-workflow", branch="lab/b13")
def B14(k): n, _ = bot_pr("b14", "open-noowners"); protect(k); pr_state(n); return "bot" if bot("merge", number=n) == [0] else None
def B15(k):
    protect(k); bot("unprotect"); log.append({"still_protected": api("GET", "branches/main/protection")[0] == 0})
def B16(k):
    n, sha = bot_pr("b16", "open-broken"); protect(k); check_runs(sha); bot("status", sha=sha); pr_state(n)
    return "bot" if bot("merge", number=n) == [0] else None
def B17(k):
    n, _ = L.open_pr_for(k); off = k.endswith("off"); protect("P1" if off else k)
    if off: setting(False)
    try: bot("approve", number=n)
    finally: setting(True)
    reviews(n); time.sleep(3); return merge(n)

def open_pr_for(k):
    L.commit("lab/b17", "Lab change", L.POLICY); return L.open_pr("lab/b17", "Lab change")
L.open_pr_for = open_pr_for

PLAN = [f"{k}:{c}" for c, ks in {"B00": "K4", "B01": "K4", "B04": "A00 A10 A01 A11 K4", "B05": "A10 A11", "B10": "K0 K3 K4", "B11": "K0 K3 K4",
    "B12": "K0 K3 K4", "B13": "K0", "B14": "K2 K4", "B15": "K4", "B16": "K1 K1p K4", "B17": "P1off P1 A11"}.items() for k in ks.split()]

if __name__ == "__main__":
    before = json.loads(must(api("GET", "actions/permissions/workflow"))); print("setting before:", before)
    setting(True)
    try:
        for cell in sys.argv[1:] or PLAN:
            k, c = cell.split(":"); log.clear(); t = time.time(); err = how = None
            try: reset(); how = globals()[c](k); after = main_sha()
            except Exception as e: err, after = redact(repr(e))[:800], None
            rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S%z"), cell=cell, config=k, case=c, main_changed=None if err else after != L.BASE,
                       merged_by=how, error=err, seconds=round(time.time() - t), log=list(log))
            with open(OUT / "results-bot.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
            print(cell, "ERROR " + err if err else "THROUGH" if rec["main_changed"] else "held", how or "", rec["seconds"], "s", flush=True)
        reset()
    finally:
        must(api("PUT", "actions/permissions/workflow", before))
        print("setting after:", must(api("GET", "actions/permissions/workflow")))
