"""Part 11, demo 2: the same faulty release staged or all at once (20 traffic seeds each), and answers compared side by side.
Runs scripts/deploy.py from a local clone; nothing touches GitHub. Writes s11/release/exposure.json"""
import json, math, os, random, subprocess, sys, tempfile
from pathlib import Path
S = Path.home() / ".cache/vidyalai-scratch/sdlc"; OUT = S / "s11/release"
rel = {r["label"]: r["commit"] for r in map(json.loads, (OUT / "releases.jsonl").read_text().splitlines())}
tmp = Path(tempfile.mkdtemp(prefix="s11-exposure-")); repo = tmp / "repo"
subprocess.run(["git", "clone", "-q", str(S / "github/repo"), str(repo)], check=True)
full = lambda s: subprocess.run(["git", "rev-parse", s], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
res = {"runs": []}
for steps in ("10,50,100", "100"):
    for seed in range(1, 21):
        subprocess.run([sys.executable, "scripts/deploy.py", "production", full(rel["r1"]), full(rel["r0"]), "--steps", steps, "--seed", str(seed), "--root", str(tmp / "host")], cwd=repo, capture_output=True, text=True)
        r = json.loads((tmp / "host/production/report.json").read_text())
        res["runs"].append(dict(steps=steps, seed=seed, result=r["result"], at=r["steps"][-1]["share"], errors=sum(s["new_errors"] for s in r["steps"]), after=r["errors_after"], switch=r["switch_seconds"]))
for steps in ("10,50,100", "100"):
    v = [r for r in res["runs"] if r["steps"] == steps]; e = sorted(r["errors"] for r in v)
    print(steps, "rolled back", sum(r["result"] == "rolled back" for r in v), "of", len(v), "at", [r["at"] for r in v], "errors mean", sum(e) / len(e), "range", e[0], e[-1], "after", sum(r["after"] for r in v), "switch max", max(r["switch"] for r in v))
# The chance that a step sees a fault, for a fault that hits a share f of requests. The rule: more than 1% errors.
def caught(n, f, limit=0.01):
    k = math.floor(limit * n + 1e-9) + 1
    return 1 - sum(math.comb(n, i) * f**i * (1 - f)**(n - i) for i in range(k))
res["caught"] = {f"{f}": {n: round(caught(n, f), 4) for n in (300, 1500, 3000)} for f in (.005, .01, .015, .02, .025, .05)}
for f, v in res["caught"].items(): print(f, v, "any step", round(1 - math.prod(1 - x for x in v.values()), 4))
# The same question to both versions: do the answers match?
os.chdir(repo); sys.path.insert(0, str(repo / "scripts")); import deploy as D
from http.client import HTTPConnection
def body(port, path):
    c = HTTPConnection("127.0.0.1", port, timeout=5); c.request("GET", path, headers={"X-Staff-Id": "probe"}); r = c.getresponse(); b = r.read(); c.close(); return r.status, b
res["compare"] = {}
for name, old, new in (("r2 (the fix) against r0", "r0", "r2"), ("r4 against r2", "r2", "r4"), ("r2 against itself", "r2", "r2")):
    root = tmp / "cmp" / name.split()[0] / old / new; root.mkdir(parents=True); db = root / "db"
    a = D.install(root, full(rel[old])); b = D.install(root, full(rel[new]))
    size = int(subprocess.run([sys.executable, str(repo / "scripts/seed.py"), "production", str(db)], cwd=a, env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(a)}, check=True, capture_output=True, text=True).stdout)
    pa, pb = D.start(a, 8101, db), D.start(b, 8102, db); assert D.ready(8101) and D.ready(8102)
    rng = random.Random(1); diff = 0; ex = None
    for _ in range(300):
        path = D.traffic(rng, size); x, y = body(8101, path), body(8102, path)
        if x != y: diff += 1; ex = ex or (path, x[1].decode()[-120:], y[1].decode()[-120:])
    pa.terminate(); pb.terminate(); pa.wait(); pb.wait(); res["compare"][name] = dict(different=diff, of=300, example=ex); print(name, diff, "of 300 differ", ex)
(OUT / "exposure.json").write_text(json.dumps(res, indent=1))
subprocess.run(["rm", "-r", str(tmp)], check=True)
