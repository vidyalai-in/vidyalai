"""Part 15 lab: opencode and Claude Code on a local model (Ollama), plus a Claude Code + Haiku reference.

Arms (same 14 Agentic AI Part 8 tasks, same prompt as Part 1, same Python environment):
  oc-local   opencode 2.2.5 `run --standalone --auto`, model ollama/ornith:9b, inside bwrap (no network
             except a socat bridge to the local model; /home hidden; a fresh isolated HOME per run).
  cc-local   Claude Code 2.1.346 `claude -p`, same local model through Ollama's Anthropic-compatible API,
             a dummy bearer token, an empty config dir with no login; Claude Code's own sandbox on.
  cc-haiku   Claude Code 2.1.346 + claude-haiku-5-5 through cc_run.run (subscription login), reference.

The local arms talk to Ollama through c15_proxy.py, which logs every request (tag, path, model, tokens,
and whether the credential was the dummy). opencode never sees an Anthropic key, login or provider: its
config denies every provider except `ollama`, and its sandbox has no route to the internet.

Usage:
    python c15_opencode.py run ARM TASK [REP]      # one run, graded
    python c15_opencode.py batch ARM REPS          # the 14-task set, sequential (local) or 2 at a time (haiku)
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
import cc_run  # noqa: E402

C15 = cc_run.ROOT / "c15"
W = cc_run.WORK_ROOT / "c15"                       # /tmp/cc-lab-<uid>/c15: binary, homes, socket
OC_BIN_DIR = W / "bin"                             # copy of the opencode 2.2.5 binary
SOCK_DIR = W / "sock"                              # c15_proxy.py's Unix socket, bound into bwrap
TAG_FILE = W / "tag"                               # current run's tag, read by the proxy
VENV = cc_run.WORK_ROOT / "venv-c15"               # pytest + test deps (outside /home)
RESULTS = C15 / "results.jsonl"
RUNS = C15 / "runs"
MODEL = os.environ.get("C15_MODEL", "ornith:9b")
CTX = int(os.environ.get("C15_CTX", "65536"))
PROXY_TCP = "127.0.0.1:11436"
DUMMY = "local-dummy"
TIMEOUT = 1200
_lock = threading.Lock()

# Chosen before any local run: every other task of the 28, in sorted order (covers all 9 repositories).
TASKS = ["cachetools-rr-empty", "humanize-fractional", "humanize-years", "marshmallow-partial-datakey",
         "marshmallow-url-fragment", "mistune-empty-ref", "parse-meridiem", "parse-time-tz",
         "semver-next-build", "sqlparse-ctas-as", "sqlparse-real-name", "sqlparse-typed-literal",
         "tomlkit-esc", "toolz-accumulate"]
PILOT = ["parse-month-case", "humanize-intcomma"]   # pilot tasks, outside the 14-task set

# Part 1's prompt (c01_trace.PROMPT), unchanged.
PROMPT = """A user has filed the issue below against this repository ({repo}). Find the cause in the \
library's source code and fix it there, with the smallest change that resolves the issue without breaking \
other behaviour. Hidden tests will check your fix, and any changes you make to existing test files are \
discarded before they run. Do not ask questions: nobody will answer. When you are done, reply with a two- \
or three-sentence summary of the cause and the fix.

The existing tests live under {tests}; pytest is installed.

