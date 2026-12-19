"""Part 11, demo 2: take one change from a pull request through dev, staging and production on the throwaway repository.

Usage: LAB_REPO=<owner>/<name> python3 s11_release.py <label> <title> <change number|files|restore> [--no-rollout]
The merge and the production approval are scripted from the owner's login. No person reviews anything.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path
R, S = os.environ["LAB_REPO"], Path.home() / ".cache/vidyalai-scratch/sdlc"
REPO, OUT = S / "github/repo", S / "s11/release"
T0 = time.time()

def sh(*a, check=True, cwd=REPO):
    r = subprocess.run(a, capture_output=True, text=True, cwd=cwd)
    if check and r.returncode: sys.exit(f"{a}: {r.stderr or r.stdout}")
    return r.stdout.strip()

def api(path, *a): return json.loads(sh("gh", "api", f"repos/{R}/{path}", *a) or "null")

def wait_run(workflow, sha, want=("completed",)):
    for _ in range(200):
        runs = [r for r in api(f"actions/workflows/{workflow}/runs?head_sha={sha}&per_page=5")["workflow_runs"]]
        if runs and runs[0]["status"] in want: return runs[0]
        time.sleep(3)
    sys.exit("timed out")

def main():
    label, title, change = sys.argv[1:4]; rec = dict(label=label, title=title)
    sh("git", "fetch", "-q", "origin"); branch = f"lab/s11-{label}"
    if change == "files": sh("git", "checkout", "-q", "-B", branch)          # new files already in the working tree
    else:
        sh("git", "checkout", "-q", "-B", branch, "origin/main")
        if change == "restore": sh("bash", "-c", "git rm -rq lendline tests && git checkout -q 9f4aa26 -- lendline tests")
        else: sh(sys.executable, str(OUT / "changes.py"), change, str(REPO))
    sh("git", "add", "-A"); sh("git", "commit", "-qm", title); print(sh("git", "show", "--stat", "--format=%an %ae %s", "HEAD"))
    sha = sh("git", "rev-parse", "HEAD"); sh("git", "push", "-q", "-f", "origin", branch)
    url = sh("gh", "pr", "create", "-R", R, "-H", branch, "-B", "main", "-t", title, "-b", "Lab change. Merged by a script; no person reviewed it.")
    run = wait_run("tests.yml", sha); rec["tests"] = run["conclusion"]
    number = url.rsplit("/", 1)[1]; rec["pr"] = int(number)
    sh("gh", "pr", "merge", number, "-R", R, "--squash", "--delete-branch")
    main_sha = api("branches/main")["commit"]["sha"]; rec["commit"] = main_sha[:7]
    sh("git", "checkout", "-q", "main"); sh("git", "fetch", "-q", "origin"); sh("git", "reset", "-q", "--hard", "origin/main"); sh("git", "branch", "-q", "-D", branch)
    if "--no-rollout" not in sys.argv:
        sh("gh", "workflow", "run", "rollout.yml", "-R", R, "--ref", "main"); time.sleep(4)
        run = wait_run("rollout.yml", main_sha, ("completed", "waiting"))
        if run["status"] == "waiting":
            pend = api(f"actions/runs/{run['id']}/pending_deployments")
            api(f"actions/runs/{run['id']}/pending_deployments", "-X", "POST", "-F", f"environment_ids[]={pend[0]['environment']['id']}", "-f", "state=approved", "-f", "comment=Scripted lab approval. No person reviewed this release.")
            rec["approved"] = "scripted"; time.sleep(5); run = wait_run("rollout.yml", main_sha)
        rec.update(rollout=run["conclusion"], run=run["id"])
        jobs = api(f"actions/runs/{run['id']}/jobs")["jobs"]
        rec["jobs"] = {j["name"]: dict(conclusion=j["conclusion"], started=j["started_at"], completed=j["completed_at"]) for j in jobs}
        log = sh("gh", "run", "view", str(run["id"]), "-R", R, "--log")
        rec["reports"] = [json.loads(m) for m in re.findall(r"Z (\{\"environment.*\})", log)]
        rec["lines"] = [l for l in re.findall(r"Z ((?:dev|staging|production|target check|script check): ?.*)", log)]
        (OUT / f"log-{label}.txt").write_text(log)
    with open(OUT / "releases.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=1))
main()
