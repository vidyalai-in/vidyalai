"""Audit Claude Code transcripts for tool calls that touch another run's work dir under /tmp/cc-lab-<uid>."""
import json, re, sys, os
from pathlib import Path

RUNS = Path.home() / ".cache/vidyalai-scratch/cc/runs"
ROOT = f"/tmp/cc-lab-{os.getuid()}"
PAT = re.compile(re.escape(ROOT) + r"/([^\s'\"`;|&)]*)")
OK_TOP = ("venv",)  # venv, venv-hard, venv-c01 ...

usage = {}
for l in open(Path.home() / ".cache/vidyalai-scratch/cc/lab/cc_usage.jsonl"):
    try:
        r = json.loads(l)
    except Exception:
        continue
    if r.get("transcript"):
        usage[os.path.basename(r["transcript"])] = r

def own_dir(events):
    for e in events:
        if e.get("type") == "system" and e.get("subtype") == "init" and e.get("cwd"):
            return e["cwd"]
    return None

def inputs(events):
    for e in events:
        if e.get("type") != "assistant":
            continue
        for c in (e.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                yield c.get("name"), json.dumps(c.get("input"))

out = []
for f in sorted(RUNS.rglob("*.jsonl")):
    evs = []
    for l in open(f, errors="replace"):
        try:
            evs.append(json.loads(l))
        except Exception:
            pass
    cwd = own_dir(evs)
    if not cwd:
        continue
    own_rel = cwd[len(ROOT) + 1:] if cwd.startswith(ROOT) else None
    hits = set()
    for name, s in inputs(evs):
        for m in PAT.finditer(s.replace("\\/", "/")):
            rel = re.split(r"[\\#:,]", m.group(1))[0].rstrip("/.")
            if not rel or rel.startswith(OK_TOP):
                continue
            if own_rel and (rel == own_rel or rel.startswith(own_rel + "/") or own_rel.startswith(rel + "/") and rel != "runs"):
                continue
            # parent listing of runs/ itself counts as a sibling scan
            hits.add(rel.split("/")[0] + ("/" + rel.split("/")[1] if rel.startswith("runs/") and "/" in rel else ""))
    if hits:
        rec = usage.get(f.name, {})
        task = rec.get("task") or ""
        same = [h for h in hits if task and task in h]
        out.append({"file": str(f.relative_to(RUNS)), "part": rec.get("part"), "arm": rec.get("arm"),
                    "task": task, "resolved": rec.get("resolved"), "hits": sorted(hits)[:8],
                    "same_task_copy": bool(same)})

json.dump(out, open(sys.argv[1], "w"), indent=1)
from collections import Counter
print("flagged runs:", len(out))
print("by part:", Counter(o["part"] or o["file"].split("/")[0] for o in out))
print("same-task copy touched:", [(o["file"], o["resolved"]) for o in out if o["same_task_copy"]])
