"""Part 14 (the Agent SDK in Java): glue for runs that go through the Java SDK instead of cc_run.run().

SDK runs don't pass through cc_run.run(), so this module does what run() would have done around them:
  * enforces Part 14's own caps (60 Haiku-scale, 6 Sonnet-or-larger runs) on top of cc_run.check_cap;
  * builds the JVM's environment from cc_run.clean_env() (no parent CLAUDE*/ANTHROPIC* variable), so
    the CLI the SDK spawns inherits only the lab's isolated config and the owner's subscription login;
  * turns a saved CLI stdout (stream-json) into one usage record in cc_run's schema, appends it to
    cc_run.USAGE, and saves the stream, redacted with cc_run.redact_jsonl, under cc/runs/c14/<arm>/.

`bin/claude` (in ~/.cache/vidyalai-scratch/c14/) is a recording wrapper used only for the repo's examples
and the wire trace: it tees the SDK<->CLI frames to files and adds the lab's isolation flags when the SDK
did not send them. The measured fixbot runs point the SDK at the real `claude` binary instead.
"""

import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
import cc_run  # noqa: E402

PART = "c14"
CAP = (60, 6)
C14 = cc_run.ROOT / "c14"
WRAPPER_BIN = C14 / "bin"
REAL_CLAUDE = subprocess.run(["bash", "-lc", "command -v claude"], capture_output=True, text=True).stdout.strip() \
    or str(Path.home() / ".local/bin/claude")
OWNER = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True).stdout.strip()


def check_cap(model, k=1):
    cc_run.check_cap(PART, model, k)
    used = cc_run._count(PART)
    i = 0 if "haiku" in model else 1
    if used[i] + k > CAP[i]:
        raise RuntimeError(f"Part 14 cap reached: {used[i]}/{CAP[i]}")


def sandbox_settings_json():
    return json.dumps(json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home()))))


def jvm_env(extra=None, wrapper=False):
    env = cc_run.clean_env(extra)
    leaked = [k for k in env if k.startswith("ANTHROPIC_") and k not in (extra or {})]
    assert not leaked, leaked
    if wrapper:
        env["PATH"] = f"{WRAPPER_BIN}:" + env["PATH"]
        env["REAL_CLAUDE"] = REAL_CLAUDE
        env["C14_SANDBOX_SETTINGS"] = sandbox_settings_json()
    return env


def scrub(text):
    """Emails and the owner's name out of anything saved outside cc/runs."""
    text = cc_run.EMAIL.sub(lambda m: m.group(0) if m.group(0) == "lab@example.invalid" else "<email>", text)
    if OWNER:
        for w in {OWNER, *OWNER.split()}:
            if len(w) >= 4:
                text = re.sub(re.escape(w), "<name>", text, flags=re.I)
    user = os.environ.get("USER", "")
    if user:
        text = re.sub(rf"\b{re.escape(user)}\b(?![-_/.]?lab)", "<user>", text)
    return text


def record(stdout_text, arm, task=None, rep=0, model="claude-haiku-5-5", wall_s=None, note="", extra=None):
    """One usage record in cc_run's schema from a CLI stdout; the stream saved redacted under cc/runs/c14/."""
    events = []
    for line in stdout_text.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(events) if e.get("type") == "result"), {})
    usage = res.get("usage", {}) or {}
    tool_calls = [b.get("name") for e in events if e.get("type") == "assistant"
                  for b in (e.get("message", {}) or {}).get("content", []) or []
                  if isinstance(b, dict) and b.get("type") == "tool_use"]
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part=PART, arm=arm, task=task, rep=rep,
               model=init.get("model") or model, effort=None, cc_version=init.get("claude_code_version"),
               api_key_source=init.get("apiKeySource"), sandbox_enabled=init.get("sandbox_enabled"),
               permission_mode=init.get("permissionMode"), session_id=res.get("session_id") or init.get("session_id"),
               is_error=res.get("is_error", True), subtype=res.get("subtype"), timed_out=not res,
               num_turns=res.get("num_turns"), duration_ms=res.get("duration_ms"), wall_s=wall_s,
               total_cost_usd=res.get("total_cost_usd"), run_cost_usd=cc_run.run_cost(res) if res else None,
               input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
               cache_read=usage.get("cache_read_input_tokens"), cache_write=usage.get("cache_creation_input_tokens"),
               model_usage=res.get("modelUsage"), n_tool_calls=len(tool_calls), tool_calls=tool_calls,
               permission_denials=len(res.get("permission_denials") or []),
               subagents=(res.get("subagent_stats") or {}).get("spawned"), note=note)
    rec.update(extra or {})
    if rec["api_key_source"] not in (None, "none"):
        raise RuntimeError(f"run used an API key source ({rec['api_key_source']}); expected subscription login")
    d = cc_run.RUNS / PART / arm
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{task or 'run'}-r{rep}-{(rec['session_id'] or uuid.uuid4().hex)[:8]}"
    (d / f"{stem}.jsonl").write_text(scrub(cc_run.redact_jsonl(stdout_text)))
    rec["transcript"] = str(d / f"{stem}.jsonl")
    with open(cc_run.USAGE, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec
