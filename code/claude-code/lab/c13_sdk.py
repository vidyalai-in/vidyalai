"""Part 13 (c13): fixbot (Claude Agent SDK, Python) vs plain `claude -p` on the hard task set.

Arms (claude-haiku-5-5, default effort, acceptEdits, Claude Code sandbox on, setting sources project,
strict MCP config, no session persistence, max turns 40, PYTHONPATH etc. via the env (hard_tasks.dev_env),
Bash allowed by a settings allow rule in both arms; Bash still runs inside the sandbox):
  fixbot  c13/agent/fixbot.py: SDK query(), preset system prompt + append_prompt.md, run_tests MCP tool,
          PreToolUse hook, can_use_tool, structured output. Prompt: hard_tasks.prompt_for(task).
  cli     cc_run.run(): prompt_for(task) + "\n\n" + append_prompt.md as the -p prompt.

SDK runs don't go through cc_run.run(), so this module checks the cap, writes the same usage record
schema to cc_run.USAGE and saves the redacted message stream under cc/runs/c13/<arm>/.

Usage: python c13_sdk.py probe                 # bwrap isolation probe for run_tests
       python c13_sdk.py pilot TASK [REP]       # one fixbot run, graded
       python c13_sdk.py pilotcli TASK [REP]    # one cli run, graded
       python c13_sdk.py main REPS [--workers 2]
"""

import asyncio
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import cc_run  # noqa: E402
import hard_tasks as ht  # noqa: E402

AGENT = cc_run.ROOT / "c13" / "agent"
sys.path.insert(0, str(AGENT))
import fixbot  # noqa: E402

PART = "c13"
MODEL = "claude-haiku-5-5"
OUT = cc_run.ROOT / "c13"
RESULTS = OUT / "results.jsonl"
WORKDIRS = OUT / "workdirs.txt"   # every work dir this part created (cleanup by exact path)
_lock = threading.Lock()

# The SDK merges options.env on top of os.environ: drop the parent session's CLAUDE*/ANTHROPIC* vars here
# so none can reach the CLI (clean_env() adds back only the lab's isolated config).
for _k in [k for k in os.environ if k.startswith(("CLAUDE", "ANTHROPIC"))]:
    del os.environ[_k]

_GIT_NAME = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True).stdout.strip()


def redact_names(text):
    """Replace the git user's name words (safe inside JSON text: plain words only)."""
    if _GIT_NAME:
        for w in {_GIT_NAME, *_GIT_NAME.split()}:
            if len(w) >= 3:
                text = re.sub(re.escape(w), "<name>", text)
    return text


def redact(text):  # plain text only; for JSONL use redact_names(cc_run.redact_jsonl(text))
    text = cc_run.EMAIL.sub(lambda m: m.group(0) if m.group(0) == "lab@example.invalid" else "<email>", text)
    if _GIT_NAME:
        for w in {_GIT_NAME, *_GIT_NAME.split()}:
            if len(w) >= 3:
                text = re.sub(re.escape(w), "<name>", text)
    return text


def settings():
    s = json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home())))
    s["permissions"] = {**s["permissions"], "allow": ["Bash"]}
    s["env"] = {"C13_RUN_ID": uuid.uuid4().hex[:12]}
    return s


def new_wd(task_id):
    wd = ht.task_workdir(task_id)
    for k, v in (("user.name", "lab"), ("user.email", "lab@example.invalid")):
        subprocess.run(["git", "-C", str(wd), "config", k, v], check=True)
    with _lock, open(WORKDIRS, "a") as f:
        f.write(str(wd) + "\n")
    return wd


def diff(wd):
    subprocess.run(["git", "-C", str(wd), "add", "-A", "-N"], capture_output=True)
    return subprocess.run(["git", "-C", str(wd), "diff"], capture_output=True, text=True).stdout


def tool_stats(tool_uses):
    """tool_uses: list of (name, input dict)."""
    bash_pytest = sum(1 for n, i in tool_uses if n == "Bash" and "pytest" in (i.get("command") or ""))
    run_tests = sum(1 for n, _ in tool_uses if n == "mcp__lab__run_tests")
    return dict(bash_pytest=bash_pytest, run_tests=run_tests)


