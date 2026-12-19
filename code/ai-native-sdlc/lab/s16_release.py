"""Part 16: take one branch from a pull request through dev, staging and production on the throwaway repository.

    LAB_REPO=<owner>/<name> python3 s16_release.py <label> <title> <folder with the finished tree>

The folder replaces lendline/, tests/, docs/ and changes/ in the clone. The merge and the production approval are scripted from the owner's
login. No person reviews anything. Records go to s16/release/.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

R, S = os.environ["LAB_REPO"], Path(__file__).resolve().parents[1]
REPO, OUT = S / "github/repo", S / "s16/release"


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True, cwd=REPO)
    if r.returncode:
        sys.exit(f"{a}: {r.stderr or r.stdout}")
    return r.stdout.strip()


def api(path, *a):
    return json.loads(sh("gh", "api", f"repos/{R}/{path}", *a) or "null")


def wait_run(workflow, sha, want=("completed",)):
    for _ in range(200):
        runs = api(f"actions/workflows/{workflow}/runs?head_sha={sha}&per_page=5")["workflow_runs"]
        if runs and runs[0]["status"] in want:
            return runs[0]
        time.sleep(3)
    sys.exit("timed out")


def main():
    label, title, tree = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    OUT.mkdir(exist_ok=True)
    rec, branch = dict(label=label, title=title), f"lab/s16-{label}"
    sh("git", "fetch", "-q", "origin"); sh("git", "checkout", "-q", "-B", branch, "origin/main")
    for d in ("lendline", "tests", "docs", "changes"):
        shutil.rmtree(REPO / d, ignore_errors=True)
        if (tree / d).exists():
            shutil.copytree(tree / d, REPO / d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    sh("git", "add", "-A")
    found = [x for x in sh("git", "diff", "--cached").splitlines() if re.search(r"/home/|@(?!example\.|pytest|property|staticmethod|dataclass)\w+\.\w|" + R.split("/")[0], x)]
    assert not found, found                                       # nothing personal may leave the machine
    sh("git", "commit", "-qm", title); print(sh("git", "show", "--stat", "--format=%an %ae %s", "HEAD"))
    if "--dry" in sys.argv:
        sh("git", "checkout", "-q", "main"); sh("git", "branch", "-q", "-D", branch); return
    sha = sh("git", "rev-parse", "HEAD"); sh("git", "push", "-q", "origin", branch)
    began = time.time()
    url = sh("gh", "pr", "create", "-R", R, "-H", branch, "-B", "main", "-t", title, "-b", "Lab change. Merged by a script; no person reviewed it.")
    run = wait_run("tests.yml", sha)
    rec.update(tests=run["conclusion"], pr=int(url.rsplit("/", 1)[1]))
    if run["conclusion"] != "success":
        (OUT / "releases.jsonl").open("a").write(json.dumps(rec) + "\n"); sys.exit("tests are red; nothing merged")
    sh("gh", "pr", "merge", str(rec["pr"]), "-R", R, "--squash", "--delete-branch")
    main_sha = api("branches/main")["commit"]["sha"]; rec["commit"] = main_sha[:7]
    sh("git", "checkout", "-q", "main"); sh("git", "fetch", "-q", "origin"); sh("git", "reset", "-q", "--hard", "origin/main"); sh("git", "branch", "-q", "-D", branch)
    sh("gh", "workflow", "run", "rollout.yml", "-R", R, "--ref", "main"); time.sleep(4)
    run = wait_run("rollout.yml", main_sha, ("completed", "waiting"))
    if run["status"] == "waiting":
        pend = api(f"actions/runs/{run['id']}/pending_deployments")
        api(f"actions/runs/{run['id']}/pending_deployments", "-X", "POST", "-F", f"environment_ids[]={pend[0]['environment']['id']}",
            "-f", "state=approved", "-f", "comment=Scripted lab approval. No person reviewed this release.")
        rec["approved"] = "scripted"; time.sleep(5); run = wait_run("rollout.yml", main_sha)
    rec.update(rollout=run["conclusion"], run=run["id"], minutes=round((time.time() - began) / 60, 1))
    log = sh("gh", "run", "view", str(run["id"]), "-R", R, "--log")
    rec["reports"] = [json.loads(m) for m in re.findall(r"Z (\{\"environment.*\})", log)]
    (OUT / f"log-{label}.txt").write_text(log)
    with open(OUT / "releases.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
