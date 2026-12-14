#!/usr/bin/env python3
"""Part 8 lab PostToolUse hook (matcher Edit|Write): run `ruff format` on the Python file Claude just edited.

Silent, like the docs' Prettier example: exit 0, no output. Logs one JSON line per call to --log.
Args: --log FILE --ruff PATH
"""
import argparse
import json
import os
import subprocess
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument("--log")
ap.add_argument("--ruff")
a = ap.parse_args()

t0 = time.time()
event = json.load(sys.stdin)
path = (event.get("tool_input") or {}).get("file_path", "")
proj = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
rec = dict(t=time.strftime("%H:%M:%S"), tool=event.get("tool_name"), file=os.path.relpath(path, proj) if path else "")
if path.endswith(".py") and os.path.exists(path):
    p = subprocess.run([a.ruff, "format", path], cwd=proj, capture_output=True, text=True)
    rec.update(rc=p.returncode, out=(p.stdout + p.stderr).strip()[:200], reformatted="1 file reformatted" in p.stdout)
rec["secs"] = round(time.time() - t0, 3)
rec["ns_net"] = os.readlink("/proc/self/ns/net")
rec["home_readable"] = os.access(os.path.expanduser("~"), os.R_OK)
with open(a.log, "a") as f:
    f.write(json.dumps(rec) + "\n")
sys.exit(0)
