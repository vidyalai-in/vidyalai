"""Part 11, demo 1: replay consecutive commits of two Python repos and compare test selection with full runs.

  python3 s11_tia.py map REPO      coverage map (which test ran which function) for every commit needed
  python3 s11_tia.py mutate REPO   seed small faults into each commit's changed lines, run the full suite on each
  python3 s11_tia.py analyze       selections, misses, stale maps -> results.json
Runs third-party code, so every test run goes through box.sh: no network, no home directory.
"""
import ast, gzip, hashlib, json, os, random, re, shutil, sqlite3, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue

W = Path.home() / ".cache/vidyalai-scratch/sdlc/s11/tia"
REPOS = {"click": dict(pkg="src/click", pp="/w/src:/w"), "boltons": dict(pkg="boltons", pp="/w")}
N, BACK, JOBS, PER_STEP, SEED = 150, 50, 4, 3, 11
CONFIG = re.compile(r"^(pyproject\.toml|setup\.(cfg|py)|tox\.ini|uv\.lock|pytest\.ini|requirements.*)$")

def git(repo, *a):
    return subprocess.run(["git", "-C", str(W / f"{repo}.src"), *a], capture_output=True, text=True, check=True).stdout

def commits(repo):
    """Newest last. The last N are replayed; the BACK before them only feed stale maps."""
    return git(repo, "log", "--first-parent", "-n", str(N + BACK + 1), "--format=%H").split()[::-1]

