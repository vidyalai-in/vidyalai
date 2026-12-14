"""Run a Python snippet on a PR's main (before) and pr (after, clean or planted) trees. Usage: check_claim.py TASK CODE"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c11_review as r, hard_tasks
tid, code = sys.argv[1], sys.argv[2]
wd = r.build(tid, "planted" if tid in r.PLANTS else "clean")
env = dict(os.environ, **hard_tasks.dev_env(wd))
for ref in ("main", "pr"):
    subprocess.run(["git", "-C", str(wd), "checkout", "-q", ref], check=True)
    p = subprocess.run(["python", "-c", code], cwd=wd, env=env, capture_output=True, text=True, timeout=300)
    print(f"[{ref}] rc={p.returncode}", (p.stdout + p.stderr).strip()[-700:])
r.remove(wd)
