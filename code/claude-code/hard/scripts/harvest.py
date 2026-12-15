"""(hard set) Harvest candidate tasks by "PR mirroring": undo a past bug-fix commit's source change on the
current HEAD and keep the tests that then fail (fail-to-pass) as the hidden tests.

For each repo, walk recent first-parent commits whose message looks like a fix and that touch both
source and test files. Reverse-apply only the source part of the diff to a clean copy of HEAD, run
the test files the commit touched, and record tests that pass at HEAD but fail after the revert.
Output: candidates/<repo>.jsonl
"""

import os
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HARD = Path(os.path.expanduser("~/.cache/vidyalai-scratch/hard"))
A08 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/a08"))
REPOS = HARD / "repos"
PY = str(HARD / "venv/bin/python")            # the a08 venv (symlink), for the 9 a08 repos
PY_EXTRA = str(HARD / "venv-extra/bin/python")  # + hypothesis, six, markdown-it-py for the added repos
A08_REPOS = {"cachetools", "humanize", "marshmallow", "mistune", "parse", "python-semver", "sqlparse", "tomlkit", "toolz"}


def py_for(name):
    return PY if name in A08_REPOS else PY_EXTRA
OUT = HARD / "candidates"
A08_COMMITS = {s["commit"] for s in json.loads((A08 / "tasks_spec.json").read_text())}
SKIP = re.compile(r"\b(refactor\w*|docs?|documentation|readme|changelog|typing|type hints?|annotations?|mypy|pyright|lint\w*|ruff|flake8|pre-commit|packag\w*|setup\.py|pyproject|bump|release|python ?[23]\.\d+|py3\d+|drop support|compat\w*|typos?|cleanup|clean up|coverage)\b", re.I)
FIX = re.compile(r"\b(fix|fixes|fixed|bug|issue|incorrect|wrong|handle|crash|regression)\b", re.I)

CFG = {  # repo -> (source prefix, tests prefix)
    "sqlparse": ("sqlparse/", "tests/"), "mistune": ("src/mistune/", "tests/"),
    "marshmallow": ("src/marshmallow/", "tests/"), "jmespath.py": ("jmespath/", "tests/"),
    "cachetools": ("src/cachetools/", "tests/"), "python-slugify": ("slugify/", "tests/"),
    "parse": ("parse/", "tests/"), "python-semver": ("src/semver/", "tests/"),
    "toolz": ("toolz/", "toolz/tests/"), "tomlkit": ("tomlkit/", "tests/"),
    "humanize": ("src/humanize/", "tests/"),
    # added for the hard set (cloned into hard/repos-extra; the a08 repos are symlinked unchanged)
    "more-itertools": ("more_itertools/", "tests/"), "markdown": ("markdown/", "tests/"),
    "boltons": ("boltons/", "tests/"), "python-tabulate": ("tabulate/", "test/"),
    "click": ("src/click/", "tests/"), "pyparsing": ("pyparsing/", "tests/"), "sqlglot": ("sqlglot/", "tests/"),
    "dateutil": ("src/dateutil/", "tests/"), "attrs": ("src/", "tests/"), "rich": ("rich/", "tests/"),
    "astroid": ("astroid/", "tests/"), "sympy": ("sympy/", "sympy/*/tests/"),
    # added for the v2 extension (cal2)
    "parso": ("parso/", "test/"), "lark": ("lark/", "tests/"), "packaging": ("src/packaging/", "tests/"),
    "jinja": ("src/jinja2/", "tests/"),
    "icalendar": ("src/icalendar/", "src/icalendar/tests/"), "mpmath": ("mpmath/", "mpmath/tests/"),
    "networkx": ("networkx/", "networkx/*/tests/"), "arrow": ("arrow/", "tests/"), "pyflakes": ("pyflakes/", "pyflakes/test/"),
}


def git(repo, *args, inp=None):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, input=inp).stdout


def fresh_copy(repo, dest):
    """A clean copy of HEAD (tracked files only)."""
    a = subprocess.run(["git", "-C", str(repo), "archive", "HEAD"], capture_output=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=a.stdout, check=True)
    if repo.name == "humanize":
        (dest / "src/humanize/_version.py").write_text('__version__ = version = "4.99.0"\n')
    if repo.name == "sympy":  # a git archive has no version metadata (sympy/release.py needs one)
        (dest / "sympy/_version.py").write_text('__version__ = "1.15.0.dev0"\n__commit_id__ = None\n')


def pythonpath(name, d):
    return str(d / "src") if (d / "src").is_dir() else str(d)


def run_tests(name, d, files, timeout=120):
    """Return {test_id: 'PASSED'|'FAILED'|'ERROR'} for the given test files."""
    cmd = ["unshare", "-rn", py_for(name), "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "--timeout=20",
           "-o", "addopts=", "-W", "ignore", *files]
    try:
        p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=timeout,
                           env={"PATH": "/usr/bin:/bin", "PYTHONPATH": pythonpath(name, d), "HOME": str(d)})
    except subprocess.TimeoutExpired:
        return None
    res = {}
    for line in p.stdout.splitlines():
        m = re.match(r"^(PASSED|FAILED|ERROR) (\S+)", line)
        if m:
            res[m.group(2)] = m.group(1)
    return res


def show(repo, rev, path):
    p = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{path}"], capture_output=True)
    return p.stdout if p.returncode == 0 else None


