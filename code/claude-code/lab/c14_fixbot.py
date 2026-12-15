"""Part 14 (c14): fixbot ported to the Java Agent SDK (in.vidyalai:claude-agent-sdk-java 0.2.9) on the hard set.

Same setup as Part 13's fixbot arm (c13_sdk.py), per the frozen spec c13/agent/SPEC.md: claude-haiku-5-5,
default effort, acceptEdits, Claude Code sandbox on (cc_run's sandbox settings) with a Bash allow rule,
setting sources project, strict MCP config, no session persistence, max turns 40, preset system prompt +
append_prompt.md, run_tests (bwrap), PreToolUse hook, canUseTool, structured output, prompt
hard_tasks.prompt_for(task). Each run starts a fresh JVM (java lab.RunOne) whose environment is
cc_run.clean_env(hard_tasks.dev_env(wd)); the Java code passes that environment as options.env.

Usage: python c14_fixbot.py pilot TASK [REP] [--wire]   # one run, graded (--wire: through the recording wrapper)
       python c14_fixbot.py main REPS [--workers 2]
"""

import json
import os
import random
import signal
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import c14_java as c  # noqa: E402
import cc_run  # noqa: E402
import hard_tasks as ht  # noqa: E402

PART = "c14"
MODEL = "claude-haiku-5-5"
OUT = cc_run.ROOT / "c14"
RESULTS = OUT / "results.jsonl"
WORKDIRS = OUT / "created_dirs.txt"
JAVA_CP = f"{OUT}/fixbot-java/target/classes:{OUT}/fixbot-java/target/lib/*"
_lock = threading.Lock()


def settings():
    s = json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home())))
    s["permissions"] = {**s["permissions"], "allow": ["Bash"]}
    s["env"] = {"C14_RUN_ID": uuid.uuid4().hex[:12]}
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
    bash_pytest = sum(1 for n, i in tool_uses if n == "Bash" and "pytest" in (i.get("command") or ""))
    run_tests = sum(1 for n, _ in tool_uses if n == "mcp__lab__run_tests")
    return dict(bash_pytest=bash_pytest, run_tests=run_tests)


def run_fixbot(task, rep, arm="fixbot-java", note="", wire=False):
    c.check_cap(MODEL)
    ht.ensure_venv()
    wd = new_wd(task["id"])
    tmp = Path(tempfile.mkdtemp(prefix=f"c14-{wd.name}-", dir=cc_run.WORK_ROOT))
    with _lock, open(WORKDIRS, "a") as f:
        f.write(str(tmp) + "\n")
    (tmp / "prompt.txt").write_text(ht.prompt_for(task))
    (tmp / "settings.json").write_text(json.dumps(settings()))
    env = cc_run.clean_env(ht.dev_env(wd))
    cli = shutil.which("claude", path=env["PATH"]) or c.REAL_CLAUDE
    if wire:
        wire_dir = cc_run.WORK_ROOT / "c14-wire" / wd.name
        with _lock, open(WORKDIRS, "a") as f:
            f.write(str(wire_dir) + "\n")
        env.update(C14_WIRE_DIR=str(wire_dir), REAL_CLAUDE=c.REAL_CLAUDE, C14_SANDBOX_SETTINGS="{}")
        cli = str(c.WRAPPER_BIN / "claude")
    cmd = ["java", "-cp", JAVA_CP, "lab.RunOne", str(wd), str(tmp / "prompt.txt"), str(tmp / "settings.json"),
           str(tmp / "out"), MODEL, cli]
    t0 = time.time()
    # RunOne stops itself after 1200 s (the SDK's shutdown hook then stops the CLI); this is a backstop.
    p = subprocess.Popen(cmd, cwd=wd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        _, stderr = p.communicate(timeout=1290)
        timed_out = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        _, stderr = p.communicate()
        timed_out = True
    t_end = time.time()
    proc_wall = t_end - t0
    out = json.loads((tmp / "out" / "out.json").read_text()) if (tmp / "out" / "out.json").exists() else {}
    timed_out = timed_out or bool(out.get("timed_out"))
    stream_text = (tmp / "out" / "stream.jsonl").read_text() if (tmp / "out" / "stream.jsonl").exists() else ""
    stream = [json.loads(l) for l in stream_text.splitlines() if l.strip()]
    r, init = out.get("result") or {}, out.get("init") or {}
    tool_uses = [(b.get("name"), b.get("input") or {}) for m in stream if m["_type"] == "AssistantMessage"
                 for b in m.get("content", []) if isinstance(b, dict) and "name" in b and "input" in b]
    usage = r.get("usage") or {}
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part=PART, arm=arm, task=task["id"], rep=rep, model=MODEL,
               effort=None, cc_version=init.get("claude_code_version"), api_key_source=init.get("apiKeySource"),
               sandbox_enabled=init.get("sandbox_enabled"), permission_mode=init.get("permissionMode"),
               session_id=r.get("session_id") or init.get("session_id"), is_error=r.get("is_error", True),
               subtype=r.get("subtype"), timed_out=timed_out, num_turns=r.get("num_turns"),
               duration_ms=r.get("duration_ms"), wall_s=round(proc_wall, 1), total_cost_usd=r.get("total_cost_usd"),
               run_cost_usd=r.get("total_cost_usd"), input_tokens=usage.get("input_tokens"),
               output_tokens=usage.get("output_tokens"), cache_read=usage.get("cache_read_input_tokens"),
               cache_write=usage.get("cache_creation_input_tokens"), model_usage=r.get("modelUsage"),
               n_tool_calls=len(tool_uses), tool_calls=[n for n, _ in tool_uses],
               permission_denials=len(r.get("permission_denials") or []), subagents=None,
               note=note or "Agent SDK (Java) 0.2.9")
    d = cc_run.RUNS / PART / arm
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{task['id']}-r{rep}-{(rec['session_id'] or uuid.uuid4().hex)[:8]}"
    (d / f"{stem}.jsonl").write_text(c.scrub(cc_run.redact_jsonl(stream_text)))
    if stderr.strip():
        (d / f"{stem}.err").write_text(c.scrub(stderr))
    rec["transcript"] = str(d / f"{stem}.jsonl")
    rec["sandbox_warning"] = "Sandbox disabled" in stderr
    with _lock, open(cc_run.USAGE, "a") as f:
        f.write(json.dumps(rec) + "\n")
    if rec["api_key_source"] not in (None, "none"):
        raise RuntimeError(f"apiKeySource={rec['api_key_source']}: expected none (subscription login)")
    if (rec["sandbox_enabled"] is not True and not timed_out) or rec["sandbox_warning"]:
        raise RuntimeError(f"sandbox not enabled: {rec['sandbox_enabled']}")
    audit = Path(out.get("audit") or wd.parent / f"{wd.name}.audit.jsonl")
    with _lock, open(WORKDIRS, "a") as f:
        f.write(str(audit) + "\n")
    audit_rows = [json.loads(l) for l in audit.read_text().splitlines()] if audit.exists() else []
    agent_diff = diff(wd)
    g = ht.grade(task, wd)
    so = r.get("structured_output")
    row = dict(rec, resolved=g["resolved"], grade=g, structured_output=so,
               result_text=c.scrub(r.get("result") or "")[:2000], errors=r.get("errors"),
               terminal_reason=r.get("terminal_reason"), stop_reason=r.get("stop_reason"),
               jvm_start_to_main_s=out.get("jvm_start_to_main_s"), main_to_fix_s=out.get("main_to_fix_s"),
               t_connect_s=out.get("t_connect_s"), popen_epoch=t0, proc_end_epoch=t_end,
               jvm_start_epoch=out.get("jvm_start_epoch"), main_epoch=out.get("main_epoch"),
               fix_start_epoch=out.get("fix_start_epoch"), fix_end_epoch=out.get("fix_end_epoch"),
               exit_epoch=out.get("exit_epoch"), t_init_s=out.get("t_init_s"),
               t_first_assistant_s=out.get("t_first_assistant_s"), sdk_wall_s=out.get("sdk_wall_s"),
               test_calls=out.get("test_calls"), **tool_stats(tool_uses),
               hook_denials=[a["input"].get("command") for a in audit_rows if a.get("decision") == "deny"],
               can_use_tool=[a["tool"] for a in audit_rows if a.get("event") == "can_use_tool"],
               n_audit=len(audit_rows), structured_calls=sum(1 for n, _ in tool_uses if n == "StructuredOutput"),
               sdk_error=out.get("sdk_error"), child_env_keys=out.get("child_env_keys"), workdir=str(wd),
               audit=str(audit), agent_diff=c.scrub(agent_diff)[:20000], wire=wire)
    if wire:
        save = OUT / "wire" / stem
        save.mkdir(parents=True, exist_ok=True)
        for f in sorted(Path(cc_run.WORK_ROOT / "c14-wire" / wd.name).glob("*")):
            (save / f.name).write_text(c.scrub(cc_run.redact_jsonl(f.read_text())))
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps({k: v for k, v in row.items() if k != "model_usage"}, default=str) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    return row