def child_env_keys():
    """Names (not values) of CLAUDE*/ANTHROPIC* variables in the environment of this process's children."""
    keys = set()
    for t in Path(f"/proc/{os.getpid()}/task").iterdir():
        for pid in (t / "children").read_text().split():
            try:
                env = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
            except OSError:
                continue
            keys |= {e.split(b"=", 1)[0].decode() for e in env if e.startswith((b"CLAUDE", b"ANTHROPIC"))}
    return sorted(keys)


async def _fix_with_envcheck(wd, prompt, env, audit, **kw):
    seen = {}

    async def watch():
        for _ in range(60):
            await asyncio.sleep(1)
            k = child_env_keys()
            if k:
                seen["keys"] = k
                return

    w = asyncio.create_task(watch())
    try:
        out = await asyncio.wait_for(fixbot.fix(wd, prompt, env, audit, **kw), timeout=1200)
        out["timed_out"] = False
    except asyncio.TimeoutError:
        out = dict(result=None, init={}, stream=[], test_calls=[], stderr=[], error="timeout", t_init_s=None,
                   t_first_assistant_s=None, wall_s=1200.0, timed_out=True)
    w.cancel()
    out["child_env_keys"] = seen.get("keys")
    return out


def run_fixbot(task, rep, arm="fixbot", note=""):
    cc_run.check_cap(PART, MODEL)
    ht.ensure_venv()
    wd = new_wd(task["id"])
    audit = wd.parent / f"{wd.name}.audit.jsonl"
    env = cc_run.clean_env(ht.dev_env(wd))
    t0 = time.time()
    out = asyncio.run(_fix_with_envcheck(wd, ht.prompt_for(task), env, audit, model=MODEL, settings=settings(),
                                         cli_path=shutil.which("claude")))
    wall = time.time() - t0
    r, init = out["result"], out["init"]
    stream_text = "\n".join(json.dumps(m, default=str) for m in out["stream"]) + "\n"
    tool_uses = [(b.get("name"), b.get("input") or {}) for m in out["stream"] if m["_type"] == "AssistantMessage"
                 for b in m.get("content", []) if isinstance(b, dict) and "name" in b and "input" in b]
    usage = (r.usage if r else None) or {}
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part=PART, arm=arm, task=task["id"], rep=rep, model=MODEL,
               effort=None, cc_version=init.get("claude_code_version"), api_key_source=init.get("apiKeySource"),
               sandbox_enabled=init.get("sandbox_enabled"), permission_mode=init.get("permissionMode"),
               session_id=(r.session_id if r else None) or init.get("session_id"),
               is_error=r.is_error if r else True, subtype=r.subtype if r else None, timed_out=out["timed_out"],
               num_turns=r.num_turns if r else None, duration_ms=r.duration_ms if r else None, wall_s=round(wall, 1),
               total_cost_usd=r.total_cost_usd if r else None, run_cost_usd=r.total_cost_usd if r else None,
               input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
               cache_read=usage.get("cache_read_input_tokens"), cache_write=usage.get("cache_creation_input_tokens"),
               model_usage=r.model_usage if r else None, n_tool_calls=len(tool_uses),
               tool_calls=[n for n, _ in tool_uses], permission_denials=len((r.permission_denials if r else None) or []),
               subagents=None, note=note or "Agent SDK (Python)")
    d = cc_run.RUNS / PART / arm
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{task['id']}-r{rep}-{(rec['session_id'] or uuid.uuid4().hex)[:8]}"
    (d / f"{stem}.jsonl").write_text(redact_names(cc_run.redact_jsonl(stream_text)))
    if out["stderr"]:
        (d / f"{stem}.err").write_text(redact("\n".join(out["stderr"])))
    rec["transcript"] = str(d / f"{stem}.jsonl")
    rec["sandbox_warning"] = any("Sandbox disabled" in s for s in out["stderr"])
    with _lock, open(cc_run.USAGE, "a") as f:
        f.write(json.dumps(rec) + "\n")
    if rec["api_key_source"] not in (None, "none"):
        raise RuntimeError(f"apiKeySource={rec['api_key_source']}: expected none (subscription login)")
    if rec["sandbox_enabled"] is not True or rec["sandbox_warning"]:
        raise RuntimeError(f"sandbox not enabled: {rec['sandbox_enabled']}")
    audit_rows = [json.loads(l) for l in audit.read_text().splitlines()] if audit.exists() else []
    agent_diff = diff(wd)
    g = ht.grade(task, wd)
    so = r.structured_output if r else None
    row = dict(rec, resolved=g["resolved"], grade=g, structured_output=so,
               result_text=redact((r.result or "") if r else "")[:2000], errors=(r.errors if r else None),
               terminal_reason=(r.terminal_reason if r else None), stop_reason=(r.stop_reason if r else None),
               t_init_s=out["t_init_s"], t_first_assistant_s=out["t_first_assistant_s"],
               sdk_wall_s=round(out["wall_s"], 2), test_calls=out["test_calls"], **tool_stats(tool_uses),
               hook_denials=[a["input"].get("command") for a in audit_rows if a.get("decision") == "deny"],
               can_use_tool=[a["tool"] for a in audit_rows if a.get("event") == "can_use_tool"],
               n_audit=len(audit_rows), structured_calls=sum(1 for n, _ in tool_uses if n == "StructuredOutput"),
               sdk_error=out.get("error"), child_env_keys=out["child_env_keys"], workdir=str(wd), audit=str(audit),
               agent_diff=redact(agent_diff)[:20000])
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps({k: v for k, v in row.items() if k != "model_usage"}, default=str) + "\n")
    return row