def show(repo, c, path):
    r = subprocess.run(["git", "-C", str(W / f"{repo}.src"), "show", f"{c}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None

def tree_key(repo, c):
    """Commits with the same package, tests and config give the same test result."""
    ls = git(repo, "ls-tree", c)
    rows = [l for l in ls.splitlines() if CONFIG.match(l.split("\t")[1]) or l.split("\t")[1] in ("tests", "src", "boltons")]
    return hashlib.sha1("\n".join(rows).encode()).hexdigest()[:16]

def functions(source):
    """line -> function whose BODY holds it. Everything else, `def` lines included, runs at import: '<import>'."""
    owner = {}
    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + ch.name
                if not prefix.endswith("()."):            # a nested function belongs to its outermost function
                    for ln in range(ch.body[0].lineno, ch.end_lineno + 1): owner[ln] = name
                    if ch.body[0].lineno == ch.lineno: owner.pop(ch.lineno, None)
            elif isinstance(ch, ast.ClassDef): walk(ch, prefix + ch.name + ".")
            else: walk(ch, prefix)
    try: walk(ast.parse(source), "")
    except SyntaxError: pass                              # a broken commit: treat every line as import-time
    return owner

def run_tests(repo, d, cov=False, only=None, timeout=900):
    out = d / ".s11"; shutil.rmtree(out, ignore_errors=True); out.mkdir()
    cmd = [str(W / "box.sh"), str(d), "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "s11plug", "--timeout=20", "--continue-on-collection-errors", "--tb=no", "--no-header"]
    if cov:
        (out / "covrc").write_text(f"[run]\ndata_file=/w/.s11/cov\nsource=/w/{REPOS[repo]['pkg']}\n")
        cmd += [f"--cov=/w/{REPOS[repo]['pkg']}", "--cov-config=/w/.s11/covrc", "--cov-context=test", "--cov-report="]
    cmd += only or ["tests"]
    t = time.time()
    try:
        subprocess.run(cmd, env={**os.environ, "PP": REPOS[repo]["pp"]}, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, time.time() - t
    f = out / "tests.jsonl"
    rows = [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else None
    return rows, time.time() - t

def checkout(d, c):
    subprocess.run(["git", "-C", str(d), "checkout", "-q", "-f", "--detach", c], check=True)
    subprocess.run(["git", "-C", str(d), "clean", "-fdqx"], check=True)

def pool(repo, items, fn):
    dirs = Queue()
    for k in range(JOBS):
        d = W / "wt" / f"{repo}-{k}"
        if not d.exists(): git(repo, "worktree", "add", "-q", "--detach", str(d), "HEAD")
        dirs.put(d)
    def one(x):
        d = dirs.get()
        try: return fn(d, x)
        finally: dirs.put(d)
    with ThreadPoolExecutor(JOBS) as ex: return list(ex.map(one, items))

def read_cov(repo, d):
    pkg = REPOS[repo]["pkg"]; db = sqlite3.connect(d / ".s11/cov")
    ctx = dict(db.execute("select id, context from context")); files = dict(db.execute("select id, path from file"))
    from coverage.numbits import numbits_to_nums
    tests, idx, m = [], {}, {}
    for fid, cid, bits in db.execute("select file_id, context_id, numbits from line_bits"):
        name = ctx[cid].rsplit("|", 1)[0]
        path = files[fid].removeprefix("/w/")
        if path not in m: m[path] = {"_o": functions((d / path).read_text()), "f": {}}
        own = m[path]
        if not name: continue
        i = idx.setdefault(name, len(idx))
        if i == len(tests): tests.append(name)
        for ln in numbits_to_nums(bits): own["f"].setdefault(own["_o"].get(ln, "<import>"), set()).add(i)
    return dict(tests=tests, files={p: {f: sorted(s) for f, s in v["f"].items()} for p, v in m.items()})

def do_map(repo):
    (W / "maps" / repo).mkdir(parents=True, exist_ok=True)
    todo = {}
    for c in commits(repo): todo.setdefault(tree_key(repo, c), c)
    todo = [(k, c) for k, c in todo.items() if not (W / "maps" / repo / f"{k}.json.gz").exists()]
    print(repo, "maps to build", len(todo), flush=True)
    def one(d, kc):
        k, c = kc; checkout(d, c)
        rows, wall = run_tests(repo, d, cov=True)
        if rows is None:                                  # the suite can't start on this commit
            print(repo, c[:8], "UNTESTABLE", flush=True); return
        m = read_cov(repo, d); m.update(commit=c, results=rows, wall_cov=round(wall, 2))
        rows2, wall2 = run_tests(repo, d)                  # a second, plain run: baseline and flaky check
        m.update(results2=rows2, wall_plain=round(wall2, 2))
        with gzip.open(W / "maps" / repo / f"{k}.json.gz", "wt") as f: json.dump(m, f)
        bad = [r[0] for r in rows if r[1] == "failed"]; bad2 = [r[0] for r in rows2 if r[1] == "failed"]
        print(repo, c[:8], len(rows), "failed", len(bad), len(bad2), f"{wall:.0f}s {wall2:.0f}s", flush=True)
    pool(repo, todo, one)

def added_lines(repo, p, c, path):
    """{side: set of line numbers} of the diff p..c for one file."""
    old, new = set(), set()
    for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", git(repo, "diff", "-U0", "--no-renames", p, c, "--", path), re.M):
        a, n, b, k = int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1)
        old |= set(range(a, a + n)); new |= set(range(b, b + k))
    return old, new

# ---- faults -------------------------------------------------------------------------------------------------
SWAP = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">", "in": "not in", "not in": "in", "is": "is not", "is not": "is"}

def candidates(source, lines):
    """Every small fault that can be made on one of `lines`: (line, kind, start, end, replacement)."""
    text = source.splitlines(keepends=True); starts = [0]
    for l in text: starts.append(starts[-1] + len(l.encode()))
    raw = source.encode(); pos = lambda ln, col: starts[ln - 1] + col
    seg = lambda n: (pos(n.lineno, n.col_offset), pos(n.end_lineno, n.end_col_offset))
    try: tree = ast.parse(source)
    except SyntaxError: return []
    skip, out = set(), []
    for n in ast.walk(tree):
        for f in ("annotation", "returns"):
            if isinstance(getattr(n, f, None), ast.AST): skip |= {id(x) for x in ast.walk(getattr(n, f))}
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
            skip |= {id(n.body[0]), id(n.body[0].value)}
        if isinstance(n, ast.JoinedStr): skip |= {id(x) for x in ast.walk(n)}
        if isinstance(n, ast.If) and "TYPE_CHECKING" in ast.unparse(n.test): skip |= {id(x) for x in ast.walk(n)}
    for n in ast.walk(tree):
        if id(n) in skip or not hasattr(n, "lineno") or n.lineno not in lines: continue
        a, b = seg(n); src = raw[a:b].decode()
        if isinstance(n, ast.Compare) and len(n.ops) == 1:
            x, y = seg(n.left)[1], seg(n.comparators[0])[0]; op = raw[x:y].decode(); core = op.strip(" ()\n\\")
            if core in SWAP: out.append((n.lineno, "comparison", x, y, op.replace(core, SWAP[core], 1)))
        elif isinstance(n, ast.BoolOp):
            x, y = seg(n.values[0])[1], seg(n.values[1])[0]; op = raw[x:y].decode(); w = "and" if isinstance(n.op, ast.And) else "or"
            if re.search(rf"\b{w}\b", op): out.append((n.lineno, "and/or", x, y, re.sub(rf"\b{w}\b", "or" if w == "and" else "and", op, count=1)))
        elif isinstance(n, ast.Constant) and n.value in (True, False) and isinstance(n.value, bool): out.append((n.lineno, "boolean", a, b, str(not n.value)))
        elif isinstance(n, ast.Constant) and isinstance(n.value, int): out.append((n.lineno, "number", a, b, str(n.value + 1)))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip(): out.append((n.lineno, "text", a, b, repr("XX" + n.value)))
        elif isinstance(n, ast.Return) and n.value is not None and src != "return None": out.append((n.lineno, "return", a, b, "return None"))
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not): out.append((n.lineno, "not", a, b, "bool(" + raw[slice(*seg(n.operand))].decode() + ")"))
        elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Call): out.append((n.lineno, "dropped call", a, b, "pass"))
    return out

def plan_faults(repo):
    cs = commits(repo); plan = []
    for p, c in list(zip(cs, cs[1:]))[-N:]:
        rng = random.Random(f"{SEED}{c}"); pkg = REPOS[repo]["pkg"]; cand = []
        for path in git(repo, "diff", "--name-only", "--no-renames", "--diff-filter=AM", p, c, "--", pkg).split():
            if not path.endswith(".py"): continue
            src, own = show(repo, c, path), functions(show(repo, c, path))
            for x in candidates(src, added_lines(repo, p, c, path)[1]): cand.append((path, own.get(x[0], "<import>"), *x))
        rng.shuffle(cand); used = set(); k = 0
        for x in cand:
            if k == PER_STEP: break
            if (x[0], x[2]) in used: continue
            s = show(repo, c, x[0]).encode(); new = (s[:x[4]] + x[6].encode() + s[x[5]:]).decode()
            try: compile(new, x[0], "exec")
            except SyntaxError: continue
            used.add((x[0], x[2])); k += 1
            plan.append(dict(id=f"{c[:8]}-{k}", parent=p, commit=c, path=x[0], func=x[1], line=x[2], kind=x[3], start=x[4], end=x[5], new=x[6], old=s[x[4]:x[5]].decode()))
    return plan

def apply_fault(d, f):
    s = (d / f["path"]).read_bytes(); assert s[f["start"]:f["end"]].decode() == f["old"]
    (d / f["path"]).write_bytes(s[:f["start"]] + f["new"].encode() + s[f["end"]:])

def failing(rows, base):
    """Tests that fail or vanish with the fault, out of those that pass without it."""
    if rows is None: return sorted(base)
    ok = {r[0] for r in rows if r[1] != "failed"}
    return sorted(base - ok)

def load_map(repo, c, _cache={}):
    k = (repo, tree_key(repo, c))
    if k not in _cache:
        with gzip.open(W / "maps" / repo / f"{k[1]}.json.gz", "rt") as f: _cache[k] = json.load(f)
    return _cache[k]

def baseline(m):
    p = lambda rows: {r[0] for r in rows if r[1] == "passed"}
    return p(m["results"]) & p(m["results2"])

def do_mutate(repo):
    out = W / f"faults-{repo}.jsonl"; done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    plan = [f for f in plan_faults(repo) if f["id"] not in done]; print(repo, "faults to run", len(plan), flush=True)
    bases = {f["commit"]: baseline(load_map(repo, f["commit"], {})) for f in plan}     # {}: do not keep every map in memory
    def one(d, f):
        checkout(d, f["commit"]); apply_fault(d, f)
        rows, wall = run_tests(repo, d); fail = failing(rows, bases[f["commit"]])
        if fail:                                          # keep only failures that repeat
            rows2, _ = run_tests(repo, d); fail = sorted(set(fail) & set(failing(rows2, bases[f["commit"]])))
        with open(out, "a") as h: h.write(json.dumps({**f, "fail": fail, "timed_out": rows is None, "wall": round(wall, 1)}) + "\n")
        print(repo, f["id"], f["kind"], f["func"], "fails", len(fail), flush=True)
    pool(repo, plan, one)

if __name__ == "__main__":
    {"map": do_map, "mutate": do_mutate}[sys.argv[1]](sys.argv[2])
