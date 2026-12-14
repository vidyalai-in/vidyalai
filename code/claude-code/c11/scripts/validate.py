"""Run each PR's own test files on the gold and planted versions (no model involved)."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c11_review as r, hard_tasks
out = {}
ids = sys.argv[1:] or list(r.PLANTS) + r.CLEAN
for tid in ids:
    m = r.meta(tid)
    res = {}
    for variant in (["gold", "planted"] if tid in r.PLANTS else ["gold"]):
        wd = r.build(tid, "planted" if variant == "planted" else "clean")
        env = dict(os.environ, **hard_tasks.dev_env(wd))
        p = subprocess.run(["python", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *m["test_files"]],
                           cwd=wd, env=env, capture_output=True, text=True, timeout=900)
        res[variant] = dict(rc=p.returncode, tail=p.stdout.strip().splitlines()[-1:] )
        r.remove(wd)
    out[tid] = res
    print(tid, json.dumps(res), flush=True)
path = r.OUT / "validate.json"
old = json.loads(path.read_text()) if path.exists() else {}
old.update(out); path.write_text(json.dumps(old, indent=1))
