# Generates public/diagrams/s02-queue-load.svg and -dark.svg (data: the Part 2 lab's sim.json; a queue model, not a measurement).
# Usage: python3 diagrams/s02-queue-load.py sim.json public/diagrams/s02-queue-load, then render the PNG with sharp at density 144.
import json, math, sys
S = json.load(open(sys.argv[1]))["sensitivity"]; rows = sorted((float(k), v["before"], v["after"]) for k, v in S.items())
W, H, L, R, T, B = 780, 430, 84, 120, 30, 66; X0, X1, Y0, Y1 = rows[0][0] - .04, rows[-1][0] + .03, 1, 200
sx = lambda v: L + (v - X0) / (X1 - X0) * (W - L - R); sy = lambda v: H - B - (math.log10(v) - math.log10(Y0)) / (math.log10(Y1) - math.log10(Y0)) * (H - T - B)
def svg(th):
    ink, mut, grid, acc, surf, hot = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v, t in ((v, f"{v} h") for v in (1, 2, 5, 10, 20, 50, 100, 200)):
        o += [f'<line x1="{L}" x2="{W-R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}"/>', f'<text x="{L-8}" y="{sy(v)+4:.1f}" fill="{mut}" font-size="12.5" text-anchor="end">{t}</text>']
    for i, name, c in ((1, "before", acc), (2, "coding 5x faster", hot)):
        P = [(sx(r[0]), r[i]["lead_median"]) for r in rows]
        o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.5" points="{" ".join(f"{x:.1f},{sy(m[0]):.1f}" for x, m in P)}"/>')
        for x, m in P:
            o += [f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(m[1]):.1f}" y2="{sy(m[2]):.1f}" stroke="{c}" stroke-width="2"/>', f'<circle cx="{x:.1f}" cy="{sy(m[0]):.1f}" r="5" fill="{c}" stroke="{surf}" stroke-width="1.5"/>']
            o.append(f'<text x="{x - (0 if i == 1 else 14):.1f}" y="{sy(m[0]) + (20 if i == 1 else -12):.1f}" fill="{ink}" font-size="13" text-anchor="middle">{m[0]:.1f} h</text>')
        o.append(f'<text x="{P[-1][0]+14:.1f}" y="{sy(P[-1][1][0])+4:.1f}" fill="{c}" font-size="13" font-weight="bold">{name}</text>')
    for r in rows: o.append(f'<text x="{sx(r[0]):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{r[0]:.0%}</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-16}" fill="{ink}" font-size="14" text-anchor="middle">Share of review capacity in use before the speedup</text>')
    o.append(f'<text transform="translate(20,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Median time from opened to merged, working hours (log)</text></svg>'); return "\n".join(o)
open(sys.argv[2] + '.svg', 'w').write(svg(('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#c2570c'))); open(sys.argv[2] + '-dark.svg', 'w').write(svg(('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#fb923c')))
