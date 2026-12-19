# Generates public/diagrams/s12-diagnosis.svg and -dark.svg (data: sdlc/s12/results.jsonl and cases/*/answer.json).
# Usage: python3 diagrams/s12-diagnosis.py <s12 data dir> public/diagrams/s12-diagnosis
# then render the PNG with sharp at density 144.
import json
import sys
from pathlib import Path

NAMES = {"loop": "One catalogue call per loan", "cache": "Cache emptied on every request", "timezone": "Time zone with the wrong sign",
         "twice": "Job sends everything twice", "index": "Database index lost", "report": "Report reads the whole table",
         "connection": "Broken connection kept in use", "pacing": "Job holds the write lock", "expiry": "Holds given up too early",
         "polling": "Seconds sent as milliseconds", "slow_catalogue": "Another team's catalogue is slow",
         "one_caller": "One account crawls the site", "no_jobs": "Scheduler never called the jobs"}
COLS = [("plain", "claude-haiku-5-5", "Haiku,", "with code"), ("no_code", "claude-haiku-5-5", "Haiku,", "no code"),
        ("plain", "claude-sonnet-5-5", "Sonnet,", "with code"), (None, None, "Blame the", "newest deploy")]
root = Path(sys.argv[1])
rows = [json.loads(l) for l in (root / "results.jsonl").read_text().splitlines()]
cases = [json.loads(p.read_text()) for p in sorted((root / "cases").glob("*/answer.json"))]
W, L, T, CW, ROW = 780, 268, 62, 126, 27
H = T + ROW * len(cases) + 2 * 30 + 12


def svg(th):
    ink, mut, grid, acc, surf, warn = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    t = lambda x, y, s, f=ink, z=13, a="start", b="": o.append(
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{f}" font-size="{z}" text-anchor="{a}"{b}>{s}</text>')
    for j, (_, _, a, b) in enumerate(COLS):
        x = L + j * CW + CW / 2
        t(x, 22, a, ink, 13, "middle", ' font-weight="bold"')
        t(x, 39, b, ink, 13, "middle", ' font-weight="bold"')
    y = T
    for where, head in (("code", "The cause is one of the week's deploys"), ("outside", "The cause is outside the code")):
        t(14, y + 8, head, mut, 13, "start", ' font-weight="bold"')
        y += 24
        for c in (c for c in cases if c["where"] == where):
            t(14, y + 12, NAMES[c["fault"]], ink, 13)
            for j, (arm, model, _, _) in enumerate(COLS):
                if arm:
                    g = [r["grade"]["right"] for r in rows if (r["arm"], r["model"], r["task"]) == (arm, model, c["case"]) and not r["is_error"]]
                    k, n = sum(g), len(g)
                else:
                    k, n = int(c["last_deploy"] == c["commit"]), 1
                x, share = L + j * CW + 5, k / max(n, 1)
                o.append(f'<rect x="{x}" y="{y-5}" width="{CW-10}" height="{ROW-4}" rx="3" fill="{acc if share == 1 else warn if share == 0 else surf}" '
                         f'stroke="{acc if share == 1 else warn}" stroke-width="1.5"/>')
                label = f"{k} of {n}" if arm else ("right" if k else "wrong")
                t(x + (CW - 10) / 2, y + 11, label, surf if share in (0, 1) else ink, 12.5, "middle", ' font-weight="bold"')
            y += ROW
        y += 6
    o.append("</svg>")
    return "\n".join(o)


light = ("#0b1a33", "#4a5b78", "#dde5f2", "#0b5fd6", "#ffffff", "#c2410c")
dark = ("#e8eefc", "#9fb0cf", "#22355a", "#38bdf8", "#0b162d", "#fb923c")
open(sys.argv[2] + ".svg", "w").write(svg(light))
open(sys.argv[2] + "-dark.svg", "w").write(svg(dark))
