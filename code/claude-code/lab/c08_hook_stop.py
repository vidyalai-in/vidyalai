#!/usr/bin/env python3
"""Part 8 lab Stop hook: format check + the named test files; exit 2 with the failures to keep Claude working.

Claude Code runs command hooks outside its sandbox, with the user's own permissions (sandboxing.md), and
this hook runs code Claude just wrote, so the tests run in a bubblewrap jail: no network, /home hidden,
only the project folder writable.

Args: --log FILE --ruff PATH --python PATH --pythonpath REL --max-blocks N -- TEST_FILE...
Reads the Stop event JSON on stdin; appends one JSON line per call to --log.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument("--log")
ap.add_argument("--ruff")
ap.add_argument("--python")
ap.add_argument("--pythonpath", default=".")
ap.add_argument("--max-blocks", type=int, default=3)
ap.add_argument("tests", nargs="*")
a = ap.parse_args()

t_start = time.time()
event = json.load(sys.stdin)
proj = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
state = a.log + ".blocks"
blocks = int(open(state).read()) if os.path.exists(state) else 0


def git(*args):
    return subprocess.run(["git", "-C", proj, *args], capture_output=True, text=True).stdout.split()


changed = sorted({f for f in git("diff", "--name-only", "HEAD") + git("ls-files", "--others", "--exclude-standard")
                  if f.endswith(".py") and os.path.exists(os.path.join(proj, f))})
t0 = time.time()
unformatted = []
if changed:
    p = subprocess.run([a.ruff, "format", "--check", "--output-format", "concise", *changed], cwd=proj,
                       capture_output=True, text=True)
    unformatted = sorted(set(re.findall(r"^(\S+?):\d+:\d+: unformatted", p.stdout + p.stderr, re.M)))
    if p.returncode != 0 and not unformatted:
        unformatted = ["(ruff format --check failed: " + (p.stdout + p.stderr).strip()[-200:] + ")"]
t_fmt = time.time() - t0

t0 = time.time()
jail = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home",
        "--bind", proj, proj, "--unshare-net", "--die-with-parent", "--chdir", proj, "--setenv", "HOME", proj,
        "--setenv", "PYTHONPATH", os.path.join(proj, a.pythonpath)]
try:
    p = subprocess.run(jail + [a.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
                               "--timeout=60", "-W", "ignore", *a.tests],
                       cwd=proj, capture_output=True, text=True, timeout=300)
    out, rc = p.stdout, p.returncode
except subprocess.TimeoutExpired:
    out, rc = "pytest did not finish within 300 s", 124
t_tests = time.time() - t0
failed = re.findall(r"^(?:FAILED|ERROR) (\S+)", out, re.M)
summary = (out.strip().splitlines() or [""])[-1]
ok = not unformatted and rc == 0

decision = "pass" if ok else ("give_up" if blocks >= a.max_blocks else "block")
rec = dict(t=time.strftime("%H:%M:%S"), stop_hook_active=event.get("stop_hook_active"), blocks_before=blocks,
           changed=changed, unformatted=unformatted, tests_rc=rc, tests_summary=summary, n_failed=len(failed),
           secs_fmt=round(t_fmt, 2), secs_tests=round(t_tests, 2), secs_total=round(time.time() - t_start, 2),
           decision=decision, ns_net=os.readlink("/proc/self/ns/net"),
           home_readable=os.access(os.path.expanduser("~"), os.R_OK))
with open(a.log, "a") as f:
    f.write(json.dumps(rec) + "\n")

if decision != "block":
    sys.exit(0)

with open(state, "w") as f:
    f.write(str(blocks + 1))
msg = ["Checks failed. Fix these before you finish:"]
if unformatted:
    msg.append(f"- Not formatted with ruff: {' '.join(unformatted)}. Run: ruff format {' '.join(unformatted)}")
if rc != 0:
    msg.append(f"- python -m pytest -q {' '.join(a.tests)}: {summary}")
    tail = [l for l in out.splitlines() if l.startswith(("FAILED", "ERROR", "E   "))][:30]
    msg.extend("  " + l[:300] for l in tail)
print("\n".join(msg)[:4000], file=sys.stderr)
sys.exit(2)
