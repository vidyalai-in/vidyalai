# Generates public/diagrams/s02-stage-waits.svg and -dark.svg (data: the Part 2 lab's stages.json, aggregates only).
# Usage: python3 diagrams/s02-stage-waits.py stages.json public/diagrams/s02-stage-waits, then render the PNG with sharp at density 144.
import json, math, sys
D = json.load(open(sys.argv[1]))
NAMES = dict(vscode="microsoft/vscode", uv="astral-sh/uv", pandas="pandas-dev/pandas", prometheus="prometheus/prometheus", core="home-assistant/core", runtime="dotnet/runtime", codex="openai/codex", sqlglot="tobymao/sqlglot")
STAGES = [("ci", "CI run on the last commit"), ("pickup", "Ready to first human review"), ("review", "First review to last approval"), ("land", "Last approval to merge"), ("release", "Merge to stable release")]
rs = sorted(D, key=lambda r: D[r]["pickup"]["median"][0]); ROW, BAR = 113, 17
W, L, RR, T = 780, 182, 30, 92; H = T + ROW * len(rs) + 52; X0, X1 = 0.01, 4000
sx = lambda v: L + (math.log10(max(v, X0)) - math.log10(X0)) / (math.log10(X1) - math.log10(X0)) * (W - L - RR)
def lab(v): return f"{v*60:.0f} min" if v < 1 else f"{v:.1f} h" if v < 48 else f"{v/24:.1f} d"
def svg(th):
    ink, mut, grid, acc, surf, *c = th; col = dict(zip([s for s, _ in STAGES], c))
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for i, (s, n) in enumerate(STAGES):
        x, y = 24 + (i % 2) * 330, 20 + (i // 2) * 21
        o += [f'<circle cx="{x}" cy="{y}" r="5.5" fill="{col[s]}"/>', f'<text x="{x+12}" y="{y+4.5}" fill="{ink}" font-size="13">{n}</text>']
    o.append(f'<text x="{W-RR}" y="24" fill="{mut}" font-size="12" text-anchor="end">dot: median, line: to p90</text>')
    for v, t in ((1/60, "1 min"), (1/6, "10 min"), (1, "1 h"), (10, "10 h"), (24, "1 day"), (168, "1 week"), (1440, "60 days")):
        o += [f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{T-6}" y2="{H-44}" stroke="{grid}"/>', f'<text x="{sx(v):.1f}" y="{H-27}" fill="{mut}" font-size="12" text-anchor="middle">{t}</text>']
    for i, r in enumerate(rs):
        y0 = T + i * ROW; d = D[r]
        if i: o.append(f'<line x1="16" x2="{W-RR}" y1="{y0-6}" y2="{y0-6}" stroke="{grid}"/>')
        o += [f'<text x="20" y="{y0+32}" fill="{ink}" font-size="13" font-weight="bold">{NAMES[r].split("/")[1]}</text>', f'<text x="20" y="{y0+49}" fill="{mut}" font-size="11.5">{NAMES[r].split("/")[0]}, n={d["n"]}</text>']
        for j, (s, _) in enumerate(STAGES):
            y = y0 + 10 + j * 21
            if not d[s]["median"]:
                o.append(f'<text x="{W-RR}" y="{y+4}" fill="{col[s]}" font-size="12" text-anchor="end">over half not yet in a stable release</text>'); continue
            m, q = d[s]["median"][0], d[s]["p90"][0] if d[s]["p90"] else X1
            o += [f'<line x1="{sx(m):.1f}" x2="{sx(q):.1f}" y1="{y}" y2="{y}" stroke="{col[s]}" stroke-width="3" stroke-linecap="round" opacity="0.55"/>', f'<circle cx="{sx(m):.1f}" cy="{y}" r="5.5" fill="{col[s]}" stroke="{surf}" stroke-width="1.5"/>']
            o.append(f'<text x="{min(sx(q)+8, W-RR-2):.1f}" y="{y+4 if sx(q)+50 < W-RR else y-9}" fill="{mut}" font-size="11.5" text-anchor="{"start" if sx(q)+50 < W-RR else "end"}">{lab(q) if d[s]["p90"] else "p90 not reached"}</text>')
    o.append(f'<text x="{(L+W-RR)/2}" y="{H-8}" fill="{ink}" font-size="13.5" text-anchor="middle">Calendar time (log scale; under 36 seconds drawn at the left edge)</text></svg>'); return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#7a8aa6', '#0b5fd6', '#c2570c', '#0f8a5f', '#7c3aed')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#8ea0c2', '#38bdf8', '#fb923c', '#34d399', '#c4b5fd')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
