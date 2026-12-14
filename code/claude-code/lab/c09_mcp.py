"""Part 9 lab helpers: MCP in Claude Code.

Every run goes through cc_run.run() (subscription login, isolated config, --strict-mcp-config, sandbox on).
MCP servers reach a run only through `--mcp-config <file>` written here, so nothing is installed into the
shared config dir. Tool search is switched with the ENABLE_TOOL_SEARCH environment variable (env_extra).
"""

import os
import hashlib
import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
import cc_run  # noqa: E402

PART = "c09"
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c09"))
PY = OUT / "venv" / "bin" / "python"
TOY = OUT / "toy_server.py"
CONFIGS = OUT / "configs"
sys.path.insert(0, str(OUT))
from catalog import CATALOG, FIVE, ORDER  # noqa: E402

CREATED = OUT / "created_workdirs.txt"   # every work dir this part created, for exact-path cleanup


def track(d):
    with open(CREATED, "a") as f:
        f.write(str(d) + "\n")
    return d


def new_workdir(name, src=None):
    return track(cc_run.new_workdir(f"c09-{name}", src))


def server_set(n):
    """0, 1, 5 or 15 toy servers."""
    return {0: [], 1: ["github"], 5: FIVE, 15: ORDER}[n]


def mcp_config(servers, extra=None):
    """Write an --mcp-config file for these toy servers (plus optional extra entries); return its path."""
    CONFIGS.mkdir(parents=True, exist_ok=True)
    cfg = {"mcpServers": {s: {"type": "stdio", "command": str(PY), "args": [str(TOY), s]} for s in servers}}
    cfg["mcpServers"].update(extra or {})
    text = json.dumps(cfg, indent=2, sort_keys=True)
    p = CONFIGS / f"n{len(cfg['mcpServers'])}-{hashlib.sha1(text.encode()).hexdigest()[:10]}.json"
    p.write_text(text)
    return p


def settings(servers, allow_bash=True, extra_allow=()):
    """Per-run settings: allow each server's MCP tools (acceptEdits would ask, and -p turns asks into denials),
    allow Bash (still sandboxed), and a unique env entry so each run's --settings JSON differs."""
    allow = [f"mcp__{s}__*" for s in servers] + list(extra_allow)
    if allow_bash:
        allow.append("Bash")
    return {"permissions": {"allow": allow}, "env": {"C09_RUN_ID": uuid.uuid4().hex[:12]}}


def run(prompt, workdir, arm, servers, tool_search=None, model="claude-haiku-5-5", task=None, rep=0,
        extra_mcp=None, extra_allow=(), extra_args=(), env=None, **kw):
    """tool_search: None = unset (the default), or a string for ENABLE_TOOL_SEARCH ("false", "auto", "auto:1")."""
    args = list(extra_args)
    if servers or extra_mcp:
        args = ["--mcp-config", str(mcp_config(servers, extra_mcp))] + args
    env_extra = dict(env or {})
    if tool_search is not None:
        env_extra["ENABLE_TOOL_SEARCH"] = tool_search
    names = list(servers) + list((extra_mcp or {}).keys())
    return cc_run.run(prompt, workdir, PART, arm, model=model, task=task, rep=rep,
                      settings=settings(names, extra_allow=extra_allow), extra_args=args,
                      env_extra=env_extra, **kw)


def events(rec):
    return [json.loads(l) for l in Path(rec["transcript"]).read_text().splitlines() if l.strip()]


def init_event(evs):
    return next((e for e in evs if e.get("type") == "system" and e.get("subtype") == "init"), {})


def api_calls(evs):
    """Usage of each API request, in order (assistant events of one message share an id; keep the first)."""
    seen, out = set(), []
    for e in evs:
        if e.get("type") == "assistant" and not e.get("parent_tool_use_id"):
            m = e.get("message", {})
            if m.get("id") in seen:
                continue
            seen.add(m.get("id"))
            out.append(m.get("usage", {}))
    return out


def tool_uses(evs):
    """(name, input) of every main-thread tool_use, in order."""
    return [(b.get("name"), b.get("input")) for e in evs if e.get("type") == "assistant"
            for b in e.get("message", {}).get("content", []) if isinstance(b, dict) and b.get("type") == "tool_use"]


def prompt_tokens(u):
    return (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)


# ---------------------------------------------------------------- tool-choice experiment

SHOP = OUT / "shop_repo"


def score(rec, task):
    """Score one tool-choice run. task: a TOOL_TASKS or NO_TOOL_TASKS tuple."""
    evs = events(rec)
    uses = tool_uses(evs)
    mcp = [(n, a) for n, a in uses if n and n.startswith("mcp__")]
    searches = [a for n, a in uses if n == "ToolSearch"]
    row = dict(task=task[0], arm=rec["arm"], rep=rec["rep"], model=rec["model"], subtype=rec["subtype"],
               turns=rec["num_turns"], wall_s=rec["wall_s"], cost=cc_run.cost_of(rec),
               input=rec["input_tokens"], cache_read=rec["cache_read"], cache_write=rec["cache_write"],
               output=rec["output_tokens"], n_tool_calls=len(uses), n_mcp=len(mcp), n_search=len(searches),
               searches=[s.get("query") if isinstance(s, dict) else s for s in searches],
               mcp_calls=[n for n, _ in mcp], tools=[n for n, _ in uses], transcript=rec["transcript"],
               permission_denials=rec["permission_denials"])
    if len(task) == 4:                       # needs one specific tool
        target = "mcp__" + task[2]
        def ok(a):
            s = json.dumps(a).lower()
            return all(str(v).lower() in s for v in task[3].values())
        row.update(kind="tool", target=target,
                   first_mcp=mcp[0][0] if mcp else None,
                   correct_first=bool(mcp) and mcp[0][0] == target and ok(mcp[0][1]),
                   target_called=any(n == target for n, _ in mcp),
                   target_ok=any(n == target and ok(a) for n, a in mcp),
                   wrong_calls=sum(1 for n, _ in mcp if n != target),
                   wrong_server_calls=sum(1 for n, _ in mcp if n.split("__")[1] != task[2].split("__")[0]),
                   same_server_extra=sum(1 for n, _ in mcp if n != target and n.split("__")[1] == task[2].split("__")[0]))
    else:                                    # needs no MCP tool
        ans = (rec.get("result_text") or "")
        row.update(kind="none", target=None, first_mcp=mcp[0][0] if mcp else None,
                   correct_first=not mcp, target_called=None,
                   target_ok=(not mcp) and task[2].lower() in ans.lower(),
                   answer_ok=task[2].lower() in ans.lower(), wrong_calls=len(mcp), wrong_server_calls=len(mcp),
                   same_server_extra=0)
    return row
