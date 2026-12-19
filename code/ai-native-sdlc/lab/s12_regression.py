"""Does the regression test from the article fail on the faulty version, and pass before and without the change?"""
import os, shutil, subprocess, tempfile
from pathlib import Path
import s12_world as W
py = f"/tmp/cc-lab-{os.getuid()}/venv/bin/python"
d = Path(tempfile.mkdtemp(prefix="s12-reg-", dir="/dev/shm"))
try:
    _, versions = W.build("c04", d)
    for live, code, info in versions:
        shutil.copy(W.S12 / "template/test_incidents.py", code / "tests")
        p = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_incidents.py"], cwd=code, capture_output=True, text=True)
        print(info and (info["title"], info["fault"]), p.stdout.strip().splitlines()[-1])
finally:
    shutil.rmtree(d)