def run_cli(task, rep, arm="cli"):
    ht.ensure_venv()
    wd = new_wd(task["id"])
    prompt = ht.prompt_for(task) + "\n\n" + fixbot.APPEND
    rec = cc_run.run(prompt, wd, PART, arm, model=MODEL, task=task["id"], rep=rep, settings=settings(),
                     env_extra=ht.dev_env(wd), max_turns=40)
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning") or rec.get("api_key_source") not in (None, "none"):
        raise RuntimeError(f"isolation check failed: {rec.get('sandbox_enabled')} {rec.get('api_key_source')}")
    tool_uses = []
    events = [json.loads(l) for l in Path(rec["transcript"]).read_text().splitlines() if l.strip()]
    for e in events:
        if e.get("type") == "assistant":
            for b in e["message"].get("content", []):
                if b.get("type") == "tool_use":
                    tool_uses.append((b["name"], b.get("input") or {}))
    first_asst = next((e for e in events if e.get("type") == "assistant"), None)
    agent_diff = diff(wd)
    g = ht.grade(task, wd)
    row = dict({k: v for k, v in rec.items() if k != "model_usage"}, resolved=g["resolved"], grade=g,
               result_text=redact(rec.get("result_text") or "")[:2000], **tool_stats(tool_uses),
               hook_denials=[], workdir=str(wd), agent_diff=redact(agent_diff)[:20000],
               has_first_assistant=first_asst is not None)
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps(row, default=str) + "\n")
    return row


TS_DIR = OUT / "ts"


