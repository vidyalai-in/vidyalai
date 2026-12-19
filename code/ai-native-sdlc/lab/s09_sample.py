"""Draw the sample, fetch what the model will see (read-only), and run the frozen rule script on the whole population.
Writes s09/sample.json, s09_raw/inputs/*.json (scratch only) and s09/rules.json."""
import collections, concurrent.futures as cf, json, os, pathlib, random, re, subprocess, sys, tomllib
R = pathlib.Path(__file__).resolve().parents[1]; S = R / "s09"; sys.path.insert(0, str(S)); from risk_tier import tier
from s09_outcomes_repo import REPO
pop = json.loads((S / "pop.json").read_text()); caused = set(json.loads((S / "labels.json").read_text())["caused_problem"])
for k, v in pop.items(): v["bad"] = v["reverted"] or k in caused
(S / "pop.json").write_text(json.dumps(pop))
bad = sorted(k for k, v in pop.items() if v["bad"]); rnd = random.Random(20261219)
if len(bad) > 65: bad = sorted(rnd.sample(bad, 65))
others = []
for r, n in dict(core=36, uv=12, pandas=8, sqlglot=6).items(): others += sorted(rnd.sample(sorted(k for k, v in pop.items() if v["repo"] == r and not v["bad"]), n))
repeat = sorted(rnd.sample(bad, 13) + rnd.sample(others, 13)); order = bad + others; rnd.shuffle(order)
(S / "sample.json").write_text(json.dumps(dict(bad=bad, others=others, repeat=repeat, order=order), indent=1)); print("bad", len(bad), "others", len(others), collections.Counter(pop[k]["repo"] for k in bad))

def rules(r):
    policy = tomllib.loads((S / "policies" / f"{r}.toml").read_text()); P = [v for v in pop.values() if v["repo"] == r]; files, cur = {}, None
    have = subprocess.run(["git", "-C", str(R / f"prdata/git/{r}.git"), "cat-file", "--batch-check=%(objectname)"], input="\n".join(v["oid"] for v in P), capture_output=True, text=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}).stdout
    missing = [v for v in P if f"{v['oid']} missing" in have]          # merge commit not in the clone (22, all sqlglot): ask GitHub for the file list
    for v in missing: files[v["oid"]] = json.loads(subprocess.run(["gh", "api", "--paginate", f"repos/{REPO[r]}/pulls/{v['n']}/files?per_page=100", "--jq", "[.[].filename]"], capture_output=True, text=True, check=True).stdout)
    txt = subprocess.run(["git", "-C", str(R / f"prdata/git/{r}.git"), "-c", "core.quotepath=off", "log", "--no-walk=unsorted", "--stdin", "--no-renames", "-m", "--first-parent", "--format=%x1e%H", "--name-only"],
        input="\n".join(v["oid"] for v in P if v not in missing), capture_output=True, text=True, errors="replace", check=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}).stdout
    for line in txt.split("\n"):
        if line.startswith("\x1e"): cur = files.setdefault(line[1:], [])
        elif line: cur.append(line)
    out = {}
    for v in P:
        fs = files.get(v["oid"]) or []
        if fs: out[f"{r}/{v['n']}"] = tier([(f, v["lines"] if i == 0 else 0) for i, f in enumerate(fs)], policy)
    return out
def clean(text, n):
    text = re.sub(r"<!--.*?(-->|\Z)", "", text or "", flags=re.S); keep, cut = [], 0
    for line in text.split("\n"):
        if any(int(x) > n for x in re.findall(r"(?:#|/pull/|/issues/)(\d{3,7})\b", line)): cut += 1
        else: keep.append(re.sub(r"@[\w-]+(?:\[bot\])?", "@user", line))
    return "\n".join(keep).strip(), cut
def fetch(k):
    f = S.parent / "s09_raw/inputs" / (k.replace("/", "-") + ".json")
    if f.exists(): return k
    r, n = k.split("/"); api = lambda path, *h: subprocess.run(["gh", "api", *h, path], capture_output=True, text=True, errors="replace")
    d = json.loads(api(f"repos/{REPO[r]}/pulls/{n}").stdout); body, cut = clean(d["body"], int(n)); title, _ = clean(d["title"], 10**9)
    fl = [x for p in range(1, 4) for x in json.loads(api(f"repos/{REPO[r]}/pulls/{n}/files?per_page=100&page={p}").stdout)] if d["changed_files"] > 100 else json.loads(api(f"repos/{REPO[r]}/pulls/{n}/files?per_page=100").stdout)
    diff = "\n".join(f"--- {x['filename']}\n{x.get('patch', '(no text diff)')}" for x in fl)
    f.write_text(json.dumps(dict(title=title, body=body, lines_removed=cut, files=[[x["filename"], x["additions"], x["deletions"]] for x in fl], add=d["additions"], rem=d["deletions"], n=d["changed_files"], diff=diff))); return k
if __name__ == "__main__":
    (S.parent / "s09_raw/inputs").mkdir(exist_ok=True)
    with cf.ThreadPoolExecutor(8) as ex:
        a = [ex.submit(rules, r) for r in REPO]; b = [ex.submit(fetch, k) for k in order]
        res = {}; [res.update(x.result()) for x in a]; [x.result() for x in b]
    (S / "rules.json").write_text(json.dumps(res)); print("rules on", len(res), "of", len(pop), "| fetched", len(list((S.parent / "s09_raw/inputs").iterdir())))