def revert_files(repo, h, sfiles, d):
    """Write HEAD + (h^ - h) for each source file into d. False on conflict or rename."""
    for path in sfiles:
        old, new, cur = show(repo, f"{h}^", path), show(repo, h, path), None
        f = d / path
        cur = f.read_bytes() if f.exists() else None
        if new is None:          # the commit deleted it: restore only if HEAD still lacks it
            if cur is not None or old is None:
                return False
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(old)
            continue
        if cur is None:          # file gone or moved since
            return False
        if old is None:          # the commit added the module: skip (removing it breaks later imports)
            return False
        with tempfile.TemporaryDirectory() as t:
            a, b, c = Path(t, "cur"), Path(t, "new"), Path(t, "old")
            a.write_bytes(cur); b.write_bytes(new); c.write_bytes(old)
            r = subprocess.run(["git", "merge-file", "-p", str(a), str(b), str(c)], capture_output=True)
            if r.returncode != 0:
                return False
            f.write_bytes(r.stdout)
    return True


def harvest(name, max_commits=3000):
    repo = REPOS / name
    src, tst = CFG[name]
    log = git(repo, "log", "--first-parent", f"-{max_commits}", "--format=%H%x09%cs%x09%s%x09%P%x09%b%x1e")
    entries = []
    for rec in log.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        h, date, subj, parents, body = (rec.split("\t", 4) + [""] * 5)[:5]
        if len(parents.split()) > 1:  # merge commit: use the PR title from the body
            first = next((l.strip() for l in body.splitlines() if l.strip()), "")
            subj = f"{subj} | {first}"
        entries.append((h, date, subj))
    out = []
    baseline = {}
    tmp_root = HARD / "tmp"
    tmp_root.mkdir(exist_ok=True)
    for h, date, subj in entries:
        if any(h.startswith(c) for c in A08_COMMITS):
            continue
        if SKIP.search(subj.split(" | ")[-1]):
            continue
        files = git(repo, "diff", "--numstat", f"{h}^", h).splitlines()
        sfiles, tfiles, nlines = [], [], 0
        for f in files:
            parts = f.split("\t")
            if len(parts) != 3 or parts[0] == "-":
                continue
            a, r, path = parts
            is_test = ("/tests/" in path and path.rsplit("/", 1)[-1].startswith("test_")) if tst.startswith(("sympy/*", "networkx/*")) \
                else path.startswith(tst)
            if is_test and path.endswith(".py"):
                tfiles.append(path)
            elif path.startswith(src) and path.endswith(".py"):
                sfiles.append(path)
                nlines += int(a) + int(r)
        if not sfiles or not tfiles or len(sfiles) > 4 or nlines > 200:
            continue
        if not (nlines >= 30 or (len(sfiles) >= 2 and nlines >= 15)):
            continue
        if FIX.search(subj) and len(sfiles) <= 2 and nlines <= 40:  # Part 8's criteria took these
            continue
        d = Path(tempfile.mkdtemp(dir=tmp_root))
        try:
            fresh_copy(repo, d)
            tfiles_now = [t for t in tfiles if (d / t).exists()]
            if not tfiles_now:
                continue
            # Undo the commit's source change on HEAD with a 3-way merge per file (like `git revert`
            # restricted to source files); skip on any conflict. The recorded diff is base -> HEAD.
            g = ["git", "-C", str(d), "-c", "user.name=h", "-c", "user.email=h@example.invalid"]
            subprocess.run(g[:3] + ["init", "-q"], check=True)
            subprocess.run(g + ["add", "-A"], check=True)
            subprocess.run(g + ["commit", "-qm", "head"], check=True)
            key = tuple(sorted(tfiles_now))
            if key not in baseline:
                baseline[key] = run_tests(name, d, list(key))
            base = baseline[key]
            if not base:
                continue
            ok = revert_files(repo, h, sfiles, d)
            if not ok:  # fall back to a reduced-context, whitespace-tolerant reverse apply
                subprocess.run(g[:3] + ["checkout", "-q", "--", "."], check=True)
                subprocess.run(g[:3] + ["clean", "-fdq"], check=True)
                odiff = git(repo, "diff", f"{h}^", h, "--", *sfiles)
                ap = subprocess.run(["git", "apply", "-R", "--ignore-whitespace", "-C1", "-"], cwd=d, input=odiff,
                                    capture_output=True, text=True)
                if ap.returncode != 0:
                    continue
            subprocess.run(g[:3] + ["add", "-A"], check=True)
            diff = subprocess.run(g[:3] + ["diff", "--cached", "-R"], capture_output=True, text=True).stdout
            if not diff.strip():
                continue
            eff = sum(1 for l in diff.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---")))
            if eff > 220 or eff < 12:
                continue
            after = run_tests(name, d, list(key))
            if after is None:
                continue
            f2p = sorted(t for t, s in base.items() if s == "PASSED" and after.get(t) != "PASSED")
            p2p = sorted(t for t, s in base.items() if s == "PASSED" and after.get(t) == "PASSED")
            if f2p:
                out.append(dict(repo=name, commit=h, date=date, subject=subj, src_files=sfiles,
                                test_files=list(key), diff_lines=eff, orig_diff_lines=nlines, f2p=f2p,
                                n_p2p=len(p2p), diff=diff))
                OUT.mkdir(exist_ok=True)
                with open(OUT / f"{name}.partial.jsonl", "a") as pf:
                    pf.write(json.dumps(out[-1]) + "\n")
                print(f"{name} {h[:8]} {date} f2p={len(f2p)} p2p={len(p2p)} {subj[:70]}", flush=True)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    OUT.mkdir(exist_ok=True)
    with open(OUT / f"{name}.jsonl", "w") as f:
        for c in out:
            f.write(json.dumps(c) + "\n")
    return name, len(out)


if __name__ == "__main__":
    names = sys.argv[1:] or [n for n in CFG if (REPOS / n).exists()]
    with ProcessPoolExecutor(5) as ex:
        for name, n in ex.map(harvest, names):
            print("DONE", name, n, flush=True)
