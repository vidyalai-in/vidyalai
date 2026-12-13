"""Re-run the static convention checks on saved work dirs (functional grades are kept) and count memory-file edits."""
import os
import json, shutil, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c03_memory as m
src = sys.argv[1]
shutil.copy(src, src + ".orig") if not __import__("os").path.exists(src + ".orig") else None
rows = [json.loads(l) for l in open(src + ".orig")]
with open(src, "w") as f:
    for r in rows:
        wd = r["workdir"]
        r["grade"]["conv"] = m.check_conventions(r["task"], wd, r["base"])
        mem = subprocess.run(["git", "-C", wd, "diff", "--cached", "--numstat", r["base"], "--", "CLAUDE.md", "AGENTS.md"],
                             capture_output=True, text=True).stdout.split()
        r["memory_file_lines_added"] = int(mem[0]) if mem else 0
        f.write(json.dumps(r) + "\n")
print("regraded", len(rows))
