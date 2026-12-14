"""Recompute the behaviour counts quoted in the article from all Haiku Q&A runs (rebuilt rows included)."""
import os
import json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze
rows = [r for r in analyze.load_qa() if r["model"] == "claude-haiku-5-5"]
def cmds(r, main=True):
    out = []
    for l in open(r["rec"]["transcript"]):
        e = json.loads(l)
        if e.get("type") == "assistant" and ((e.get("parent_tool_use_id") is None) == main):
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use" and b["name"] == "Bash":
                    out.append(b["input"].get("command", ""))
    return out
for grp in ("SY", "B", "R"):
    rs = [r for r in rows if r["qid"][0] in grp]
    nonex = [r for r in rs if r["arm"] != "explore"]
    ex = [r for r in rs if r["arm"] == "explore"]
    py_runs = sum(any("python" in c for c in cmds(r)) for r in nonex)
    sub_cmds = [c for r in ex for c in cmds(r, main=False)]
    print(grp, "non-explore runs", len(nonex), "ran python", py_runs,
          "| explore sub bash", len(sub_cmds), "python", sum("python" in c for c in sub_cmds),
          "| default delegated", sum(r["n_agent_calls"] > 0 for r in rs if r["arm"] == "default"), "of", sum(r["arm"] == "default" for r in rs),
          "| max main peak", max(r["main_peak_context"] for r in rs),
          "| max main peak by arm", {a: max(r["main_peak_context"] for r in rs if r["arm"] == a) for a in {r["arm"] for r in rs}})
