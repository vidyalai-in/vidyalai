"""Run the published pick_tests.py on real commits and compare with the lab's "safe" rule. Usage: s11_check_pick.py REPO STEP [STEP ...]"""
import json, subprocess, sys
from pathlib import Path
import s11_tia as L, s11_analyze_tia as A
repo = sys.argv[1]; cs = L.commits(repo); pkg = L.REPOS[repo]["pkg"]; d = L.W / "wt" / f"{repo}-a"
if not d.exists(): L.git(repo, "worktree", "add", "-q", "--detach", str(d), "HEAD")
for k in map(int, sys.argv[2:]):
    i = len(cs) - L.N + k; p, c = cs[i - 1], cs[i]; L.checkout(d, p)
    (d / "covrc").write_text(f"[run]\nrelative_files = true\nsource = {pkg}\n")
    L.subprocess.run([str(L.W / "box.sh"), str(d), "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--timeout=20", "--cov", "--cov-config=covrc", "--cov-context=test", "--cov-report=", "tests"], env={**L.os.environ, "PP": L.REPOS[repo]["pp"]}, capture_output=True)
    (d / ".coverage.commit").write_text(p + "\n")
    subprocess.run(["git", "-C", str(d), "checkout", "-q", "--detach", c], check=True)
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("pick_tests.py")), p, pkg, "tests"], cwd=d, capture_output=True, text=True)
    m = L.load_map(repo, p, {}); now = L.load_map(repo, c, {}); known = {x[0] for x in now["results2"] if not x[0].startswith("COLLECT")}
    want = A.picks(repo, p, c, m, known)[0]["safe"]; lines = r.stdout.splitlines()
    got = known if lines == ["tests"] else {t for t in known if any(t == x or t.startswith(x + "::") for x in lines)}
    print(repo, k, c[:8], "rc", r.returncode, "picked", len(got), "lab", len(want), "SAME" if got == want else f"DIFF only-pick {sorted(got - want)[:3]} only-lab {sorted(want - got)[:3]}", r.stderr.strip()[-160:], flush=True)
    for f in ("covrc", ".coverage", ".coverage.commit"): (d / f).unlink(missing_ok=True)
