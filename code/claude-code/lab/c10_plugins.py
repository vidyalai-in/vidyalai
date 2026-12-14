"""Part 10 (plugins): package Parts 6-8 as one plugin, check each component loads and fires, and
measure what each component adds to the first request of a session.

The plugin `repo-hygiene` (c10/marketplace/plugins/repo-hygiene) bundles Part 6's release-checklist
skill, Part 7's reviewer agent, Part 8's dangerous-command guard (PreToolUse) and a format-and-test Stop
hook, and a one-tool changelog MCP server written for this part. It is listed in a local marketplace
(c10/marketplace). Variants with one component each are built under c10/variants/.

Every run goes through cc_run.run() (headless, subscription login, isolated config, sandbox on). The
work dir is a fresh copy of Part 6's shopbill repo. Plugins load with --plugin-dir, or, for the install
demo, from a separate config dir (c10/cfg, a copy of the lab's clean config) where the plugin was
installed with `claude plugin install`; the shared lab config is never touched.

Written for this article by the AI writing agent.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
import cc_run  # noqa: E402

PART = "c10"
C10 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c10"))
MARKET = C10 / "marketplace"
PLUGIN = MARKET / "plugins" / "repo-hygiene"
VARIANTS = C10 / "variants"
RESULTS = C10 / "results"
CFG = C10 / "cfg"
REPO = C10 / "repo"     # Part 6's shopbill repo, formatted with `ruff format` so the Stop hook's check starts clean
RUFF_BIN = cc_run.WORK_ROOT / "c10-bin"   # holds only a `ruff` symlink, appended to PATH
WORKDIRS = C10 / "workdirs.txt"                                  # every work dir this part created
HOOKLOG_DIR = cc_run.WORK_ROOT / "c10-hooklogs"

COMPONENTS = {
    "skill": ["skills"],
    "agent": ["agents"],
    "hooks": ["hooks"],
    "mcp": [".mcp.json", "server"],
}


def variant(name, parts):
    """A copy of repo-hygiene holding only `parts` (keys of COMPONENTS). Same plugin name."""
    d = VARIANTS / name
    if d.exists():
        return d
    (d / ".claude-plugin").mkdir(parents=True)
    shutil.copy(PLUGIN / ".claude-plugin" / "plugin.json", d / ".claude-plugin" / "plugin.json")
    for p in parts:
        for rel in COMPONENTS[p]:
            src = PLUGIN / rel
            (shutil.copytree if src.is_dir() else shutil.copy)(src, d / rel)
    return d


def _sandbox_deny():
    s = json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home())))
    return list(s["permissions"]["deny"])


def settings(extra=None):
    """Allow Bash (commands still run inside the sandbox) and a unique env entry per run."""
    s = {"permissions": {"allow": ["Bash"]}, "env": {"C10_RUN_ID": uuid.uuid4().hex[:12]}}
    for k, v in (extra or {}).items():
        s[k] = {**s.get(k, {}), **v} if isinstance(v, dict) else v
    return s


def git(wd, *args):
    return subprocess.run(["git", "-C", str(wd), *args], capture_output=True, text=True).stdout


def workdir(tag, src=REPO, setup=None):
    wd = cc_run.new_workdir(f"c10-{tag}", src)
    git(wd, "config", "user.name", "lab")
    git(wd, "config", "user.email", "lab@example.invalid")
    if setup:
        setup(wd)
        git(wd, "add", "-A")
        git(wd, "commit", "-qm", "setup")
    with open(WORKDIRS, "a") as f:
        f.write(str(wd) + "\n")
    return wd


# --------------------------------------------------------------------------- transcript parsing

def events(transcript):
    out = []
    for line in Path(transcript).read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def requests(evs):
    """Main-thread model requests in order, one per message id: (usage, content blocks)."""
    reqs, seen = [], {}
    for e in evs:
        if e.get("type") != "assistant" or e.get("parent_tool_use_id"):
            continue
        m = e["message"]
        mid = m.get("id")
        if mid in seen:
            reqs[seen[mid]][1].extend(m.get("content", []))
            continue
        seen[mid] = len(reqs)
        reqs.append((m.get("usage", {}), list(m.get("content", []))))
    return reqs


def prompt_tokens(u):
    return (u.get("input_tokens", 0) or 0) + (u.get("cache_read_input_tokens", 0) or 0) \
        + (u.get("cache_creation_input_tokens", 0) or 0)


def parse(transcript):
    evs = events(transcript)
    init = next((e for e in evs if e.get("type") == "system" and e.get("subtype") == "init"), {})
    reqs = requests(evs)
    tool_uses = [b for e in evs if e.get("type") == "assistant" and not e.get("parent_tool_use_id")
                 for b in e["message"].get("content", []) if isinstance(b, dict) and b.get("type") == "tool_use"]
    results = [b for e in evs if e.get("type") == "user"
               for b in (e.get("message", {}).get("content") or []) if isinstance(b, dict) and b.get("type") == "tool_result"]
    texts = json.dumps([e for e in evs if e.get("type") in ("user", "system") and e.get("subtype") != "init"])
    out = dict(
        init_skills=[s for s in init.get("skills", []) if ":" in s or "release" in s],
        init_agents=[a for a in init.get("agents", []) if ":" in a or a == "reviewer"],
        init_mcp=init.get("mcp_servers"),
        init_plugins=[p.get("name") for p in init.get("plugins", []) if p.get("path") != "builtin"],
        init_plugin_entries=[p for p in init.get("plugins", []) if p.get("path") != "builtin"],
        init_tools_mcp=[t for t in init.get("tools", []) if t.startswith("mcp__")],
        n_init_tools=len(init.get("tools", [])),
        n_requests=len(reqs),
        tool_names=[b.get("name") for b in tool_uses],
        skill_calls=[b.get("input", {}).get("skill") or b.get("input", {}).get("command") for b in tool_uses if b.get("name") == "Skill"],
        agent_calls=[b.get("input", {}).get("subagent_type") for b in tool_uses if b.get("name") in ("Agent", "Task")],
        mcp_calls=[b.get("name") for b in tool_uses if b.get("name", "").startswith("mcp__")],
        bash=[b.get("input", {}).get("command", "") for b in tool_uses if b.get("name") == "Bash"],
        guard_denials=sum("repo-hygiene guard hook" in json.dumps(r.get("content")) for r in results),
        stop_feedback=texts.count("repo-hygiene checks failed"),
    )
    if reqs:
        u = reqs[0][0]
        out["first_request"] = prompt_tokens(u)
        out["first_request_usage"] = {k: u.get(k) for k in ("input_tokens", "cache_read_input_tokens",
                                                            "cache_creation_input_tokens", "output_tokens")}
    return out


def hook_log(path):
    p = Path(path)
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


# --------------------------------------------------------------------------- runs

SHIM = C10 / "shim"            # a `claude` wrapper that drops --strict-mcp-config (see nonstrict below)
ALLOWED_MCP = {"plugin:repo-hygiene:changelog"}


def run(arm, prompt, tag, rep=0, plugin_dirs=(), wd=None, model="claude-haiku-5-5", extra_settings=None,
        env_extra=None, extra_args=(), max_turns=None, note="", setting_sources="project", setup=None,
        nonstrict=False, allowed_mcp=None):
    """nonstrict: the runner always passes --strict-mcp-config, which skips plugin MCP servers. For runs
    that need the plugin's server, put a shim first on PATH that drops that one flag, and turn off
    claude.ai connectors twice over (setting + env var); the init event is then checked so that no
    server other than the plugin's loaded."""
    wd = wd or workdir(f"{arm}-{tag}", setup=setup)
    path = f"{cc_run.VENV}/bin:" + os.environ.get("PATH", "/usr/bin:/bin") + f":{RUFF_BIN}"
    env_extra = {"PATH": path, **(env_extra or {})}
    if nonstrict:
        env_extra.update(ENABLE_CLAUDEAI_MCP_SERVERS="false", PATH=f"{SHIM}:{path}")
        extra_settings = {**(extra_settings or {}), "disableClaudeAiConnectors": True}
        # Without --strict-mcp-config a built-in `claude-code-remote` tool (list_events, which reads the
        # account's cloud sessions) also appears; deny it. cc_run merges `permissions` one level deep,
        # so the sandbox settings' deny rules are repeated here.
        perms = dict(extra_settings.get("permissions", {}))
        perms["deny"] = _sandbox_deny() + perms.get("deny", []) + ["mcp__claude-code-remote"]
        extra_settings["permissions"] = perms
    HOOKLOG_DIR.mkdir(parents=True, exist_ok=True)
    log = HOOKLOG_DIR / f"{arm}-{tag}-r{rep}-{uuid.uuid4().hex[:6]}.jsonl"
    env = {"HYGIENE_HOOK_LOG": str(log), **(env_extra or {})}
    args = [a for d in plugin_dirs for a in ("--plugin-dir", str(d))] + list(extra_args)
    rec = cc_run.run(prompt, wd, part=PART, arm=arm, model=model, task=tag, rep=rep,
                     settings=settings(extra_settings), env_extra=env, extra_args=args, max_turns=max_turns,
                     note=note, setting_sources=setting_sources)
    out = {k: rec.get(k) for k in ("ts", "arm", "task", "rep", "model", "cc_version", "sandbox_enabled",
                                   "sandbox_warning", "is_error", "subtype", "timed_out", "num_turns",
                                   "duration_ms", "wall_s", "total_cost_usd", "run_cost_usd", "input_tokens",
                                   "output_tokens", "cache_read", "cache_write", "permission_denials",
                                   "transcript", "n_tool_calls", "result_text")}
    out.update(prompt=prompt, workdir=str(wd), note=note, plugin_dirs=[str(d) for d in plugin_dirs])
    if rec.get("transcript"):
        out["parse"] = parse(rec["transcript"])
    out["hooks"] = hook_log(log)
    names = {m.get("name") for m in (out.get("parse", {}).get("init_mcp") or [])}
    out["unexpected_mcp"] = sorted(names - (allowed_mcp or ALLOWED_MCP))
    out["other_mcp_tools"] = [t for t in out.get("parse", {}).get("init_tools_mcp", [])
                              if not t.startswith("mcp__plugin_")]
    if out["unexpected_mcp"]:
        save(out, "unexpected.jsonl")
        raise RuntimeError(f"unexpected MCP servers loaded: {out['unexpected_mcp']}")
    return out


def save(rec, name="results.jsonl"):
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / name, "a") as f:
        f.write(json.dumps(rec) + "\n")


def loose_setup(wd):
    """The same components as plain project files: .claude/skills, .claude/agents, hooks in
    .claude/settings.json, and the MCP server in a project .mcp.json."""
    wd = Path(wd)
    shutil.copytree(PLUGIN / "skills", wd / ".claude" / "skills")
    shutil.copytree(PLUGIN / "agents", wd / ".claude" / "agents")
    shutil.copytree(PLUGIN / "hooks", wd / ".claude" / "hooks")
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
    txt = json.dumps(hooks).replace("${CLAUDE_PLUGIN_ROOT}/hooks", "$CLAUDE_PROJECT_DIR/.claude/hooks")
    (wd / ".claude" / "hooks" / "hooks.json").unlink()
    (wd / ".claude" / "settings.json").write_text(json.dumps(json.loads(txt), indent=2))
    (wd / ".mcp.json").write_text(json.dumps({"mcpServers": {"changelog": {
        "command": "python3", "args": [str(PLUGIN / "server" / "changelog_mcp.py")]}}}, indent=2))
