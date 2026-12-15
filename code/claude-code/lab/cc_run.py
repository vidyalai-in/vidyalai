"""Run Claude Code headless (`claude -p`) for the "Coding Agents in Practice" series, isolated and logged.

Every demo run in this series goes through `run()`. It:
  * runs the installed, unmodified `claude` binary on the machine owner's own subscription login
    (ANTHROPIC_API_KEY is removed from the child environment, so `-p` cannot fall back to a key);
  * isolates the run from the owner's personal setup: a clean CLAUDE_CONFIG_DIR (no user CLAUDE.md,
    settings, hooks, plugins, skills or MCP), auto memory off, `--setting-sources project`,
    `--strict-mcp-config`, `--no-session-persistence`, and a work directory OUTSIDE /home (Claude Code
    reads `.claude/CLAUDE.md` from every ancestor directory, so a work dir under /home/<user> would pick
    up ~/.claude/CLAUDE.md as an ancestor project file);
  * strips the parent session's CLAUDE*/CLAUDECODE variables (these scripts may be launched from inside
    another Claude Code session);
  * saves the stream-json transcript (emails redacted) and appends one usage record per run to
    cc_usage.jsonl, with the CLI's own `total_cost_usd` (a client-side list-price estimate, not a charge);
  * enforces per-part run caps so demo volume stays "ordinary, individual usage".

Readers reproducing this: sign in with your own `claude /login` (or set your own API key, which is then
billed). Never route anyone else's use through your subscription.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(os.environ.get("CC_LAB_ROOT", Path.home() / ".cache" / "vidyalai-scratch"))
SCRATCH = ROOT / "cc"
LAB = SCRATCH / "lab"
RUNS = SCRATCH / "runs"
USAGE = LAB / "cc_usage.jsonl"
CFG_DIR = SCRATCH / "cfg"                      # clean Claude Code config dir (no personal setup)
LOGIN_DIR = Path.home() / ".claude"            # where the owner's login lives (read via secure storage)
# Outside /home (Claude Code loads .claude/CLAUDE.md from every ancestor folder) and outside any
# folder laid out like a Claude Code session scratchpad (claude/s/<digits>/scratchpad), where
# Claude Code 2.1.346 refuses to load CLAUDE.md and AGENTS.md.
WORK_ROOT = Path(os.environ.get("CC_WORK_ROOT", f"/tmp/cc-lab-{os.getuid()}"))
VENV = WORK_ROOT / "venv"                      # pytest env visible inside the sandbox
SANDBOX_SETTINGS = LAB / "sandbox-settings.json"
A08 = ROOT / "a08"                             # Agentic AI Part 8 tasks (code/agents-lab/experiments/a08)

# Per-part caps on subscription runs: (haiku-scale runs, sonnet-or-larger runs).
CAPS = {"c01": (150, 30), "c02": (150, 30), "c02h": (100, 10), "c03": (150, 30), "c04": (150, 30)}
DEFAULT_CAP = (150, 30)

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def run_cost(res):
    """This run's list-price estimate. On a resumed session total_cost_usd and modelUsage are the
    whole session's running total; model_usage_since_last_result holds just this run."""
    since = res.get("model_usage_since_last_result")
    if since:
        return sum((v or {}).get("costUSD") or 0 for v in since.values())
    return res.get("total_cost_usd")


def run_totals(results):
    """Per-run cost, turns and tokens summed over every result event in one run's stream.
    A run emits more than one result event when a background task (a subagent, a background
    shell) wakes it after it first finished. Each event's num_turns, usage and
    model_usage_since_last_result cover only its own segment, while total_cost_usd is the
    session's running total (including any earlier session it resumed). Summing the segments
    gives this run alone in both cases; with one result event it equals run_cost()."""
    if not results:
        return {}
    if any("model_usage_since_last_result" in r for r in results):
        cost = sum(sum((v or {}).get("costUSD") or 0 for v in (r.get("model_usage_since_last_result") or {}).values())
                   for r in results)
        if len(results) == 1:
            cost = run_cost(results[0])
    else:
        cost = results[-1].get("total_cost_usd")
    tok = lambda k: sum((r.get("usage") or {}).get(k) or 0 for r in results)
    return dict(run_cost_usd=cost, num_turns=sum(r.get("num_turns") or 0 for r in results),
                input_tokens=tok("input_tokens"), output_tokens=tok("output_tokens"),
                cache_read=tok("cache_read_input_tokens"), cache_write=tok("cache_creation_input_tokens"),
                n_results=len(results))


