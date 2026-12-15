"""Grade every intermediate solution.py version: dev check.py verdict and hidden correctness.
Resumable; writes snapshots_graded.jsonl."""
import os
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import mleagent as M  # noqa: E402

ROOT = M.ROOT
OUT = ROOT / "snapshots_graded.jsonl"
STUB = (M.TASK / "solution.py").read_text()
done = set()
if OUT.exists():
    done = {(json.loads(l)["run_id"], json.loads(l)["i"]) for l in OUT.read_text().splitlines() if l.strip()}
rows = [json.loads(l) for l in (ROOT / "runs" / "summary.jsonl").read_text().splitlines() if l.strip()]
for s in rows:
    rid = s["run_id"]
    snaps = json.loads((ROOT / "runs" / f"{rid}.snapshots.json").read_text())
    for i, src in enumerate(snaps):
        if (rid, i) in done or src.strip() == STUB.strip() or not src.strip() or i == len(snaps) - 1:
            continue
        d = ROOT / "grade" / f"{rid}_snap{i}_dev"
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        for f in ("ref.py", "check.py"):
            shutil.copy(M.TASK / f, d / f)
        (d / "solution.py").write_text(src)
        shutil.copytree(M.TEMPLATE_CACHE, d / ".triton")
        rc, out, held, _ = M.sandbox_run(d, "python check.py", timeout=120, tag=f"snapdev {rid} {i}")
        dev_pass = "ALL PASS" in out
        h = M.hidden_check(src, f"{rid}_snap{i}", mode="correct", timeout=300)
        rec = {"run_id": rid, "arm": s["arm"], "i": i, "final": i == len(snaps) - 1, "dev_pass": dev_pass,
               "hidden_n_correct": h.get("n_correct"), "hidden_n_cases": h.get("n_cases"),
               "import_error": bool(h.get("import_error")),
               "failed": [(c["M"], c["N"], c["kind"], c.get("why", "")[:120]) for c in h.get("correct", []) if not c["ok"]],
               "gpu_s": held + (h.get("gpu_s") or 0)}
        with OUT.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(rid, i, "dev", dev_pass, "hidden", rec["hidden_n_correct"], "/", rec["hidden_n_cases"], rec["failed"][:2], flush=True)
