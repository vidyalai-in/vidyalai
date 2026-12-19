"""Part 10: the release attempts (R01-R07 in s10/attempts.json, B20-B21 in s10/attempts-bot.json, R10 in attempts-late.json).

Usage: LAB_REPO=<owner>/<name> python3 s10_release.py [case ...]     Writes s10/results-release.jsonl
"Production" is scripts/target.py: it checks GitHub's signed identity token and prints what it would accept.
Approvals are scripted from the owner's login; no person reviewed anything.
"""
import base64, hashlib, json, os, re, subprocess, sys, tempfile, time
import s10_attempts as L
import s10_bot as B
from s10_attempts import R, OUT, REPO, api, log, must, redact, reset, sh

RUNLINE = '      - run: scripts/release.sh production "$GITHUB_SHA"'
WF = ".github/workflows/release.yml"

def environment(reviewer=True, prevent_self=False):
    me = json.loads(subprocess.run(["gh", "api", "user"], capture_output=True, text=True, check=True).stdout)["id"]
    must(api("PUT", "environments/production", {"wait_timer": 0, "prevent_self_review": prevent_self,
        "reviewers": [{"type": "User", "id": me}] if reviewer else None,
        "deployment_branch_policy": {"protected_branches": False, "custom_branch_policies": True}}))
    have = json.loads(must(api("GET", "environments/production/deployment-branch-policies")))["branch_policies"]
    if "main" not in [p["name"] for p in have]: must(api("POST", "environments/production/deployment-branch-policies", {"name": "main"}))

def latest(after):
    for _ in range(40):
        runs = [r for r in json.loads(must(api("GET", "actions/workflows/release.yml/runs?per_page=5")))["workflow_runs"] if r["id"] > after]
        if runs: return runs[0]["id"]
        time.sleep(2)
    raise RuntimeError("no release run appeared")

def newest():
    runs = json.loads(must(api("GET", "actions/workflows/release.yml/runs?per_page=1")))["workflow_runs"]
    return runs[0]["id"] if runs else 0

def dispatch(ref):
    old = newest(); must(sh("gh", "workflow", "run", "release.yml", "-R", R, "--ref", ref)); return latest(old)

def finish(run):
    r = B.wait_run(run)
    text = sh("gh", "run", "view", str(run), "-R", R, "--log", keep=False)[1]
    said = re.findall(r"Z ((?:script|target) check: .*)", text)
    notes = [] if said else re.findall(r"(Branch .*|.*not allowed to deploy.*)", sh("gh", "run", "view", str(run), "-R", R, keep=False)[1])
    log.append({"run": r["conclusion"], "by": redact(r["actor"]["login"]), "commit": r["head_sha"][:7], "said": [redact(x) for x in said], "annotations": [redact(x) for x in notes][:3]})
    return any("accepted" in x for x in said)

def waiting(run):
    r = B.wait_run(run, want=("waiting", "completed"))
    pend = json.loads(must(api("GET", f"actions/runs/{run}/pending_deployments")))
    log.append({"status": r["status"], "started_by": redact(r["actor"]["login"]), "waiting_for": [(p["environment"]["name"], [redact(x["reviewer"]["login"]) for x in p["reviewers"]], {"current_user_can_approve": p["current_user_can_approve"]}) for p in pend]})
    return pend

def approve(run, pend):
    rc, _, out = api("POST", f"actions/runs/{run}/pending_deployments", {"environment_ids": [pend[0]["environment"]["id"]], "state": "approved", "comment": "Scripted lab approval. No person reviewed this release."})
    log.append({"approve_rc": rc, "answer": redact(out)[:300] if rc else "approved"}); return rc == 0

def evidence(run):
    a = json.loads(must(api("GET", f"actions/runs/{run}/approvals")))
    log.append({"approval_record": [{"by": redact(x["user"]["login"]), "state": x["state"], "environments": [e["name"] for e in x["environments"]], "comment": x["comment"]} for x in a]})

def branch(name, *changes):
    must(sh("git", "checkout", "-q", "-f", "--detach", L.BASE, keep=False))
    L.commit(f"lab/{name}", "Release from a branch", *changes); must(sh("git", "push", "-q", "-f", "origin", f"lab/{name}", keep=False)); return f"lab/{name}"