<issue>
{issue}
</issue>"""

OC_CONFIG = {
    "$schema": "https://opencode.ai/config.json",
    "model": f"ollama/{MODEL}",
    "update": "disable",
    "providers": {"ollama": {"settings": {"baseURL": "http://127.0.0.1:11434/v1", "apiKey": DUMMY}}},
    "policies": [
        {"action": "provider.use", "resource": "*", "effect": "deny"},
        {"action": "provider.use", "resource": "ollama", "effect": "allow"},
    ],
    "permissions": [{"action": "webfetch", "resource": "*", "effect": "deny"},
                    {"action": "websearch", "resource": "*", "effect": "deny"}],
}


def task_by_id(tid):
    return next(t for t in cc_run.load_tasks() if t["id"] == tid)


def prompt_for(task):
    return PROMPT.format(repo=task["repo"], tests=task["tests_prefix"], issue=task["issue"].strip())


def pythonpath(wd):
    return str(wd / "src") if (wd / "src").is_dir() else str(wd)


def workdir(task):
    wd = cc_run.task_workdir(task["id"])
    for k, v in (("user.name", "lab"), ("user.email", "lab@example.invalid")):
        subprocess.run(["git", "-C", str(wd), "config", k, v], check=True)
    return wd


def proxy_usage(tag):
    """Requests, tokens and credentials the proxy logged for one run tag."""
    log = C15 / "logs" / "proxy.jsonl"
    rows = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    rows = [r for r in rows if r.get("tag") == tag]
    gen = [r for r in rows if r["method"] == "POST"]
    inp = sum(r["usage"].get("input_tokens", 0) or r["usage"].get("prompt_tokens", 0) for r in gen)
    out = sum(r["usage"].get("output_tokens", 0) or r["usage"].get("completion_tokens", 0) for r in gen)
    creds = sorted({f"{k}={v}" for r in rows for k, v in r["creds"].items()} | ({"none"} if any(
        not r["creds"] for r in rows) else set()))
    return dict(requests=len(rows), model_requests=len(gen), prompt_tokens=inp, output_tokens=out,
                creds_seen=creds, paths=sorted({r["path"].split("?")[0] for r in rows}),
                models_seen=sorted({r["model"] for r in gen if r.get("model")}))


def diffstat(wd):
    return subprocess.run(["git", "-C", str(wd), "diff", "--stat"], capture_output=True, text=True).stdout[-2000:]


# ---------------------------------------------------------------- opencode in bwrap
def bwrap_cmd(wd, home, inner_env, argv):
    cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session",
           "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
           "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/sbin", "/sbin", "--ro-bind", "/etc", "/etc",
           "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/home", "--tmpfs", "/run",
           "--tmpfs", "/mnt", "--tmpfs", "/root",
           "--ro-bind", str(OC_BIN_DIR), "/opt/oc", "--ro-bind", str(VENV), str(VENV),
           "--bind", str(home), str(home), "--bind", str(wd), str(wd), "--bind", str(SOCK_DIR), "/sock",
           "--chdir", str(wd), "--clearenv"]
    for k, v in inner_env.items():
        cmd += ["--setenv", k, v]
    bridge = ("socat TCP-LISTEN:11434,bind=127.0.0.1,fork,reuseaddr UNIX-CONNECT:/sock/ollama.sock & "
              "for i in $(seq 50); do (exec 3<>/dev/tcp/127.0.0.1/11434) 2>/dev/null && break; sleep 0.1; done; "
              'exec "$@"')
    return cmd + ["/bin/bash", "-c", bridge, "bridge"] + argv


def oc_env(wd, home):
    return {"PATH": f"{VENV}/bin:/usr/bin:/bin", "VIRTUAL_ENV": str(VENV), "PYTHONPATH": pythonpath(wd),
            "HOME": str(home), "XDG_CONFIG_HOME": f"{home}/.config", "XDG_DATA_HOME": f"{home}/.local/share",
            "XDG_STATE_HOME": f"{home}/.local/state", "XDG_CACHE_HOME": f"{home}/.cache",
            "TERM": "dumb", "LANG": "C.UTF-8"}


def new_oc_home(name):
    home = W / "homes" / f"{name}-{uuid.uuid4().hex[:8]}"
    (home / ".config" / "opencode").mkdir(parents=True)
    (home / ".config" / "opencode" / "opencode.json").write_text(json.dumps(OC_CONFIG, indent=1))
    # opencode downloads ripgrep on first use; the sandbox has no network, so seed the same release
    # (ripgrep 15.1.0 musl, sha256-checked) where it would put it.
    (home / ".cache" / "opencode" / "bin").mkdir(parents=True)
    shutil.copy2(W / "rg" / "rg", home / ".cache" / "opencode" / "bin" / "rg")
    with open(C15 / "created_paths.txt", "a") as f:
        f.write(f"{home}\n")
    return home


def run_oc(task, rep=0, arm="oc-local", note=""):
    wd = workdir(task)
    home = new_oc_home(f"{task['id']}-r{rep}")
    tag = f"{arm}:{task['id']}:r{rep}:{uuid.uuid4().hex[:6]}"
    TAG_FILE.write_text(tag)
    argv = ["/opt/oc/opencode", "run", "--standalone", "--format", "json", "--auto",
            "--log-level", "debug", "--model", f"ollama/{MODEL}", prompt_for(task)]
    cmd = bwrap_cmd(wd, home, oc_env(wd, home), argv)
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, err = p.communicate(timeout=TIMEOUT)
        timed_out = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, 9)
        out, err = p.communicate()
        timed_out = True
    wall = time.time() - t0
    TAG_FILE.write_text("")
    d = RUNS / arm
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{task['id']}-r{rep}-{tag[-6:]}"
    (d / f"{stem}.jsonl").write_text(cc_run.redact_jsonl(out))
    (d / f"{stem}.err").write_text(cc_run.EMAIL.sub("<email>", err))
    logs = home / ".local" / "share" / "opencode" / "log"
    if logs.is_dir():
        shutil.copytree(logs, d / f"{stem}.oclog", dirs_exist_ok=True)
    events = []
    for line in out.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part="c15", arm=arm, task=task["id"], rep=rep,
               model=MODEL, harness="opencode 2.2.5", wall_s=round(wall, 1), timed_out=timed_out,
               exit_code=p.returncode, n_events=len(events), transcript=str(d / f"{stem}.jsonl"),
               home=str(home), workdir=str(wd), tag=tag, note=note)
    rec.update(oc_summary(events))
    rec.update(proxy=proxy_usage(tag), diffstat=diffstat(wd))
    g = cc_run.grade_task(task["id"], wd)
    rec.update(grade=g, resolved=g["resolved"])
    save(rec)
    return rec


def oc_summary(events):
    """Tool calls, steps and token counts from opencode's --format json event stream."""
    tools, steps, tok = [], 0, {}
    for e in events:
        s = json.dumps(e)
        t = e.get("type", "")
        part = e.get("part") or {}
        if t in ("tool_use", "tool") or part.get("type") == "tool":
            tools.append(part.get("tool") or e.get("tool") or e.get("name"))
        if t in ("step_finish", "step-finish") or part.get("type") == "step-finish":
            steps += 1
            for k, v in (part.get("tokens") or e.get("tokens") or {}).items():
                if isinstance(v, (int, float)):
                    tok[k] = tok.get(k, 0) + v
        del s
    return dict(oc_tools=tools, oc_steps=steps, oc_tokens=tok, event_types=sorted({e.get("type", "?") for e in events}))


# ---------------------------------------------------------------- Claude Code on the local model
def run_cc_local(task, rep=0, arm="cc-local", note=""):
    wd = workdir(task)
    base = W / "cc-local" / f"{task['id']}-r{rep}-{uuid.uuid4().hex[:8]}"
    cfg, home = base / "config", base / "home"
    cfg.mkdir(parents=True)
    home.mkdir(parents=True)
    with open(C15 / "created_paths.txt", "a") as f:
        f.write(f"{base}\n")
    (cfg / "settings.json").write_text(json.dumps({"syncClaudeAiSkills": False, "syncClaudeAiPlugins": False}))
    tag = f"{arm}:{task['id']}:r{rep}:{uuid.uuid4().hex[:6]}"
    TAG_FILE.write_text(tag)
    s = json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home())))
    s["permissions"]["allow"] = ["Bash"]
    s["env"] = {"C15_RUN_ID": uuid.uuid4().hex[:12]}
    env = {"PATH": f"{VENV}/bin:/usr/bin:/bin", "VIRTUAL_ENV": str(VENV), "PYTHONPATH": pythonpath(wd),
           "HOME": str(home), "LANG": "C.UTF-8", "TERM": "dumb",
           "CLAUDE_CONFIG_DIR": str(cfg), "ANTHROPIC_BASE_URL": f"http://{PROXY_TCP}",
           "ANTHROPIC_AUTH_TOKEN": DUMMY, "ANTHROPIC_DEFAULT_HAIKU_MODEL": MODEL,
           "ANTHROPIC_DEFAULT_SONNET_MODEL": MODEL, "ANTHROPIC_DEFAULT_OPUS_MODEL": MODEL,
           "CLAUDE_CODE_MAX_CONTEXT_TOKENS": str(CTX),
           "CLAUDE_CODE_MAX_OUTPUT_TOKENS": os.environ.get("C15_MAX_OUT", "16384"), "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
           "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    claude = str(Path.home() / ".local/share/claude/versions/2.1.346")
    cmd = [claude, "-p", prompt_for(task), "--output-format", "stream-json", "--verbose", "--model", MODEL,
           "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
           "--permission-mode", "acceptEdits", "--settings", json.dumps(s)]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=wd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           timeout=TIMEOUT)
        out, err, timed_out = p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = e.stderr.decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
        timed_out = True
    wall = time.time() - t0
    TAG_FILE.write_text("")
    events = []
    for line in out.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(events) if e.get("type") == "result"), {})
    usage = res.get("usage", {})
    tools = [b.get("name") for e in events if e.get("type") == "assistant"
             for b in e.get("message", {}).get("content", []) if isinstance(b, dict) and b.get("type") == "tool_use"]
    d = RUNS / arm
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{task['id']}-r{rep}-{tag[-6:]}"
    (d / f"{stem}.jsonl").write_text(cc_run.redact_jsonl(out))
    (d / f"{stem}.err").write_text(cc_run.EMAIL.sub("<email>", err))
    rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part="c15", arm=arm, task=task["id"], rep=rep,
               model=MODEL, harness="claude-code " + str(init.get("claude_code_version")),
               api_key_source=init.get("apiKeySource"), sandbox_enabled=init.get("sandbox_enabled"),
               init_model=init.get("model"), subtype=res.get("subtype"), is_error=res.get("is_error", True),
               num_turns=res.get("num_turns"), duration_ms=res.get("duration_ms"), wall_s=round(wall, 1),
               timed_out=timed_out, total_cost_usd=res.get("total_cost_usd"),
               input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
               cache_read=usage.get("cache_read_input_tokens"), cache_write=usage.get("cache_creation_input_tokens"),
               tool_calls=tools, n_tool_calls=len(tools), result_text=(res.get("result") or "")[:1500],
               transcript=str(d / f"{stem}.jsonl"), workdir=str(wd), tag=tag, note=note)
    rec.update(proxy=proxy_usage(tag), diffstat=diffstat(wd))
    g = cc_run.grade_task(task["id"], wd)
    rec.update(grade=g, resolved=g["resolved"])
    save(rec)
    return rec


