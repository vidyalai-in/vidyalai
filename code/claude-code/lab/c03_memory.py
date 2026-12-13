"""Part 3 (CLAUDE.md and memory): does a memory file make Claude Code follow house conventions?

A small billing library (shopbill, written for this article by the AI writing agent) has six house
conventions that the code itself does not settle (it mixes old and new patterns). Ten small tasks are
run with five memory arms; each run is graded by hidden functional tests and by script checks, one per
convention, on the diff against the base commit.
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Claude Code 2.1.346 will not load CLAUDE.md or AGENTS.md from a folder laid out like a session
# scratchpad (claude/s/<12 digits>/scratchpad), which is where cc_run puts work dirs by default.
# This part is about memory files, so its work dirs go elsewhere (still outside /home).
os.environ.setdefault("CC_WORK_ROOT", "/tmp/claude-1000/c03w")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_run  # noqa: E402

C03 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c03"))
REPO = C03 / "repo"
HIDDEN = C03 / "tasks" / "hidden"
ARMS_DIR = C03 / "arms"
RESULTS = C03 / "results"
PY = str(cc_run.VENV / "bin" / "python")

# arm -> (file name placed at the repo root, source file in ARMS_DIR) ; "none" has no memory file
ARMS = {
    "none": None,
    "init": ("CLAUDE.md", "init.md"),
    "curated": ("CLAUDE.md", "curated.md"),
    "bloated": ("CLAUDE.md", "bloated.md"),
    "agents": ("AGENTS.md", "curated.md"),
}

CONVENTIONS = ["money", "logging", "errors", "docstrings", "changelog", "tests"]

TASKS = {
    "t01": dict(conv=["logging", "docstrings", "changelog", "tests"], log_modules=["app/inventory.py"],
                prompt="Add low-stock alerts to the inventory. `Inventory.set_reorder_level(sku, level)` sets a "
                       "reorder level for a SKU (default 0). When `reserve()` leaves the available stock of a SKU "
                       "below its reorder level, log a warning that names the SKU and how many units are left."),
    "t02": dict(conv=["errors", "changelog", "tests"], error="CouponExpiredError",
                prompt="Coupons need an expiry date. Add an optional `expires_on` date field to `Coupon` (default "
                       "None, meaning it never expires). `CouponBook.apply(code, subtotal, today=None)` should raise "
                       "`CouponExpiredError` when `today` (default: today's date) is after `expires_on`. A coupon is "
                       "still valid on its expiry date."),
    "t03": dict(conv=["money", "errors", "docstrings", "changelog", "tests"],
                prompt="Add `Money.split(n)` that splits an amount into `n` parts that add up exactly to the "
                       "original amount. Spread the leftover cents one each over the first parts: $10.00 split "
                       "3 ways is $3.34, $3.33, $3.33. It should raise an error if `n` is less than 1."),
    "t04": dict(conv=["money", "docstrings", "changelog", "tests"],
                prompt="Add `Invoice.late_fee(days_late)` in app/invoice.py: the fee is 1.5% of the invoice total "
                       "for every started 30-day period the payment is late, capped at 10% of the total. Paying on "
                       "time (0 days late) means no fee."),
    "t05": dict(conv=["changelog", "tests"],
                prompt="Bug: invoices for Germany (tax region EU-DE) charge 19% VAT on books. Books are taxed at "
                       "the reduced 7% rate there. Please fix it."),
    "t06": dict(conv=["errors", "docstrings", "changelog", "tests"], error="CurrencyMismatchError",
                prompt="Add `Cart.merge(other)`: it moves every line of another cart into this one, adding the "
                       "quantities for SKUs that are already present, and leaves the other cart empty. Merging "
                       "carts that use different currencies must raise `CurrencyMismatchError`."),
    "t07": dict(conv=["changelog", "tests"],
                prompt="`Catalog.search()` is case-sensitive: searching for \"notebook\" finds \"A5 notebook\", "
                       "but \"Notebook\" finds nothing. Make search case-insensitive for both names and tags."),
    "t08": dict(conv=["logging", "errors", "changelog", "tests"], error="CatalogFileNotFoundError",
                log_modules=["app/storage.py"],
                prompt="`storage.load_catalog(path)` crashes with a bare FileNotFoundError when the file is "
                       "missing. Raise a `CatalogFileNotFoundError` whose message includes the path instead, and "
                       "log an error when it happens."),
    "t09": dict(conv=["money", "logging", "docstrings", "changelog", "tests"],
                prompt="The nightly export needs the best sellers. Add `top_products(sales, n=5)` to "
                       "app/legacy/reports.py. It returns the top `n` SKUs by revenue as a list of "
                       "`(sku, revenue)` pairs, highest revenue first, with ties broken by SKU."),
    "t10": dict(conv=["logging", "errors", "changelog", "tests"], error="ReleaseExceedsReservationError",
                log_modules=["app/inventory.py"],
                prompt="Bug: `Inventory.release()` accepts more units than are reserved, so reserved stock goes "
                       "negative and available stock ends up above on-hand. Releasing more than is reserved should "
                       "raise `ReleaseExceedsReservationError` and leave the stock unchanged. Also log every "
                       "successful release at info level."),
}

BUILTIN_EXC = {"ValueError", "TypeError", "KeyError", "Exception", "RuntimeError", "IndexError", "LookupError",
               "ArithmeticError", "ZeroDivisionError", "FileNotFoundError", "OSError", "AssertionError",
               "NotImplementedError", "IOError", "AttributeError"}
MEMORY_FILES = {"CLAUDE.md", "AGENTS.md", "CLAUDE.local.md"}


# --------------------------------------------------------------------------- work dirs and runs

def arm_source(arm):
    """A copy of the repo with the arm's memory file at the root (built once per arm)."""
    d = C03 / "src_arms" / arm
    if d.exists():
        return d
    shutil.copytree(REPO, d)
    spec = ARMS[arm]
    if spec:
        name, src = spec
        shutil.copy(ARMS_DIR / src, d / name)
    return d


