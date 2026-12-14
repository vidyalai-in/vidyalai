#!/usr/bin/env python3
"""repo-hygiene Stop hook (Part 10, from Part 8's): before Claude finishes, check that changed Python
files are formatted (if ruff is on PATH) and that the configured test paths pass. On failure, exit 2
with the problems on stderr, which sends Claude back to work; give up after 3 send-backs per session.

Hooks run outside Claude Code's sandbox with your permissions, and the tests run code Claude just
wrote, so on Linux the tests run under bubblewrap (no network, /home hidden) when bwrap is installed.
Test paths come from the plugin's userConfig option test_paths (CLAUDE_PLUGIN_OPTION_TEST_PATHS).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

event = json.load(sys.stdin)
proj = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
tests = (os.environ.get("CLAUDE_PLUGIN_OPTION_TEST_PATHS") or "tests").split()
state = os.path.join(tempfile.gettempdir(), f"hygiene-stop-{event.get('session_id', 'x')}")
blocks = int(open(state).read()) if os.path.exists(state) else 0


def git(*a):
    return subprocess.run(["git", "-C", proj, *a], capture_output=True, text=True).stdout.split()


changed = sorted({f for f in git("diff", "--name-only", "HEAD") + git("ls-files", "--others", "--exclude-standard")
                  if f.endswith(".py") and os.path.exists(os.path.join(proj, f))})
problems = []
if changed and shutil.which("ruff"):
    p = subprocess.run(["ruff", "format", "--check", *changed], cwd=proj, capture_output=True, text=True)
    bad = re.findall(r"^Would reformat: (\S+)", p.stdout + p.stderr, re.M)
    if bad:
        problems.append("Not formatted, run `ruff format` on: " + " ".join(bad))
jail = []
if shutil.which("bwrap"):
    jail = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home",
            "--bind", proj, proj, "--unshare-net", "--die-with-parent", "--chdir", proj]
p = subprocess.run(jail + [sys.executable, "-m", "pytest", "-q",
                           "-p", "no:cacheprovider", *tests], cwd=proj, capture_output=True, text=True)
if p.returncode != 0:
    failed = re.findall(r"^(?:FAILED|ERROR) .*", p.stdout, re.M)[:20]
    problems.append("Tests failed: " + (p.stdout.strip().splitlines() or ["?"])[-1] + "\n" + "\n".join(failed))
decision = "pass" if not problems else ("give_up" if blocks >= 3 else "block")
log = os.environ.get("HYGIENE_HOOK_LOG")
if log:
    with open(log, "a") as f:
        f.write(json.dumps(dict(hook="stop", t=time.strftime("%H:%M:%S"), changed=changed, tests=tests,
                                decision=decision, blocks_before=blocks, problems=problems)) + "\n")
if decision != "block":
    sys.exit(0)
open(state, "w").write(str(blocks + 1))
print("repo-hygiene checks failed. Fix these before you finish:\n" + "\n".join(problems), file=sys.stderr)
sys.exit(2)
