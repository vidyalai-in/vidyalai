"""Start worker.py inside bubblewrap with no network, a read-only view of /usr, the venv, the damaged
copy (/model) and the dev split (/data), one writable work dir (/work), and systemd limits
(1.5 GB memory, no swap, 4 CPUs). The original weights, the HF cache, the test split and the damage
records are never bound in. Written for AI Frontiers Part 9 by the AI writing agent."""
import os
import json
import subprocess
from pathlib import Path

N09 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n09"))
VENV = os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/.venv")


def bwrap_argv(inst, work):
    return ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--setenv", "PATH", f"{VENV}/bin:/usr/bin:/bin", "--setenv", "HOME", "/work",
            "--setenv", "HF_HUB_OFFLINE", "1", "--setenv", "TRANSFORMERS_OFFLINE", "1",
            "--setenv", "HF_HOME", "/work/.hf", "--setenv", "OMP_NUM_THREADS", "4",
            "--setenv", "PYTHONDONTWRITEBYTECODE", "1", "--setenv", "USER", "sandbox",
            "--setenv", "LOGNAME", "sandbox", "--setenv", "TORCHINDUCTOR_CACHE_DIR", "/tmp/inductor",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            "--ro-bind", VENV, VENV,
            "--ro-bind", str(N09 / "damaged" / inst), "/model",
            "--ro-bind", str(N09 / "damaged" / "dev.json"), "/data/dev.json",
            "--ro-bind", str(N09 / "worker.py"), "/opt/worker.py",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--bind", str(work), "/work", "--chdir", "/work",
            f"{VENV}/bin/python", "-I", "/opt/worker.py"]


class Session:
    def __init__(self, inst, work):
        self.inst, self.work = inst, Path(work)
        self.work.mkdir(parents=True, exist_ok=True)
        self.start()

    def start(self):
        argv = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=1500M", "-p", "MemorySwapMax=0",
                "-p", "CPUQuota=400%", *bwrap_argv(self.inst, self.work)]
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1)
        line = self.p.stdout.readline()
        if not line or not json.loads(line).get("ready"):
            raise RuntimeError("worker failed to start")

    def call(self, req):
        """Returns the worker's reply, or a crash notice (then restarts the worker from the damaged copy)."""
        try:
            self.p.stdin.write(json.dumps(req) + "\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
        except BrokenPipeError:
            line = ""
        if not line:
            self.p.wait()
            code = self.p.returncode
            self.start()
            return {"out": "", "err": f"The Python process was killed (exit {code}; most likely the 1.5 GB "
                    "memory limit). It has been restarted: all variables are gone and the model is back to "
                    "the damaged copy as loaded at the start.", "crashed": True, "helpers_redefined": []}
        return json.loads(line)

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=30)
        except Exception:
            self.p.kill()
