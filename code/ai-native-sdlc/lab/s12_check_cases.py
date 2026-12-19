"""Builds every case's repository and runs the app's own tests at every deploy. Prints what fails."""
import os, shutil, subprocess, tempfile
from pathlib import Path
import s12_cases as C, s12_world as W
py = f"/tmp/cc-lab-{os.getuid()}/venv/bin/python"
for case in C.CASES:
    d = Path(tempfile.mkdtemp(prefix="s12-chk-", dir="/dev/shm"))
    try:
        _, versions = W.build(case, d)
        for live, code, info in versions:
            p = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=code, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            if p.returncode:
                print(case, info and info["title"], *[l for l in p.stdout.splitlines() if l.startswith(("FAILED", "ERROR", "E  "))][:4], sep="\n   ")
        print(case, "done", flush=True)
    finally:
        shutil.rmtree(d)
