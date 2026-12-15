"""Collect the vendor numbers re-plotted in Part 14 into results/vendor_numbers.json.

OpenAI and Anthropic numbers are parsed from the chart data embedded in their launch pages
(downloaded 2026-11-30 to n14/sources). Google's numbers are typed from the results-table images
in the Gemini 4 Carbon and Neon model cards (transcribed by the AI writing agent; no machine-readable
table was published)."""
import os
import json, re
from pathlib import Path
SRC = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n14/sources"))
oa = {c["title"]: c["values"] for c in json.load(open(SRC / "openai_charts.json"))}
aa501 = [dict(model=v["model"], effort=v["effortLabel"], score=v["score"], cost_per_task=v["cost"])
         for v in oa["Artificial Analysis Intelligence Index v5.0.1"]]
tbs_oa = [dict(model=v["model"], effort=v["effortLabel"], score=round(100 * v["score"], 1), cost_per_task=v["cost"])
          for v in oa["Terminal-Bench-Science 0.1"]]
fc_oa = [dict(model=v["model"], effort=v["effortLabel"], score=round(100 * v["score"], 2), cost_per_task=v["cost"])
         for v in oa["FrontierCode 2.0"]]
# Anthropic FrontierCode chart: CSV embedded in the page (series id, cost, score, effort)
s = open(SRC / "www.anthropic.com_claude-fable-and-mythos-5-2.html", encoding="utf-8").read().replace('\\\\n', '\n').replace('\\"', '"')
m = re.search(r'"data":"(series,x,y,label,labelPlacement\n(?:fable55,2\.098[^"]*))"', s)
names = {"fable55": "Claude Fable 5.2", "opus55": "Claude Opus 5.5", "fable51": "Claude Fable 5.1",
         "astra": "GPT-6 Astra", "carbon": "Gemini 4 Carbon"}
fc_an = [dict(model=names[r[0]], effort=r[3], cost_per_task=float(r[1]), score=float(r[2]))
         for r in (line.split(",") for line in m.group(1).split("\n")[1:])]
out = {
    "aa_index_v5_0_1_openai_post": dict(source="https://openai.com/index/introducing-gpt-6-2-astra-sol/",
        chart="Artificial Analysis Intelligence Index v5.0.1 (chart data in the post)", rows=aa501),
    "terminal_bench_science": dict(
        openai_post=dict(source="https://openai.com/index/introducing-gpt-6-2-astra-sol/",
            note="Footnote 1: Fable 5.2 results as reported by Artificial Analysis in the mini-swe-agent harness",
            rows=tbs_oa),
        anthropic_post=dict(source="https://www.anthropic.com/claude-fable-and-mythos-5-2",
            note="Table; highest available effort unless noted; Fable 5.2 at max in Claude Code (per OpenAI footnote)",
            rows=[dict(model="Claude Fable 5.2", score=74.6), dict(model="Claude Fable 5.1", score=52.6),
                  dict(model="Claude Opus 5.5", score=58.7), dict(model="GPT-6 Astra", score=68.1),
                  dict(model="Gemini 4 Carbon", score=64.8)]),
        google_carbon_card=dict(source="https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-4-Carbon-Model-Card.pdf",
            note="Results table image, 'Terminal-Bench-Science 0.1 (AA)', sourced from Artificial Analysis, October 2026",
            rows=[dict(model="Gemini 4 Carbon", score=64.8), dict(model="Gemini 4 Argon", score=52.9),
                  dict(model="GPT-6 Astra", score=63.3), dict(model="Claude Opus 5.5", score=59.0),
                  dict(model="Claude Fable 5.1", score=43.3)]),
        google_neon_card=dict(source="https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-4-Neon-Model-Card.pdf",
            note="Neon self-computed (mini-swe-agent vision harness, mean of 5 attempts); others from the official leaderboard",
            rows=[dict(model="Gemini 4 Neon", score=70.5), dict(model="Claude Opus 5.5", score=63.3),
                  dict(model="GPT-6.2 Sol", score=68.0)]),
    ),
    "frontiercode_2_0": dict(openai_post=fc_oa, anthropic_post=fc_an,
        google_neon_card=[dict(model="Gemini 4 Neon", effort="High", score=46.2),
                          dict(model="Claude Opus 5.5", score=47.3), dict(model="GPT-6.2 Sol", score=43.8)]),
}
Path(os.path.expanduser("~/.cache/vidyalai-scratch/n14/results")).mkdir(exist_ok=True)
json.dump(out, open(os.path.expanduser("~/.cache/vidyalai-scratch/n14/results/vendor_numbers.json"), "w"), indent=1)
print("FC anthropic", fc_an[:5]); print(len(aa501), len(tbs_oa), len(fc_oa))
