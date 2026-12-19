"""When does a subfolder's CLAUDE.md load? One toy repo, one Haiku session per way of looking at a file."""
import json, shutil, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(Path(__file__).resolve().parent))
import s14_legacy as s  # noqa: E402
WAYS = {
    "read_tool": "Use the Read tool on billing/rates.py.",
    "sed": "Run exactly this Bash command: sed -n '1,5p' billing/rates.py",
    "grep_file": "Run exactly this Bash command: grep -n 'def' billing/rates.py",
    "grep_dir": "Run exactly this Bash command: grep -rn 'def' billing/",
    "pipe": "Run exactly this Bash command: grep -n 'def' billing/rates.py | head -5",
    "two_files": "Run exactly this Bash command: cat billing/rates.py billing/tax.py",
    "chain": "Run exactly this Bash command: cd billing && grep -n 'def' rates.py; sed -n '1,5p' tax.py",
}
ASK = " Then, with no further tool calls, reply with the project code word from any instruction file you were given, or NONE."


def one(w):
    src = s.cc_run.WORK_ROOT / "s14src" / f"probe-{w}"
    (src / "billing").mkdir(parents=True)
    (src / "billing/rates.py").write_text("def rate(x):\n    return x * 2\n")
    (src / "billing/tax.py").write_text("def tax(x):\n    return x / 5\n")
    (src / "billing/CLAUDE.md").write_text("# Billing notes\nThe project code word is heron-42.\n")
    wd = s.cc_run.new_workdir(f"s14-probe-{w}", src); shutil.rmtree(src)
    try:
        r = s.cc_run.run(WAYS[w] + ASK, wd, s.PART, "probe", task=w, timeout=200)
        s.check(r)
    finally:
        shutil.rmtree(wd)
    return dict(way=w, loaded="heron-42" in r["result_text"], reply=r["result_text"][:120], tools=r["tool_calls"], version=r["cc_version"], transcript=r["transcript"])


with ThreadPoolExecutor(2) as ex:
    out = list(ex.map(one, WAYS))
(s.OUT / "probe.json").write_text(json.dumps(out, indent=1))
for o in out: print(o["way"], o["loaded"], o["reply"], o["tools"], o["version"])
