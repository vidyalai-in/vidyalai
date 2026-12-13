"""Build multi-bug "chain" repos for Part 4 from the Agentic AI Part 8 tasks that share a repo.

For each repo: a clean copy of HEAD, every chain task's fix reverse-applied (git apply -R), and every
chain task's fail-to-pass tests deleted from the visible test files. Then validate isolation:
  * the combined base fails every task's F2P tests;
  * the combined base + one task's gold fix passes that task's F2P tests; that task's P2P list for the
    chain is its original P2P list minus tests that fail in this state (other bugs' tests);
  * the combined base + all gold fixes passes every F2P and original P2P test.
Writes c04/chains/<repo>/base and c04/chains/<repo>/chain.json. Hidden tests stay in a08/tasks/*/hidden.
"""

import os
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

A08 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/a08"))
sys.path.insert(0, str(A08 / "scripts"))
from tasklib import TASKS, run_pytest  # noqa: E402
from harvest import fresh_copy  # noqa: E402
from build_tasks import remove_tests  # noqa: E402

OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c04/chains"))
TMP = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c04/tmp"))
CHAINS = {
    "sqlparse": ["sqlparse-ctas-as", "sqlparse-deepcopy", "sqlparse-real-name", "sqlparse-strip-ws",
                 "sqlparse-typed-literal"],
    "parse": ["parse-meridiem", "parse-month-case", "parse-time-tz", "parse-tz-minutes"],
    "marshmallow": ["marshmallow-enum-name", "marshmallow-partial-datakey", "marshmallow-pluck",
                    "marshmallow-url-fragment"],
    "tomlkit": ["tomlkit-comma-first", "tomlkit-esc", "tomlkit-slice-del"],
    "humanize": ["humanize-fractional", "humanize-intcomma", "humanize-years"],
    "mistune": ["mistune-deflist-indent", "mistune-empty-ref", "mistune-quote-gt"],
}


def task(tid):
    return json.loads((TASKS / tid / "task.json").read_text())


def gold_diff(t):
    for line in (A08 / "candidates" / f"{t['repo']}.jsonl").read_text().splitlines():
        c = json.loads(line)
        if c["commit"] == t["commit_fix"]:
            return c["diff"]
    raise KeyError(t["id"])


def apply(d, diff, reverse):
    p = subprocess.run(["git", "apply"] + (["-R"] if reverse else []) + ["-"], cwd=d, input=diff,
                       text=True, capture_output=True)
    return p.returncode == 0, p.stderr


def with_hidden(base, tids):
    d = Path(tempfile.mkdtemp(dir=TMP))
    shutil.copytree(base, d, dirs_exist_ok=True)
    for tid in tids:
        for f in (TASKS / tid / "hidden").rglob("*"):
            if f.is_file():
                shutil.copy2(f, d / f.relative_to(TASKS / tid / "hidden"))
    return d


def build(repo, tids):
    TMP.mkdir(parents=True, exist_ok=True)
    ts = [task(t) for t in tids]
    out = OUT / repo
    shutil.rmtree(out, ignore_errors=True)
    base = out / "base"
    base.mkdir(parents=True)
    fresh_copy(A08 / "repos" / ts[0]["repo"], base)
    for f in ("AGENTS.md", "CLAUDE.md"):
        (base / f).unlink(missing_ok=True)
    kept, dropped = [], []
    for t in ts:
        ok, err = apply(base, gold_diff(t), reverse=True)
        (kept if ok else dropped).append(t["id"] if ok else (t["id"], err.strip()[:300]))
    ts = [t for t in ts if t["id"] in kept]
    names = {}
    for t in ts:
        for x in t["f2p"]:
            path, *parts = x.split("[")[0].split("::")
            names.setdefault(path, set()).add(tuple(parts))
    for p, ns in names.items():
        remove_tests(base / p, ns)
    info = dict(repo=repo, tasks=[], dropped=dropped)
    all_ids = [t["id"] for t in ts]
    # combined base: every F2P fails
    chk = with_hidden(base, all_ids)
    files = sorted({f for t in ts for f in t["test_files"]})
    r0 = run_pytest(ts[0], chk, files)
    shutil.rmtree(chk)
    # all gold fixes: everything passes
    chk = with_hidden(base, all_ids)
    for t in ts:
        assert apply(chk, gold_diff(t), reverse=False)[0]
    rall = run_pytest(ts[0], chk, files)
    shutil.rmtree(chk)
    for t in ts:
        chk = with_hidden(base, [t["id"]])
        ok = apply(chk, gold_diff(t), reverse=False)[0]
        r1 = run_pytest(t, chk, t["test_files"])
        shutil.rmtree(chk)
        p2p = [x for x in t["p2p"] if r1.get(x) == "PASSED"]
        info["tasks"].append(dict(
            id=t["id"], issue=t["issue"], test_files=t["test_files"], src_files=t["src_files"],
            src_prefix=t["src_prefix"], f2p=t["f2p"], p2p=p2p, p2p_dropped=len(t["p2p"]) - len(p2p),
            base_f2p_fail=all(r0.get(x) != "PASSED" for x in t["f2p"]),
            gold_alone_ok=ok and all(r1.get(x) == "PASSED" for x in t["f2p"]),
            all_gold_ok=all(rall.get(x) == "PASSED" for x in t["f2p"] + t["p2p"])))
    (out / "chain.json").write_text(json.dumps(info, indent=1))
    return info


if __name__ == "__main__":
    for repo in (sys.argv[1:] or CHAINS):
        info = build(repo, CHAINS[repo])
        print(repo, "dropped:", info["dropped"])
        for t in info["tasks"]:
            print("  ", t["id"], "base_fail", t["base_f2p_fail"], "gold_alone", t["gold_alone_ok"],
                  "all_gold", t["all_gold_ok"], "p2p", len(t["p2p"]), "dropped_p2p", t["p2p_dropped"])