def run_ts(task, rep, arm="fixbot_ts"):
    """The TypeScript twin (c13/ts/fixbot.mts), run with node in a cleaned environment."""
    cc_run.check_cap(PART, MODEL)
    ht.ensure_venv()
    wd = new_wd(task["id"])
    audit = wd.parent / f"{wd.name}.audit.jsonl"
    tmp = wd.parent / f"{wd.name}.ts"
    (tmp.parent / f"{tmp.name}.prompt.txt").write_text(ht.prompt_for(task))
    (tmp.parent / f"{tmp.name}.settings.json").write_text(json.dumps(settings()))
    env = cc_run.clean_env({**ht.dev_env(wd), "FIXBOT_CLI": shutil.which("claude")})
    t0 = time.time()
    try:
        p = subprocess.run(["node", str(TS_DIR / "fixbot.mts"), str(wd), f"{tmp}.prompt.txt", f"{tmp}.settings.json",
                            str(audit), str(tmp)], cwd=TS_DIR, env=env, capture_output=True, text=True, timeout=1260)
        node_err, timed_out = p.stderr, False
    except subprocess.TimeoutExpired:
        node_err, timed_out = "timeout", True
    wall = time.time() - t0
    stream_path, timing_path = Path(f"{tmp}.stream.jsonl"), Path(f"{tmp}.timing.json")
    events = [json.loads(l) for l in stream_path.read_text().splitlines() if l.strip()] if stream_path.exists() else []
    timing = json.loads(timing_path.read_text()) if timing_path.exists() else {}
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(events) if e.get("type") == "result"), {})
    usage = res.get("usage") or {}
    tool_uses = [(b["name"], b.get("input") or {}) for e in events if e.get("type") == "assistant"
                 for b in e["message"].get("content", []) if b.get("type") == "tool_use"]
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part=PART, arm=arm, task=task["id"], rep=rep, model=MODEL,
               effort=None, cc_version=init.get("claude_code_version"), api_key_source=init.get("apiKeySource"),
               sandbox_enabled=init.get("sandbox_enabled"), permission_mode=init.get("permissionMode"),
               session_id=res.get("session_id") or init.get("session_id"), is_error=res.get("is_error", True),
               subtype=res.get("subtype"), timed_out=timed_out, num_turns=res.get("num_turns"),
               duration_ms=res.get("duration_ms"), wall_s=round(wall, 1), total_cost_usd=res.get("total_cost_usd"),
               run_cost_usd=res.get("total_cost_usd"), input_tokens=usage.get("input_tokens"),
               output_tokens=usage.get("output_tokens"), cache_read=usage.get("cache_read_input_tokens"),
               cache_write=usage.get("cache_creation_input_tokens"), model_usage=res.get("modelUsage"),
               n_tool_calls=len(tool_uses), tool_calls=[n for n, _ in tool_uses],
               permission_denials=len(res.get("permission_denials") or []), subagents=None,
               note="Agent SDK (TypeScript)")
    d = cc_run.RUNS / PART / arm
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{task['id']}-r{rep}-{(rec['session_id'] or uuid.uuid4().hex)[:8]}"
    if stream_path.exists():
        (d / f"{stem}.jsonl").write_text(redact_names(cc_run.redact_jsonl(stream_path.read_text())))
    if node_err.strip():
        (d / f"{stem}.err").write_text(redact(node_err))
    rec["transcript"] = str(d / f"{stem}.jsonl")
    rec["sandbox_warning"] = "Sandbox disabled" in node_err
    with _lock, open(cc_run.USAGE, "a") as f:
        f.write(json.dumps(rec) + "\n")
    if rec["api_key_source"] not in (None, "none"):
        raise RuntimeError(f"apiKeySource={rec['api_key_source']}: expected none (subscription login)")
    if rec["sandbox_enabled"] is not True or rec["sandbox_warning"]:
        raise RuntimeError(f"sandbox not enabled: {rec['sandbox_enabled']}")
    audit_rows = [json.loads(l) for l in audit.read_text().splitlines()] if audit.exists() else []
    agent_diff = diff(wd)
    g = ht.grade(task, wd)
    row = dict({k: v for k, v in rec.items() if k != "model_usage"}, resolved=g["resolved"], grade=g,
               structured_output=res.get("structured_output"), result_text=redact(res.get("result") or "")[:2000],
               errors=res.get("errors"), terminal_reason=res.get("terminal_reason"), stop_reason=res.get("stop_reason"),
               t_init_s=timing.get("t_init_s"), t_first_assistant_s=timing.get("t_first_assistant_s"),
               sdk_wall_s=timing.get("wall_s"), sdk_error=timing.get("error"), **tool_stats(tool_uses),
               hook_denials=[a["input"].get("command") for a in audit_rows if a.get("decision") == "deny"],
               can_use_tool=[a["tool"] for a in audit_rows if a.get("event") == "can_use_tool"],
               n_audit=len(audit_rows), structured_calls=sum(1 for n, _ in tool_uses if n == "StructuredOutput"),
               workdir=str(wd), audit=str(audit), agent_diff=redact(agent_diff)[:20000])
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps(row, default=str) + "\n")
    for suffix in (".prompt.txt", ".settings.json", ".stream.jsonl", ".timing.json"):
        Path(f"{tmp}{suffix}").unlink(missing_ok=True)
    return row