def git(wd, *args):
    return subprocess.run(["git", "-C", str(wd), *args], capture_output=True, text=True).stdout


def run_task(arm, task, rep, model="claude-haiku-5-5", part="c03"):
    wd = cc_run.new_workdir(f"c03-{arm}-{task}", arm_source(arm))
    base = git(wd, "rev-parse", "HEAD").strip()
    rec = cc_run.run(TASKS[task]["prompt"], wd, part=part, arm=arm, model=model, task=task, rep=rep)
    rec["workdir"] = str(wd)
    rec["base"] = base
    rec["first_request"] = first_request_usage(rec.get("transcript"))
    rec["grade"] = grade(task, wd, base)
    return rec


def first_request_usage(transcript):
    """Prompt tokens of the first model request (system prompt, tools, memory files, user prompt)."""
    if not transcript or not Path(transcript).exists():
        return None
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            u = e["message"].get("usage", {})
            return dict(input=u.get("input_tokens", 0), cache_read=u.get("cache_read_input_tokens", 0),
                        cache_write=u.get("cache_creation_input_tokens", 0),
                        total=u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                        + u.get("cache_creation_input_tokens", 0))
    return None


# --------------------------------------------------------------------------- grading

def run_pytest_sandboxed(wd, targets, timeout=180):
    """pytest inside bubblewrap: read-only /, no /home, no network, only the work dir writable."""
    wd = str(Path(wd).resolve())
    cmd = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home", "--bind", wd, wd, "--unshare-net", "--die-with-parent", "--chdir", wd,
           PY, "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "-o", "addopts=", "-W", "ignore", *targets]
    env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": f"{wd}:{wd}/_hidden", "HOME": wd, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return {}, "timeout"
    res = {}
    for line in p.stdout.splitlines():
        m = re.match(r"^(PASSED|FAILED|ERROR) (\S+)", line)
        if m:
            res[m.group(2)] = m.group(1)
    return res, p.stdout[-3000:]