def summary_line(row):
    g = row["grade"]
    return (f"{row['task']:36s} r{row['rep']} resolved={row['resolved']} f2p={g['f2p_pass']}/{g['f2p_total']} "
            f"p2p_fail={g['p2p_fail']} turns={row['num_turns']} ${row['run_cost_usd'] or 0:.4f} {row['wall_s']}s "
            f"{row['subtype']} rt={row['run_tests']} bp={row['bash_pytest']} cut={len(row['can_use_tool'])} "
            f"deny={len(row['hook_denials'])} so={'y' if row['structured_output'] else 'n'}")


def done():
    if not RESULTS.exists():
        return set()
    return {(r["task"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())
            if not r.get("note", "").startswith("pilot")}


def main(reps, workers=2):
    tasks = ht.load_tasks()
    seen = done()
    jobs = [(t, r) for r in range(reps) for t in tasks if (t["id"], r) not in seen]
    random.Random(14).shuffle(jobs)
    print(f"{len(tasks)} tasks, {len(jobs)} runs to do", flush=True)
    stop = threading.Event()

    def one(ij):
        i, (t, r) = ij
        if stop.is_set():
            return
        if i < workers:
            time.sleep(10 * i)
        try:
            print(summary_line(run_fixbot(t, r)), flush=True)
        except Exception as e:
            print(f"{t['id']} r{r} ERROR {type(e).__name__}: {e}", flush=True)
            if any(s in str(e) for s in ("cap", "sandbox", "apiKeySource")):
                stop.set()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


if __name__ == "__main__":
    cmd = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    if cmd == "pilot":
        t = ht.load_tasks([sys.argv[2]])[0]
        rep = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 0
        row = run_fixbot(t, rep, note="pilot", wire="--wire" in sys.argv)
        print(summary_line(row))
        print(json.dumps({k: row.get(k) for k in ("structured_output", "jvm_start_to_main_s", "main_to_fix_s",
                                                  "t_connect_s", "t_init_s", "t_first_assistant_s", "sdk_wall_s",
                                                  "wall_s", "hook_denials", "can_use_tool", "test_calls",
                                                  "child_env_keys", "cc_version", "api_key_source", "sandbox_enabled",
                                                  "transcript", "terminal_reason", "errors", "sdk_error")},
                         indent=1, default=str))
    elif cmd == "main":
        w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 2
        main(int(sys.argv[2]), w)
