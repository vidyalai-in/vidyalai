"""Gate for agent setup changes: python evals/run.py [case ...]
Exit code 1: a case failed twice in three tries. 2: a run ended in an error, so there is no verdict.
Needs PyYAML. Run it from the repository root, with Claude Code signed in or ANTHROPIC_API_KEY set."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import yaml

MODEL = "claude-haiku-5-5"                  # a full model ID, so a new release can't change the result
SETUP = ["CLAUDE.md", ".claude"]            # what is being tested, always taken from this checkout
EVALS, LOGS = Path("evals").resolve(), Path("eval-logs").resolve()


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)


def attempt(case, n):
    """Run number n, in a fresh copy of the repository. Returns (names of failed checks, cost)."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(f"git archive {case.get('from', 'HEAD')} | tar -x -C {d}", shell=True, check=True)
        shutil.rmtree(Path(d, "evals"), ignore_errors=True)         # the agent must not see the checks
        for name in SETUP:
            sh(f"rm -rf {d}/{name} && cp -r {name} {d}/", ".")
        sh("git init -q && git add -A && git -c user.name=evals -c user.email=evals@localhost commit -qm base", d)
        run = subprocess.run([os.environ.get("CLAUDE_BIN", "claude"), "-p", case["prompt"], "--model", MODEL,
                              "--permission-mode", "acceptEdits", "--allowedTools", "Bash(python -m pytest *)",
                              "--setting-sources", "project", "--max-turns", "60",
                              "--output-format", "stream-json", "--verbose"],
                             cwd=d, capture_output=True, text=True)
        LOGS.mkdir(exist_ok=True)
        log = LOGS / f"{case['name']}-{n}.jsonl"
        log.write_text(run.stdout)
        out = json.loads((run.stdout.splitlines() or ["{}"])[-1])
        if out.get("is_error", True):
            print(f"{case['name']}: no verdict, the run itself failed: {run.stdout[-300:]}{run.stderr[-300:]}")
            sys.exit(2)
        failed = [c["name"] for c in case["checks"]
                  if sh(c["run"].replace("{evals}", str(EVALS)).replace("{log}", str(log)), d).returncode]
        return failed, out.get("total_cost_usd", 0)


blocked, total = [], 0
for path in sorted(EVALS.glob("cases/*.yaml")):
    case = yaml.safe_load(path.read_text())
    if sys.argv[1:] and case["name"] not in sys.argv[1:]:
        continue
    tries = [attempt(case, 1)]
    while tries[0][0] and len(tries) < 3 and sum(not f for f, _ in tries) < 2 and sum(bool(f) for f, _ in tries) < 2:
        tries.append(attempt(case, len(tries) + 1))                            # only a failure is run again
    total += sum(cost for _, cost in tries)
    bad = sum(bool(f) for f, _ in tries) >= 2
    blocked += [case["name"]] if bad else []
    print("BLOCK" if bad else "ok   ", case["name"], [f or "pass" for f, _ in tries], flush=True)
print(f"{len(blocked)} case(s) block this change. List-price estimate ${total:.2f}")
sys.exit(bool(blocked))
