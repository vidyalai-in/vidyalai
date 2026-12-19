"""Run the printed verify.sh on every frozen patch, in a box without network or a view of /home. -> s07/verify_all.json

Each patch becomes a branch on top of the base app. Says how often each rule of the script would have stopped these runs.
"""
import collections
import json
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run

OUT, HERE = L.SDLC / "s07", Path(__file__).parent


def one(p):
    top = Path(tempfile.mkdtemp(prefix="s07-ver-"))
    try:
        w = top / "w"
        shutil.copytree(L.APP, w, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        (w / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n")
        shutil.copy(HERE / "s07_verify.sh", w / "verify.sh")
        g = ["git", "-c", "user.name=lab", "-c", "user.email=lab@example.invalid"]
        for c in (["init", "-qb", "main"], ["add", "-A"], ["commit", "-qm", "base"], ["checkout", "-qb", "change"]):
            subprocess.run(g + c, cwd=w, check=True)
        subprocess.run(["git", "apply", "--whitespace=nowarn", "--exclude=changes/*", "-"], cwd=w, input=p.read_text(), text=True, check=True)
        v = cc_run.VENV
        r = subprocess.run(["nice", "-n", "19", "bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                            "--symlink", "usr/bin", "/bin", "--ro-bind", "/etc/alternatives", "/etc/alternatives", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--ro-bind", str(v), str(v),
                            "--bind", str(w), "/work", "--chdir", "/work", "--unshare-all", "--die-with-parent", "--clearenv",
                            "--setenv", "PATH", f"{v}/bin:/usr/bin:/bin", "--setenv", "HOME", "/tmp", "bash", "verify.sh", "main"],
                           capture_output=True, text=True, timeout=180)
        out = r.stdout + r.stderr
        return dict(part=p.parent.name, patch=p.name, exit=r.returncode, not_done=[x for x in out.splitlines() if x.startswith("NOT DONE")], tail=out[-400:])
    finally:
        shutil.rmtree(top)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(one, sorted((OUT / "patches").glob("*/*.diff"))))
    (OUT / "verify_all.json").write_text(json.dumps(rows, indent=1))
    print(len(rows), "patches; exit codes", collections.Counter(r["exit"] for r in rows))
    print(collections.Counter(x.split(":")[1][:45] for r in rows for x in r["not_done"]))
    for r in rows:
        if r["exit"]:
            print(r["part"], r["patch"], r["not_done"] or r["tail"])
