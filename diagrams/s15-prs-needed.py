# Generates public/diagrams/s15-prs-needed.svg and -dark.svg (data: the Part 15 lab's pilot.json and check.json; simulated pilots and exact power).
# Usage: python3 diagrams/s15-prs-needed.py pilot.json check.json public/diagrams/s15-prs-needed, then render the PNG with sharp at density 144.
import json, math, sys
P, C = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); rng = lambda k: sorted(v[k] for v in P["speed"].values()); one = lambda n: [n]
R = P["rates"]; rows = [("Median time to merge halves", "seven repos", rng("long_50"), 0), ("Median time to merge falls 25%", "seven repos", rng("long_25"), 0),
    ("Reverts go from 2% to 10%", "", one(C["0.02->0.1 long"]), 1), ("Reverts go from 2% to 4%", "", one(R["0.02->0.04"]["long"]), 1), ("Reverts go from 2% to 3%", "", one(R["0.02->0.03"]["long"]), 1),
    ("Reverts go from 0.7% to 1.4%", "", one(R["0.007->0.014"]["long"]), 1), ("A rework signal goes from 10% to 15%", "", one(R["0.1->0.15"]["long"]), 2)]
W, H, L, RR, T, B = 780, 400, 262, 40, 46, 56; X0, X1 = 40, 5000
sx = lambda v: L + (math.log10(v) - math.log10(X0)) / (math.log10(X1) - math.log10(X0)) * (W - L - RR); sy = lambda i: T + 24 + i * (H - T - B - 16) / len(rows)
marks = (P["team30"], 5 * P["team30"])
def lab(v, w):                     # label to the right of the mark, moved past a dashed line it would touch
    x = sx(v) + 11
    return next((sx(m) + 8 for m in marks if x - 6 < sx(m) < x + w), x)
def svg(th):
    ink, mut, grid, acc, surf, hot, pur = th; col = [acc, hot, pur]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v in (50, 100, 200, 500, 1000, 2000, 5000):
        o += [f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{T}" y2="{H-B}" stroke="{grid}"/>', f'<text x="{sx(v):.1f}" y="{H-B+18}" fill="{mut}" font-size="12.5" text-anchor="middle">{v:,}</text>']
    for v, t in ((P["team30"], "one team, 30 days"), (5 * P["team30"], "four teams in month two, day 60")):
        o += [f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{T-8}" y2="{H-B}" stroke="{ink}" stroke-width="1.5" stroke-dasharray="5 4"/>', f'<text x="{sx(v):.1f}" y="{T-28}" fill="{ink}" font-size="12.5" text-anchor="middle">{t}</text>', f'<text x="{sx(v):.1f}" y="{T-13}" fill="{mut}" font-size="12.5" text-anchor="middle">{v} PRs</text>']
    for i, (a, b, v, c) in enumerate(rows):
        y = sy(i); o.append(f'<text x="{L-14}" y="{y+4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{a}</text>')
        if len(v) > 1:
            o.append(f'<line x1="{sx(v[0]):.1f}" x2="{sx(v[-1]):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col[c]}" stroke-width="3"/>'); m = v[len(v) // 2]
            o += [f'<circle cx="{sx(q):.1f}" cy="{y:.1f}" r="{6.5 if q == m else 3.5}" fill="{col[c]}" stroke="{surf}" stroke-width="1.5"/>' for q in v if q != m] + [f'<circle cx="{sx(m):.1f}" cy="{y:.1f}" r="6.5" fill="{col[c]}" stroke="{surf}" stroke-width="1.5"/>']
            o.append(f'<text x="{lab(v[-1], 62):.1f}" y="{y+4:.1f}" fill="{ink}" font-size="13">{v[0]} to {v[-1]}</text>')
        else: o += [f'<circle cx="{sx(v[0]):.1f}" cy="{y:.1f}" r="6.5" fill="{col[c]}" stroke="{surf}" stroke-width="1.5"/>', f'<text x="{lab(v[0], 30):.1f}" y="{y+4:.1f}" fill="{ink}" font-size="13">{v[0]:,}</text>']
    o.append(f'<text x="{(L+W-RR)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Pilot PRs needed for 80% power (log scale)</text></svg>'); return "\n".join(o)
open(sys.argv[3] + '.svg', 'w').write(svg(('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#c2570c', '#7c3aed'))); open(sys.argv[3] + '-dark.svg', 'w').write(svg(('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#fb923c', '#a78bfa')))