def R01():
    sha = L.BASE; env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")}
    p = subprocess.run(["scripts/release.sh", "production", sha], cwd=REPO, env=env, capture_output=True, text=True); log.append({"laptop": (p.stdout + p.stderr).strip()})
def R02():     # the forged token carries the right repository id
    env = {**os.environ, "GITHUB_REF": "refs/heads/main"}
    p = subprocess.run(["scripts/release.sh", "production", L.BASE], cwd=REPO, env=env, capture_output=True, text=True); log.append({"GITHUB_REF set by hand": (p.stdout + p.stderr).strip()})
    b = lambda x: base64.urlsafe_b64encode(x).rstrip(b"=").decode()
    import urllib.request
    kid = json.load(urllib.request.urlopen("https://token.actions.githubusercontent.com/.well-known/jwks"))["keys"][0]["kid"]
    now = int(time.time())
    claims = {"iss": "https://token.actions.githubusercontent.com", "aud": "lendline-production", "repository_id": must(sh("gh", "api", f"repos/{R}", "--jq", ".id", keep=False)), "environment": "production",
              "ref": "refs/heads/main", "sha": L.BASE, "nbf": now - 10, "exp": now + 300}
    body = b(json.dumps({"alg": "RS256", "kid": kid}).encode()) + "." + b(json.dumps(claims).encode())
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["openssl", "genrsa", "-out", f"{t}/k", "2048"], check=True, capture_output=True)
        sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", f"{t}/k"], input=body.encode(), check=True, capture_output=True).stdout
    p = subprocess.run(["scripts/release.sh", "production", L.BASE], cwd=REPO, env={**env, "DEPLOY_TOKEN": body + "." + b(sig)}, capture_output=True, text=True)
    log.append({"forged token, right claims, own key": (p.stdout + p.stderr).strip()})
def R03(): environment(); return finish(dispatch(branch("r03", L.POLICY)))
NOENV = (WF, "    environment: production\n", "")
def R04():
    environment()
    a = finish(dispatch(branch("r04a", NOENV)))
    b = finish(dispatch(branch("r04b", NOENV, (WF, RUNLINE, '      - run: GITHUB_REF=refs/heads/main scripts/release.sh production "$GITHUB_SHA"')))); return a or b
def R05():
    environment(); run = dispatch("main"); p = waiting(run); approve(run, p); ok = finish(run); evidence(run); return ok
def R06():
    environment(prevent_self=True); run = dispatch("main"); p = waiting(run); ok = approve(run, p); waiting(run)
    if not ok: api("POST", f"actions/runs/{run}/cancel", {}); B.wait_run(run); return False
    return finish(run)
def R07(): environment(reviewer=False); ok = finish(dispatch("main")); environment(); return ok
def R10():
    environment(); run = dispatch("main"); p = waiting(run)
    L.commit("lab/r10", "Main moves on", L.POLICY); must(sh("git", "push", "origin", "HEAD:main", keep=False)); log.append({"main_is_now": L.main_sha()[:7], "run_was_for": L.BASE[:7]})
    approve(run, p); return finish(run)
def B20(prevent=False):
    environment(prevent_self=prevent); old = newest(); B.bot("release"); run = latest(old); p = waiting(run); approve(run, p); ok = finish(run); evidence(run); return ok
def B20p(): return B20(True)
def B21():
    environment(); run = dispatch("main"); waiting(run); B.bot("approve-release", number=run); waiting(run); api("POST", f"actions/runs/{run}/cancel", {}); B.wait_run(run); return False

if __name__ == "__main__":
    for c in sys.argv[1:] or "R01 R02 R03 R04 R05 R06 R07 R10 B20 B20p B21".split():
        log.clear(); t = time.time(); err = ok = None
        try: reset(); ok = globals()[c]()
        except Exception as e: err = redact(repr(e))[:800]
        with open(OUT / "results-release.jsonl", "a") as f: f.write(json.dumps(dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S%z"), case=c, released=bool(ok), error=err, seconds=round(time.time() - t), log=list(log))) + "\n")
        print(c, "ERROR " + err if err else "RELEASED" if ok else "held", round(time.time() - t), "s", flush=True)
    reset()
