# Generates public/diagrams/s08-gate-tradeoff.svg and -dark.svg (data: sdlc/s08/gate.json, written by s08_gate.py).
# Usage: python3 diagrams/s08-gate-tradeoff.py <gate.json> public/diagrams/s08-gate-tradeoff
# then render the PNG with sharp at density 144.
import json
import sys

NAMES = [("6 cases, 1 run each, all must pass", "6 cases, 1 run", "every run must pass"),
         ("12 cases, 1 run each, all must pass", "12 cases, 1 run", "every run must pass"),
         ("12 cases, 3 runs each, all must pass", "12 cases, 3 runs", "every run must pass"),
         ("12 cases, 3 runs each, 2 of 3 per case", "12 cases, 3 runs", "2 of 3 for each case"),
         ("12 cases, 3 runs each, 90% overall", "12 cases, 3 runs", "90% of runs overall"),
         ("12 cases, rerun failures", "12 cases, rerun failures", "blocked on a second failure"),
         ("12 cases, rerun failures, skill check", "The same, and a check", "that the skill was loaded")]
COLS = [("harmless", "Harmless change"), ("deleted", "Deleted rule"), ("contradict", "Contradictory line"),
        ("desc", "Vague description")]
data = {r["name"]: r for r in json.load(open(sys.argv[1]))}
W, ROW, T, L = 780, 50, 78, 214
CW, GAP = 112, 26
H = T + ROW * len(NAMES) + 44


def svg(th):
    ink, mut, grid, acc, surf, warn = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    t = lambda x, y, s, f=ink, z=13, a="start", b="": o.append(
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{f}" font-size="{z}" text-anchor="{a}"{b}>{s}</text>')
    for j, (key, name) in enumerate(COLS):
        x = L + j * (CW + GAP)
        color = warn if key == "harmless" else acc
        t(x, 26, name, ink, 13, "start", ' font-weight="bold"')
        t(x, 44, "blocked (2% flake)" if key == "harmless" else "caught", mut, 12)
        for v in (0, 0.5, 1):
            o.append(f'<line x1="{x+v*CW:.1f}" x2="{x+v*CW:.1f}" y1="{T-12}" y2="{H-40}" stroke="{grid}" stroke-width="1"/>')
            t(x + v * CW, H - 22, f"{v*100:.0f}", mut, 11, "middle")
        for i, (gate, _, _) in enumerate(NAMES):
            y = T + i * ROW
            d = data[gate]
            p, (lo, hi) = (d["flake"]["0.02"], (None, None)) if key == "harmless" else (d[key], d[key + "_ci"])
            o.append(f'<rect x="{x}" y="{y+8}" width="{max(p*CW, 1.5):.1f}" height="14" fill="{color}"/>')
            if lo is not None:
                o.append(f'<line x1="{x+lo*CW:.1f}" x2="{x+hi*CW:.1f}" y1="{y+15}" y2="{y+15}" stroke="{ink}" stroke-width="1.5"/>')
                for v in (lo, hi):
                    o.append(f'<line x1="{x+v*CW:.1f}" x2="{x+v*CW:.1f}" y1="{y+11}" y2="{y+19}" stroke="{ink}" stroke-width="1.5"/>')
            t(x, y + 3, f"{p:.0%}", ink, 12)
    for i, (gate, name, rule) in enumerate(NAMES):
        y = T + i * ROW
        t(16, y + 5, name, ink, 13)
        t(16, y + 22, f'{rule}, ${data[gate]["usd"]:.2f}', mut, 12)
    o.append("</svg>")
    return "\n".join(o)


light = ("#0b1a33", "#4a5b78", "#dde5f2", "#0b5fd6", "#ffffff", "#c2410c")
dark = ("#e8eefc", "#9fb0cf", "#22355a", "#38bdf8", "#0b162d", "#fb923c")
open(sys.argv[2] + ".svg", "w").write(svg(light))
open(sys.argv[2] + "-dark.svg", "w").write(svg(dark))
