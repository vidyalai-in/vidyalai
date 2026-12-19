"""Part 7, demo 2: did the run open the lending policy, and did it do so before its last change? From the saved transcripts.

A run counts as having opened it when a tool result contains a sentence that only docs/policies/lending.md holds.
"""
import collections
import json
from pathlib import Path

import sdlc_lab as L

MARK = "A returned copy is kept for the member who has waited longest"


def opened(path):
    for line in Path(path).read_text().splitlines():
        m = json.loads(line).get("message")
        for b in (m.get("content") if isinstance(m, dict) else None) or []:
            if isinstance(b, dict) and b.get("type") == "tool_result" and MARK in json.dumps(b.get("content")):
                return True
    return False


if __name__ == "__main__":
    from s07_analyze2 import outcome
    rows = [json.loads(l) for l in (L.SDLC / "s07/results.jsonl").read_text().splitlines()]
    t = collections.defaultdict(collections.Counter)
    for r in rows:
        side = r["task"].rsplit("-", 1)[1]
        t[r["model"].split("-")[1], side, r["arm"]]["opened" if opened(r["transcript"]) else "never opened"] += 1
        if side == "test":
            t[r["model"].split("-")[1], "test side, code ended", "right" if r["grade"]["rule_ok"] else "WRONG"]["opened" if opened(r["transcript"]) else "never opened"] += 1
    for k, v in sorted(t.items()):
        print(*k, dict(v))