def probe():
    """run_tests isolation probe: a test that tries a socket connect and a listing of the home folder."""
    wd = cc_run.new_workdir("c13-probe")
    with open(WORKDIRS, "a") as f:
        f.write(str(wd) + "\n")
    (wd / "test_probe.py").write_text(
        "import os, socket\n\n"
        "def test_network():\n"
        "    s = socket.socket(); s.settimeout(3)\n"
        "    s.connect(('1.1.1.1', 53))\n\n"
        "def test_home():\n"
        "    print(sorted(os.listdir(os.path.expanduser('~')))[:3])\n"
        "    assert os.listdir(os.path.expanduser('~'))\n\n"
        "def test_cache():\n"
        "    assert os.path.exists(os.path.expanduser('~/.cache/vidyalai-scratch/hard/tasks'))\n")
    env = ht.dev_env(wd)
    env = {**env, "PYTHONPATH": str(wd)}
    calls = []
    t = fixbot.make_run_tests(wd, env, calls)
    out = asyncio.run(t.handler({"paths": ["test_probe.py"]}))
    bad = asyncio.run(t.handler({"paths": ["tests/*.py"]}))
    outside = asyncio.run(t.handler({"paths": ["../../../etc/passwd"]}))
    res = dict(output=out["content"][0]["text"], glob=bad["content"][0]["text"], outside=outside["content"][0]["text"])
    print(json.dumps(res, indent=1))
    (OUT / "probe.json").write_text(json.dumps(res, indent=1))
    shutil.rmtree(wd)
    return res


def summary_line(row):
    g = row["grade"]
    return (f"{row['task']:36s} {row['arm']:6s} r{row['rep']} resolved={row['resolved']} f2p={g['f2p_pass']}/"
            f"{g['f2p_total']} p2p_fail={g['p2p_fail']} turns={row['num_turns']} ${row['run_cost_usd'] or 0:.4f} "
            f"{row['wall_s']}s {row['subtype']} rt={row['run_tests']} bp={row['bash_pytest']}")


def done():
    if not RESULTS.exists():
        return set()
    return {(r["task"], r["arm"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())
            if not r.get("note", "").startswith("pilot")}


def main(reps, workers=2, arms=("fixbot", "cli")):
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = ht.load_tasks()
    seen = done()
    jobs = [(t, a, r) for r in range(reps) for t in tasks for a in arms if (t["id"], a, r) not in seen]
    random.Random(13).shuffle(jobs)
    print(f"{len(tasks)} tasks, {len(jobs)} runs to do", flush=True)
    stop = threading.Event()

    def one(ij):
        i, (t, a, r) = ij
        if stop.is_set():
            return
        if i < workers:
            time.sleep(10 * i)
        try:
            row = run_fixbot(t, r) if a == "fixbot" else run_cli(t, r)
            print(summary_line(row), flush=True)
        except Exception as e:
            print(f"{t['id']} {a} r{r} ERROR {type(e).__name__}: {e}", flush=True)
            if any(s in str(e) for s in ("isolation", "cap", "sandbox", "apiKeySource")):
                stop.set()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


if __name__ == "__main__":
    cmd = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    if cmd == "probe":
        probe()
    elif cmd in ("pilot", "pilotcli", "ts"):
        t = ht.load_tasks([sys.argv[2]])[0]
        rep = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        row = (run_fixbot(t, rep, note="pilot") if cmd == "pilot" else run_cli(t, rep, arm="cli") if cmd == "pilotcli"
               else run_ts(t, rep))
        print(summary_line(row))
        print(json.dumps({k: row.get(k) for k in ("structured_output", "t_init_s", "t_first_assistant_s", "sdk_wall_s",
                                                  "hook_denials", "can_use_tool", "test_calls", "child_env_keys",
                                                  "cc_version", "api_key_source", "sandbox_enabled", "transcript",
                                                  "terminal_reason", "errors")}, indent=1, default=str))
    elif cmd == "main":
        w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 2
        main(int(sys.argv[2]), w)
