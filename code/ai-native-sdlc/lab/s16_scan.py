"""Part 16: tool calls in the saved transcripts that touch paths outside the run's own work dir. python s16_scan.py"""
import json
import re
from collections import Counter

import sdlc_lab  # noqa: F401  (puts cc_run on the path)
import cc_run

OK = re.compile(r"^/(usr|bin|lib|lib64|etc|dev|proc)(/|$)|^/tmp/cc-lab-\d+/venv")
seen, hits = 0, Counter()
for f in sorted((cc_run.RUNS / "s16").rglob("*.jsonl")):
    seen += 1
    cwd = None
    for line in f.read_text().splitlines():
        e = json.loads(line)
        cwd = cwd or e.get("cwd")
        if e.get("type") != "assistant":
            continue
        for b in e["message"].get("content", []):
            if b.get("type") == "tool_use":
                for p in re.findall(r"(?<![\w.:/])/(?:tmp|home|root|mnt|var|opt)[\w./-]*", json.dumps(b["input"])):
                    if cwd and not p.startswith(cwd) and not OK.match(p):
                        hits[(f.parent.name, f.name[:14], b["name"], p[:90])] += 1
print(seen, "transcripts;", len(hits), "distinct outside paths")
for k, n in hits.most_common(40):
    print(n, *k)