# ---------------------------------------------------------------- Claude Code + Haiku reference (subscription)
def run_cc_haiku(task, rep=0, arm="cc-haiku", note=""):
    wd = workdir(task)
    s = {"permissions": {"allow": ["Bash"]}, "env": {"C15_RUN_ID": uuid.uuid4().hex[:12]}}
    env = {"PATH": f"{VENV}/bin:" + os.environ.get("PATH", "/usr/bin:/bin"), "VIRTUAL_ENV": str(VENV),
           "PYTHONPATH": pythonpath(wd)}
    rec = cc_run.run(prompt_for(task), wd, part="c15", arm=arm, model="claude-haiku-5-5", task=task["id"],
                     rep=rep, settings=s, env_extra=env, note=note)
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning"):
        raise RuntimeError(f"sandbox not enabled: {rec.get('sandbox_enabled')}")
    rec.update(harness="claude-code " + str(rec.get("cc_version")), diffstat=diffstat(wd), workdir=str(wd))
    g = cc_run.grade_task(task["id"], wd)
    rec.update(grade=g, resolved=g["resolved"])
    save(rec)
    return rec


RUNNERS = {"oc-local": run_oc, "cc-local": run_cc_local, "cc-haiku": run_cc_haiku}


def save(rec):
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps(rec) + "\n")
    with open(C15 / "created_paths.txt", "a") as f:
        f.write(f"{rec['workdir']}\n")


def done_keys():
    if not RESULTS.exists():
        return set()
    return {(r["arm"], r["task"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())
            if not r.get("note", "").startswith("pilot")}


def show(rec):
    print(f"{rec['arm']:9s} {rec['task']:28s} r{rec['rep']} resolved={rec['resolved']} wall={rec['wall_s']}s "
          f"turns={rec.get('num_turns', rec.get('oc_steps'))} proxy={rec.get('proxy', {}).get('model_requests')} "
          f"to={rec.get('timed_out')} {rec['grade']}", flush=True)


def batch(arm, reps, tasks=TASKS):
    done = done_keys()
    jobs = [(t, r) for r in range(reps) for t in tasks if (arm, t, r) not in done]
    print(f"{arm}: {len(jobs)} runs to do", flush=True)
    workers = 2 if arm == "cc-haiku" else 1

    def one(job):
        t, r = job
        try:
            show(RUNNERS[arm](task_by_id(t), rep=r))
        except Exception as e:
            print(f"{arm} {t} r{r} ERROR {e!r}", flush=True)
            if "sandbox" in str(e) or "cap" in str(e):
                raise

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    C15.mkdir(parents=True, exist_ok=True)
    (C15 / "logs").mkdir(exist_ok=True)
    W.mkdir(parents=True, exist_ok=True)
    SOCK_DIR.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "run":
        arm, tid = sys.argv[2], sys.argv[3]
        rep = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        r = RUNNERS[arm](task_by_id(tid), rep=rep, note="pilot" if tid in PILOT else "")
        show(r)
        print(json.dumps({k: r.get(k) for k in ("proxy", "oc_steps", "oc_tokens", "oc_tools", "event_types",
                                                 "api_key_source", "sandbox_enabled", "subtype", "num_turns",
                                                 "input_tokens", "output_tokens", "tool_calls", "transcript",
                                                 "diffstat")}, indent=1, default=str))
    elif sys.argv[1] == "batch":
        batch(sys.argv[2], int(sys.argv[3]))
    elif sys.argv[1] == "interleave":
        # local arms one task at a time, alternating which harness goes first, so load from other work on
        # the machine falls on both arms alike
        rep = int(sys.argv[2])
        for i, t in enumerate(TASKS):
            order = ["oc-local", "cc-local"] if (i + rep) % 2 == 0 else ["cc-local", "oc-local"]
            for arm in order:
                if (arm, t, rep) in done_keys():
                    continue
                try:
                    show(RUNNERS[arm](task_by_id(t), rep=rep))
                except Exception as e:
                    print(f"{arm} {t} r{rep} ERROR {e!r}", flush=True)
