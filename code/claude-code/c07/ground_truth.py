"""Part 7 (c07): compute the ground-truth answers for the codebase Q&A set from the code itself.

Each answer is derived by a script (import + introspection, AST scan, or running the call the
question names) against the same task bases the runs copy, then written to questions.json.
Run with the hard set's venv:  /tmp/cc-lab-1000/venv-hard/bin/python ground_truth.py
Written for this article by the AI writing agent.
"""
import os
import ast
import json
import subprocess
import sys
from pathlib import Path

HARD = Path(os.path.expanduser("~/.cache/vidyalai-scratch/hard/tasks"))
BASES = {"sqlglot": HARD / "sqlglot-tsql-extract-dow-doy" / "base",
         "sympy": HARD / "sympy-cse-bound-scopes" / "base"}
OUT = Path(__file__).with_name("questions.json")
PY = sys.executable

FMT_LIST = "Give the names as a comma-separated list."
QUESTIONS = [
    # ---- sqlglot (93,000 lines of Python in the package) ----
    dict(id="S1-safe-division", repo="sqlglot", kind="set",
         q="Which sqlglot dialects have `SAFE_DIVISION` set to True, counting values inherited from a parent "
           "dialect class? Use the lowercase dialect names that `read=`/`write=` accept. " + FMT_LIST),
    dict(id="S2-hash-comments", repo="sqlglot", kind="set",
         q="Which sqlglot dialects' tokenizers treat `#` as the start of a single-line comment, counting "
           "tokenizer settings inherited from a parent dialect? Use the lowercase dialect names that "
           "`read=`/`write=` accept. " + FMT_LIST),
    dict(id="S3-can-quote", repo="sqlglot", kind="name+set",
         q="When sqlglot generates SQL with `identify=\"safe\"`, which `Dialect` method makes the decision whether "
           "an identifier gets quoted, and which dialects override that method? Answer as "
           "`method_name; dialect1, dialect2, ...` with lowercase dialect names."),
    dict(id="S4-case-sensitive", repo="sqlglot", kind="set",
         q="Which sqlglot dialects use `NormalizationStrategy.CASE_SENSITIVE` by default, counting settings "
           "inherited from a parent dialect? Use the lowercase dialect names that `read=`/`write=` accept. "
           + FMT_LIST),
    dict(id="S5-least-greatest", repo="sqlglot", kind="set",
         q="Which sqlglot dialects have `LEAST_GREATEST_IGNORES_NULLS` set to False, counting values inherited "
           "from a parent dialect class? Use the lowercase dialect names that `read=`/`write=` accept. " + FMT_LIST),
    dict(id="S6-transpile", repo="sqlglot", kind="exact",
         q="What exact string does `sqlglot.transpile(\"SELECT DATE_ADD(x, INTERVAL 1 DAY)\", read=\"mysql\", "
           "write=\"tsql\")[0]` return in this checkout? Give the string without surrounding quotes."),
    # ---- sympy (818,000 lines of Python in the checkout) ----
    dict(id="Y1-simplify-defaults", repo="sympy", kind="name+value",
         q="What are the default `measure` function and the default `ratio` of `sympy.simplify()`? Answer as "
           "`function_name; ratio`."),
    dict(id="Y2-isprime-bases", repo="sympy", kind="seq",
         q="When gmpy2 is not installed, which Miller-Rabin bases does `sympy.isprime` use for an odd n with "
           "585226005592931977 <= n < 2**64 (after the trial-division and sieve checks)? Give the bases as a "
           "comma-separated list in the order the code uses them."),
    dict(id="Y3-eval-is-integer", repo="sympy", kind="set",
         q="Which classes under `sympy/functions/` (excluding test files) define their own `_eval_is_integer` "
           "method in the class body? Give the class names. " + FMT_LIST),
    dict(id="Y4-classify-ode", repo="sympy", kind="count+name",
         q="With `x = Symbol('x')` and `f = Function('f')`, how many hints does "
           "`classify_ode(f(x).diff(x) - f(x), f(x))` return, and which hint is first? Answer as "
           "`count; first_hint`."),
    dict(id="Y5-inverse", repo="sympy", kind="set",
         q="Which classes under `sympy/functions/` (excluding test files) define their own `inverse` method in "
           "the class body? Give the class names. " + FMT_LIST),
    dict(id="Y6-allhints", repo="sympy", kind="count",
         q="How many hint names does the tuple `allhints` in `sympy.solvers.ode` contain? Give the number."),
    # ---- broad sweeps: many files, long answers ----
    dict(id="B1-normalization-map", repo="sqlglot", kind="pairs",
         q="For every dialect registered in sqlglot, which `NormalizationStrategy` member does it use by default, "
           "counting settings inherited from a parent dialect? Use the lowercase dialect names that "
           "`read=`/`write=` accept, and answer as comma-separated `name=STRATEGY` pairs, e.g. `postgres=LOWERCASE`."),
    dict(id="B2-eval-conjugate", repo="sympy", kind="set",
         q="Which classes under `sympy/functions/` (excluding test files) define their own `_eval_conjugate` "
           "method in the class body? Give the class names. " + FMT_LIST),
    dict(id="B3-dialect-parents", repo="sqlglot", kind="pairs",
         q="For every dialect registered in sqlglot, which dialect does its class directly inherit from? Use the "
           "lowercase dialect names that `read=`/`write=` accept, write `dialect` for classes that subclass the "
           "base `Dialect` class directly, and answer as comma-separated `name=parent` pairs, e.g. `trino=presto`."),
    dict(id="B4-eval-is-extended-real", repo="sympy", kind="set",
         q="Which classes under `sympy/functions/` (excluding test files) define their own "
           "`_eval_is_extended_real` method in the class body? Give the class names. " + FMT_LIST),
    # ---- read-heavy: the prompt asks for an explanation that needs whole files read ----
    dict(id="R1-optimizer-rules-read", repo="sqlglot", kind="seq",
         q="Read the implementation of each rule that `sqlglot.optimizer.optimize()` applies by default (the code "
           "of each rule's module, not only its docstring) and explain in one or two sentences what each rule "
           "does to a query. Then give the rule function names, in the order optimize() applies them, as the "
           "answer, comma-separated."),
    dict(id="R2-primetest-read", repo="sympy", kind="set",
         q="Read `sympy/ntheory/primetest.py` in full and describe each primality or pseudoprime test it "
           "implements, with the condition under which `isprime` uses it. Then give the names of the public "
           "top-level functions defined in that file (names not starting with an underscore) as the answer, "
           "comma-separated."),
    dict(id="R3-solveset-read", repo="sympy", kind="count",
         q="Read `sympy/solvers/solveset.py` in full and summarize, one line each, what its public top-level "
           "functions do. Then give, as the answer, the number of top-level functions defined in the file "
           "(every module-level `def`, public or private)."),
]


