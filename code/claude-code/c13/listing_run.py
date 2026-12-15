"""Run the article's listings/agent.py (with tools.py) once on a hard task, to check the code runs as shown.

The listing itself sets no sandbox, so the lab puts its sandbox settings in the work dir's .claude/settings.json
(loaded because the listing uses setting_sources=["project"]) and checks for a bwrap process under the run.
Logs one usage record (arm "listing") to cc_run.USAGE.
"""
import json, shutil, subprocess, sys, time, threading, os
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lab'))
import c13_sdk as c  # strips CLAUDE*/ANTHROPIC* from os.environ
import cc_run, hard_tasks as ht

task = ht.load_tasks([sys.argv[1]])[0]
cc_run.check_cap("c13", "claude-haiku-5-5")
wd = c.new_wd(task["id"])
(wd / ".claude").mkdir(exist_ok=True)
(wd / ".claude" / "settings.json").write_text(json.dumps(c.settings()))
env = cc_run.clean_env(ht.dev_env(wd))
mods = wd.parent / f"{wd.name}-mods"
mods.mkdir()
for f in ("agent.py", "tools.py"):
    shutil.copy(c.OUT / "listings" / f, mods / f)
env["PYTHONPATH"] = f"{wd}:{mods}"
seen = {"bwrap": False}
def watch(p):
    while p.poll() is None:
        out = subprocess.run(["ps", "-o", "pid=,ppid=,comm=", "-u", str(os.getuid())], capture_output=True, text=True).stdout
        kids = {}
        for line in out.splitlines():
            pid, ppid, comm = line.split(None, 2)
            kids.setdefault(ppid, []).append((pid, comm))
        stack = [str(p.pid)]
        while stack:
            for pid, comm in kids.get(stack.pop(), []):
                if comm.startswith("bwrap"):
                    seen["bwrap"] = True
                stack.append(pid)
        time.sleep(0.5)
t0 = time.time()
p = subprocess.Popen([str(c.OUT / "venv/bin/python"), str(mods / "agent.py"), ht.prompt_for(task)], cwd=wd, env=env,
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
th = threading.Thread(target=watch, args=(p,)); th.start()
out, err = p.communicate(timeout=1200)
th.join()
wall = time.time() - t0
last = [l for l in out.splitlines() if l.startswith(("success", "error_"))]
sub, turns, cost = (last[-1].split()[:3] if last else (None, None, None))
diff = c.diff(wd)
shutil.rmtree(wd / ".claude", ignore_errors=True)
g = ht.grade(task, wd)
rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), part="c13", arm="listing", task=task["id"], rep=0,
           model="claude-haiku-5-5", effort=None, cc_version="2.1.346", api_key_source=None,
           sandbox_enabled=None, permission_mode="acceptEdits", session_id=None, is_error=sub != "success",
           subtype=sub, timed_out=False, num_turns=int(turns) if turns else None, duration_ms=None,
           wall_s=round(wall, 1), total_cost_usd=float(cost) if cost else None,
           run_cost_usd=float(cost) if cost else None, input_tokens=None, output_tokens=None, cache_read=None,
           cache_write=None, model_usage=None, n_tool_calls=None, tool_calls=None, permission_denials=None,
           subagents=None, note=f"article listing agent.py; bwrap seen under run: {seen['bwrap']}")
with open(cc_run.USAGE, "a") as f:
    f.write(json.dumps(rec) + "\n")
res = dict(task=task["id"], resolved=g["resolved"], grade=g, bwrap_seen=seen["bwrap"], wall_s=round(wall, 1),
           stdout_tail=c.redact("\n".join(out.splitlines()[-40:])), stderr_tail=c.redact(err[-1500:]), diffstat=len(diff))
(c.OUT / "listing_run.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1)[:4000])