def cost_of(rec):
    c = rec.get("run_cost_usd")
    return (c if c is not None else rec.get("total_cost_usd")) or 0


def _redact_obj(o):
    if isinstance(o, str):
        return EMAIL.sub("<email>", o)
    if isinstance(o, list):
        return [_redact_obj(x) for x in o]
    if isinstance(o, dict):
        return {k: _redact_obj(v) for k, v in o.items()}
    return o


def redact_jsonl(text):
    """Redact emails inside decoded JSON strings, so an escape like \\n@decorator can't break a line."""
    lines = []
    for line in text.splitlines():
        try:
            lines.append(json.dumps(_redact_obj(json.loads(line)), ensure_ascii=False))
        except ValueError:
            lines.append(EMAIL.sub("<email>", line))
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def cc_version():
    out = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout
    return out.split()[0] if out else "unknown"


def clean_env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith("CLAUDE") or k == "ANTHROPIC_API_KEY" or k.startswith("ANTHROPIC_"))}
    env.update(CLAUDE_CONFIG_DIR=str(CFG_DIR), CLAUDE_SECURESTORAGE_CONFIG_DIR=str(LOGIN_DIR),
               CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", DISABLE_AUTOUPDATER="1")
    if VENV.exists():
        env["PATH"] = f"{VENV}/bin:" + env.get("PATH", "/usr/bin:/bin")
        env["VIRTUAL_ENV"] = str(VENV)
    env.update(extra or {})
    return env


def ensure_venv():
    """(Re)create the pytest venv under WORK_ROOT (/tmp is wiped on reboot)."""
    if (VENV / "bin" / "pytest").exists():
        return
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    uv = shutil.which("uv") or str(Path.home() / ".local/bin/uv")
    e = dict(os.environ, UV_CACHE_DIR=str(ROOT / "uvcache"))
    subprocess.run([uv, "venv", "-q", "-p", "python3.12", str(VENV)], check=True, env=e)
    subprocess.run([uv, "pip", "install", "-q", "--python", str(VENV / "bin/python"), "pytest",
                    "pytest-timeout", "simplejson", "freezegun", "pyyaml", "python-dateutil",
                    "typing_extensions"], check=True, env=e)


def new_workdir(name, src=None, git_commit=True):
    """A fresh work dir under WORK_ROOT, optionally a copy of `src`, committed as a git repo."""
    ensure_venv()
    d = WORK_ROOT / "runs" / f"{name}-{uuid.uuid4().hex[:8]}"
    if src:
        shutil.copytree(src, d)
    else:
        d.mkdir(parents=True)
    if git_commit and not (d / ".git").exists():
        g = ["git", "-C", str(d), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid"]
        subprocess.run(g[:3] + ["init", "-q"], check=True)
        subprocess.run(g + ["add", "-A"], check=True)
        subprocess.run(g + ["commit", "-qm", "base", "--allow-empty"], check=True)
    return d


def task_workdir(task_id):
    """Fresh copy of an Agentic AI Part 8 task's buggy base (hidden tests stay in A08)."""
    return new_workdir(task_id, A08 / "tasks" / task_id / "base")


def _count(part):
    n = [0, 0]
    if USAGE.exists():
        for line in USAGE.read_text().splitlines():
            r = json.loads(line)
            if r["part"] == part:
                n[0 if "haiku" in r["model"] else 1] += 1
    return n


def check_cap(part, model, k=1):
    cap = CAPS.get(part, DEFAULT_CAP)
    used = _count(part)
    i = 0 if "haiku" in model else 1
    if used[i] + k > cap[i]:
        raise RuntimeError(f"run cap reached for {part}: {used[i]}/{cap[i]} ({'haiku' if i == 0 else 'sonnet+'})")


def run(prompt, workdir, part, arm, model="claude-haiku-5-5", task=None, rep=0, settings=None,
        sandbox=True, permission_mode="acceptEdits", effort=None, max_turns=None, timeout=1200,
        extra_args=(), setting_sources="project", env_extra=None, save=True, note=""):
    """Run one headless Claude Code session in `workdir`. Returns the parsed result record.

    settings: path or dict passed with --settings (merged with the sandbox settings when sandbox=True).
    extra_args: more CLI flags, e.g. ["--append-system-prompt", "..."] or ["--resume", sid].
    """
    check_cap(part, model)
    workdir = Path(workdir)
    assert not str(workdir.resolve()).startswith(str(Path.home())), "work dir must be outside /home"
    s = json.loads(SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home()))) if sandbox else {}
    if settings:
        user_s = json.loads(Path(settings).read_text()) if isinstance(settings, (str, Path)) else settings
        for k, v in user_s.items():
            if isinstance(v, dict) and isinstance(s.get(k), dict):
                s[k] = {**s[k], **v}
            else:
                s[k] = v
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", model,
           "--setting-sources", setting_sources, "--strict-mcp-config", "--no-session-persistence",
           "--permission-mode", permission_mode]
    if s:
        cmd += ["--settings", json.dumps(s)]
    if effort:
        cmd += ["--effort", effort]
    if max_turns:
        cmd += ["--max-turns", str(max_turns)]
    cmd += list(extra_args)
    if "--resume" in extra_args or "--continue" in extra_args:
        cmd.remove("--no-session-persistence")
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=workdir, env=clean_env(env_extra), stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=timeout)
        out, err, timed_out = p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = (e.stderr or b"").decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
        timed_out = True
    wall = time.time() - t0
    events = []
    for line in out.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(events) if e.get("type") == "result"), {})
    usage = res.get("usage", {})
    tool_calls = [b.get("name") for e in events if e.get("type") == "assistant"
                  for b in e.get("message", {}).get("content", []) if isinstance(b, dict) and b.get("type") == "tool_use"]
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part=part, arm=arm, task=task, rep=rep, model=model,
               effort=effort, cc_version=init.get("claude_code_version"), api_key_source=init.get("apiKeySource"),
               sandbox_enabled=init.get("sandbox_enabled"), permission_mode=init.get("permissionMode"),
               session_id=res.get("session_id") or init.get("session_id"),
               is_error=res.get("is_error", True), subtype=res.get("subtype"), timed_out=timed_out,
               num_turns=res.get("num_turns"), duration_ms=res.get("duration_ms"), wall_s=round(wall, 1),
               total_cost_usd=res.get("total_cost_usd"), run_cost_usd=run_cost(res),
               input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
               cache_read=usage.get("cache_read_input_tokens"), cache_write=usage.get("cache_creation_input_tokens"),
               model_usage=res.get("modelUsage"), n_tool_calls=len(tool_calls), tool_calls=tool_calls,
               permission_denials=len(res.get("permission_denials") or []),
               subagents=(res.get("subagent_stats") or {}).get("spawned"), note=note)
    results = [e for e in events if e.get("type") == "result"]
    if len(results) > 1:
        rec.update(run_totals(results))
    rec["n_results"] = len(results)
    if rec["api_key_source"] not in (None, "none"):
        raise RuntimeError(f"run used an API key source ({rec['api_key_source']}); expected subscription login")
    if save:
        d = RUNS / part / arm
        d.mkdir(parents=True, exist_ok=True)
        stem = f"{task or 'run'}-r{rep}-{(rec['session_id'] or uuid.uuid4().hex)[:8]}"
        (d / f"{stem}.jsonl").write_text(redact_jsonl(out))
        if err.strip():
            (d / f"{stem}.err").write_text(EMAIL.sub("<email>", err))
        rec["transcript"] = str(d / f"{stem}.jsonl")
    rec["result_text"] = EMAIL.sub("<email>", res.get("result") or "")[:4000]
    rec["sandbox_warning"] = "Sandbox disabled" in err
    with open(USAGE, "a") as f:
        f.write(json.dumps({k: v for k, v in rec.items() if k != "result_text"}) + "\n")
    return rec


def grade_task(task_id, workdir):
    """Grade a workspace with Agentic AI Part 8's hidden tests (no network)."""
    sys.path.insert(0, str(A08 / "scripts"))
    from tasklib import TASKS, grade  # noqa: E402
    task = json.loads((TASKS / task_id / "task.json").read_text())
    return grade(task, workdir)


def load_tasks():
    return [json.loads((d / "task.json").read_text()) for d in sorted((A08 / "tasks").iterdir())
            if (d / "task.json").exists()]


def summary(part=None):
    rows = [json.loads(l) for l in USAGE.read_text().splitlines()] if USAGE.exists() else []
    rows = [r for r in rows if part is None or r["part"] == part]
    by = {}
    for r in rows:
        k = (r["part"], r["model"])
        n, c = by.get(k, (0, 0.0))
        by[k] = (n + 1, c + cost_of(r))
    for (p, m), (n, c) in sorted(by.items()):
        print(f"{p:5s} {m:22s} runs={n:4d} list-price est=${c:.2f}")
    print(f"TOTAL runs={len(rows)} list-price est=${sum(cost_of(r) for r in rows):.2f}")


if __name__ == "__main__":
    summary(sys.argv[1] if len(sys.argv) > 1 else None)