def run_py(repo, code):
    out = subprocess.run([PY, "-c", code], cwd="/tmp", capture_output=True, text=True,
                         env={"PYTHONPATH": str(BASES[repo]), "PATH": "/usr/bin:/bin"})
    if out.returncode:
        raise RuntimeError(out.stderr[-2000:])
    return json.loads(out.stdout.strip().splitlines()[-1])


SQLGLOT = """
import json, sqlglot
from sqlglot.dialects.dialect import Dialect, NormalizationStrategy
from sqlglot.optimizer.optimizer import RULES
ds = {n: c for n, c in Dialect.classes.items() if n}
inv = {c: n for n, c in ds.items()}
can_quote_overrides = sorted(n for n, c in ds.items() if 'can_quote' in c.__dict__)
print(json.dumps({
  "n_dialects": len(ds),
  "S1": sorted(n for n, c in ds.items() if c.SAFE_DIVISION),
  "S2": sorted(n for n, c in ds.items() if '#' in c.tokenizer_class.COMMENTS),
  "S3": ["can_quote", can_quote_overrides],
  "S4": sorted(n for n, c in ds.items() if c().normalization_strategy is NormalizationStrategy.CASE_SENSITIVE),
  "S5": sorted(n for n, c in ds.items() if not c.LEAST_GREATEST_IGNORES_NULLS),
  "R1": [r.__name__ for r in RULES],
  "S6": sqlglot.transpile("SELECT DATE_ADD(x, INTERVAL 1 DAY)", read="mysql", write="tsql")[0],
  "B1": {n: c().normalization_strategy.name for n, c in sorted(ds.items())},
  "B3": {n: inv.get(c.__bases__[0], "dialect" if c.__bases__[0] is Dialect else "?") for n, c in sorted(ds.items())},
}))
"""