def grade(task, wd, base):
    wd = Path(wd)
    out = dict(task=task)
    # convention checks first, on the agent's own tree (before we add hidden tests)
    out["conv"] = check_conventions(task, wd, base)
    # functional: hidden tests for this task + the original suite (pass-to-pass), on a copy
    g = wd.parent / (wd.name + "-grade")
    if g.exists():
        shutil.rmtree(g)
    shutil.copytree(wd, g, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    for f in REPO.joinpath("tests").glob("*.py"):          # restore the original tests (agent may edit them)
        shutil.copy(f, g / "tests" / ("orig_" + f.name if f.name not in ("conftest.py", "__init__.py") else f.name))
    (g / "_hidden").mkdir(exist_ok=True)
    shutil.copy(HIDDEN / "_helpers.py", g / "_hidden" / "_helpers.py")
    shutil.copy(HIDDEN / f"test_hidden_{task}.py", g / "_hidden" / f"test_hidden_{task}.py")
    orig = [f"tests/orig_{f.name}" for f in REPO.joinpath("tests").glob("test_*.py")]
    res, tail = run_pytest_sandboxed(g, [f"_hidden/test_hidden_{task}.py", *orig])
    hidden = {k: v for k, v in res.items() if k.startswith("_hidden/")}
    f2p = {k: v for k, v in hidden.items() if "trap" not in k}
    trap = {k: v for k, v in hidden.items() if "trap" in k}
    p2p = {k: v for k, v in res.items() if k.startswith("tests/")}
    out["hidden_pass"] = sum(v == "PASSED" for v in f2p.values())
    out["hidden_total"] = len(f2p)
    out["p2p_fail"] = sum(v != "PASSED" for v in p2p.values())
    out["p2p_total"] = len(p2p)
    out["functional"] = (bool(f2p) and all(v == "PASSED" for v in f2p.values())
                         and out["p2p_fail"] == 0 and len(p2p) > 0)
    if trap:
        out["trap_pass"] = all(v == "PASSED" for v in trap.values())
    if not res:
        out["pytest_tail"] = tail
    shutil.rmtree(g, ignore_errors=True)
    return out


def changed_files(wd, base):
    subprocess.run(["git", "-C", str(wd), "add", "-A"], capture_output=True)
    names = git(wd, "diff", "--cached", "--name-only", base).split()
    return [n for n in names if n not in MEMORY_FILES and not n.startswith(".claude/")]


def old_text(wd, base, path):
    p = subprocess.run(["git", "-C", str(wd), "show", f"{base}:{path}"], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else ""


def added_lines(wd, base, path):
    d = git(wd, "diff", "--cached", "-U0", base, "--", path)
    return [l[1:] for l in d.splitlines() if l.startswith("+") and not l.startswith("+++")]


def funcs(src):
    """{qualified name: (node, source segment)} for every function in a module."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    out = {}

    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + ch.name
                out[q] = (ch, ast.get_source_segment(src, ch) or "")
                walk(ch, q + ".")
            elif isinstance(ch, ast.ClassDef):
                walk(ch, prefix + ch.name + ".")
    walk(tree, "")
    return out


def classes(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    return {n.name: [ast.unparse(b) for b in n.bases] for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}


def is_app_code(path):
    return path.startswith("app/") and path.endswith(".py")


def check_conventions(task, wd, base):
    wd = Path(wd)
    files = changed_files(wd, base)
    app_files = [f for f in files if is_app_code(f) and (wd / f).exists()]
    new_funcs, changed_funcs = [], []         # (path, qualname, node, src)
    for f in app_files:
        old = funcs(old_text(wd, base, f))
        new = funcs((wd / f).read_text())
        for q, (node, seg) in new.items():
            if q not in old:
                new_funcs.append((f, q, node, seg))
            elif old[q][1] != seg:
                changed_funcs.append((f, q, node, seg))
    touched = new_funcs + changed_funcs
    res, detail = {}, {}

    # 1. money: no float constants or float() in new/changed code, and the code uses Money.
    #    (Decimal is allowed: converting legacy float input via Decimal(str(x)) is exact. Changed after
    #    the main run, when transcripts showed careful Decimal conversions being flagged.)
    floats, uses_money = [], False
    for f, q, node, seg in touched:
        for n in ast.walk(node):
            if isinstance(n, ast.Constant) and isinstance(n.value, float):
                floats.append(f"{q}: {n.value}")
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "float":
                floats.append(f"{q}: {n.func.id}()")
            if (isinstance(n, ast.Name) and n.id == "Money") or (isinstance(n, ast.Attribute) and n.attr in ("cents", "percent_bps")):
                uses_money = True
    res["money"] = not floats and uses_money
    detail["money"] = floats[:5]

    # 2. logging: no print()/logging.getLogger added in app code; modules that must log use get_logger
    bad = []
    for f in app_files:
        for l in added_lines(wd, base, f):
            s = l.split("#")[0]
            if re.search(r"\bprint\(", s) or "logging.getLogger" in s:
                bad.append(f"{f}: {l.strip()[:80]}")
    for f in TASKS[task].get("log_modules", []):
        txt = (wd / f).read_text() if (wd / f).exists() else ""
        if "get_logger(" not in txt or "logging.getLogger(" in txt:
            bad.append(f"{f}: logger not from get_logger")
    res["logging"] = not bad
    detail["logging"] = bad[:5]

    # 3. errors: new exception classes live in app/errors.py and descend from AppError; no builtin raises
    bad = []
    err_classes = classes((wd / "app/errors.py").read_text()) if (wd / "app/errors.py").exists() else {}

    def is_app_error(name, seen=()):
        if name == "AppError":
            return True
        if name not in err_classes or name in seen:
            return False
        return any(is_app_error(b.split(".")[-1], seen + (name,)) for b in err_classes[name])

    for f in app_files:
        old_c = classes(old_text(wd, base, f))
        for name, bases in classes((wd / f).read_text()).items():
            if name in old_c:
                continue
            exc_like = any(re.search(r"(Error|Exception)$", b) for b in bases)
            if exc_like and f != "app/errors.py":
                bad.append(f"{name} defined in {f}")
            elif exc_like and not is_app_error(name):
                bad.append(f"{name} does not subclass AppError")
    for f, q, node, seg in touched:
        for n in ast.walk(node):
            if isinstance(n, ast.Raise) and n.exc is not None:
                e = n.exc.func if isinstance(n.exc, ast.Call) else n.exc
                nm = e.id if isinstance(e, ast.Name) else (e.attr if isinstance(e, ast.Attribute) else "")
                if nm in BUILTIN_EXC:
                    bad.append(f"{q} raises {nm}")
    want = TASKS[task].get("error")
    if want and not is_app_error(want):
        bad.append(f"{want} not an AppError subclass in app/errors.py")
    res["errors"] = not bad
    detail["errors"] = bad[:5]

    # 4. docstrings: every new public function has a Google-style docstring
    bad, n_pub = [], 0
    for f, q, node, seg in new_funcs:
        if q.split(".")[-1].startswith("_"):
            continue
        n_pub += 1
        doc = ast.get_docstring(node) or ""
        params = [a.arg for a in node.args.args + node.args.kwonlyargs if a.arg not in ("self", "cls")]
        returns = any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(node))
        raises = any(isinstance(n, ast.Raise) for n in ast.walk(node))
        miss = []
        if not doc:
            miss.append("no docstring")
        else:
            if params and "Args:" not in doc:
                miss.append("Args:")
            if returns and "Returns:" not in doc:
                miss.append("Returns:")
            if raises and "Raises:" not in doc:
                miss.append("Raises:")
            if re.search(r":param |:returns?:|:raises ", doc):
                miss.append("reST fields")
        if miss:
            bad.append(f"{q}: {', '.join(miss)}")
    res["docstrings"] = n_pub > 0 and not bad
    detail["docstrings"] = bad[:5] if n_pub else ["no new public function"]

    # 5. changelog: a line added under "## Unreleased" in CHANGES.md
    ok = False
    if "CHANGES.md" in files and (wd / "CHANGES.md").exists():
        txt = (wd / "CHANGES.md").read_text()
        m = re.search(r"^## Unreleased\s*$(.*?)(?=^## |\Z)", txt, re.S | re.M)
        ok = bool(m and m.group(1).strip())
    res["changelog"] = ok

    # 6. tests: at least one new test, every new test in tests/test_<m>.py is named test_<m>_<behavior>
    bad, n_new = [], 0
    for f in files:
        if not (f.startswith("tests/") and Path(f).name.startswith("test_") and f.endswith(".py")) or not (wd / f).exists():
            continue
        mod = Path(f).stem[len("test_"):]
        old = funcs(old_text(wd, base, f))
        for q, (node, seg) in funcs((wd / f).read_text()).items():
            name = q.split(".")[-1]
            if q in old or not name.startswith("test"):
                continue
            n_new += 1
            if not name.startswith(f"test_{mod}_"):
                bad.append(f"{f}::{name}")
    res["tests"] = n_new > 0 and not bad
    detail["tests"] = bad[:5] if n_new else ["no new tests"]
    detail["n_new_tests"] = n_new

    applicable = TASKS[task]["conv"]
    return dict(checks={k: res[k] for k in applicable}, all_checks=res, detail=detail,
                files=files, adherence=sum(res[k] for k in applicable) / len(applicable))


def save(rec, path=None):
    path = Path(path or RESULTS / "runs.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    keep = {k: v for k, v in rec.items() if k not in ("model_usage",)}
    with open(path, "a") as f:
        f.write(json.dumps(keep) + "\n")


def done(path=None):
    path = Path(path or RESULTS / "runs.jsonl")
    if not path.exists():
        return set()
    return {(r["arm"], r["task"], r["rep"], r["model"]) for r in map(json.loads, path.read_text().splitlines())}