SYMPY = """
import json, inspect
from sympy import Symbol, Function, simplify
from sympy.solvers.ode import classify_ode, allhints
x = Symbol('x'); f = Function('f')
sig = inspect.signature(simplify)
hints = classify_ode(f(x).diff(x) - f(x), f(x))
print(json.dumps({
  "Y1": [sig.parameters['measure'].default.__name__, sig.parameters['ratio'].default],
  "Y4": [len(hints), hints[0]],
  "Y6": len(allhints),
}))
"""


def isprime_bases():
    """The base list of the `if n < 18446744073709551616:` branch of isprime (AST)."""
    src = (BASES["sympy"] / "sympy/ntheory/primetest.py").read_text()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare) \
                and isinstance(node.test.comparators[0], ast.Constant) \
                and node.test.comparators[0].value == 2 ** 64:
            call = node.body[0].value
            assert call.func.id == "mr"
            return [e.value for e in call.args[1].elts]
    raise RuntimeError("branch not found")


def classes_defining(meth, assigned=False):
    """Classes whose body has `def meth(...)`; with assigned=True, also `meth = <lambda or name>`."""
    root = BASES["sympy"] / "sympy/functions"
    out = []
    for f in sorted(root.rglob("*.py")):
        if "tests" in f.parts:
            continue
        for n in ast.walk(ast.parse(f.read_text())):
            if not isinstance(n, ast.ClassDef):
                continue
            hit = any(isinstance(b, ast.FunctionDef) and b.name == meth for b in n.body)
            if assigned:
                hit = hit or any(isinstance(b, ast.Assign) and any(isinstance(t, ast.Name) and t.id == meth
                                                                  for t in b.targets) for b in n.body)
            if hit:
                out.append(n.name)
    return sorted(out)


def toplevel_defs(rel, public=False):
    tree = ast.parse((BASES["sympy"] / rel).read_text())
    names = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return sorted(n for n in names if not (public and n.startswith("_"))) if public else names


def main():
    s = run_py("sqlglot", SQLGLOT)
    y = run_py("sympy", SYMPY)
    truth = {"S1": s["S1"], "S2": s["S2"], "S3": s["S3"], "S4": s["S4"], "S5": s["S5"], "S6": s["S6"],
             "Y1": y["Y1"], "Y2": isprime_bases(), "Y3": classes_defining("_eval_is_integer"), "Y4": y["Y4"],
             "Y5": classes_defining("inverse"), "Y6": y["Y6"],
             "B1": s["B1"], "B2": classes_defining("_eval_conjugate"), "B3": s["B3"],
             "B4": classes_defining("_eval_is_extended_real"),
             "R1": s["R1"], "R2": toplevel_defs("sympy/ntheory/primetest.py", public=True),
             "R3": len(toplevel_defs("sympy/solvers/solveset.py"))}
    # A class can also define a method by assigning a lambda in its body (Piecewise, MinMaxBase); the
    # questions say "define their own ... method", so both readings are accepted.
    alt = {"Y3": classes_defining("_eval_is_integer", True), "Y5": classes_defining("inverse", True),
           "B2": classes_defining("_eval_conjugate", True), "B4": classes_defining("_eval_is_extended_real", True)}
    qs = []
    for q in QUESTIONS:
        k = q["id"].split("-")[0]
        q = dict(q, base=str(BASES[q["repo"]]), answer=truth[k])
        if k in alt and alt[k] != truth[k]:
            q["answer_alt"] = alt[k]
            print(q["id"], "also accepted, with assigned methods:", sorted(set(alt[k]) - set(truth[k])))
        qs.append(q)
        print(q["id"], json.dumps(q["answer"])[:300])
    print("sqlglot dialects registered:", s["n_dialects"])
    OUT.write_text(json.dumps(qs, indent=1))


if __name__ == "__main__":
    main()
