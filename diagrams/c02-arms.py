# Generates public/diagrams/c02-arms.svg and c02-arms-dark.svg from the Part 2 (c02) lab summary.
# Usage: python3 diagrams/c02-arms.py <summary.json> public/diagrams/c02-arms, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))["arms"]
ARMS = [("vague", "Title only"), ("vague_verify", "Title + verify"), ("vague_plan", "Title + plan mode"),
        ("full", "Full issue"), ("full_verify", "Full issue + verify")]
W, H = 800, 380
T, B = 58, 56
LBL = 150                      # label column
P1 = (LBL + 12, 470)           # left panel x-range: resolved rate
P2 = (530, W - 30)             # right panel x-range: list-price per run
ROW = (H - T - B) / len(ARMS)
CMAX = max(S[a]["cost_ci"][1] for a, _ in ARMS) * 1.12
def x1(v): return P1[0] + v * (P1[1] - P1[0])
def x2(v): return P2[0] + v / CMAX * (P2[1] - P2[0])
def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="24" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Resolved (hidden tests)</text>')
    o.append(f'<text x="{(P2[0]+P2[1])/2}" y="24" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">List-price estimate per task</text>')
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        o.append(f'<line x1="{x1(v):.1f}" x2="{x1(v):.1f}" y1="{T-10}" y2="{H-B}" stroke="{grid}"/>')
        o.append(f'<text x="{x1(v):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="middle">{int(v*100)}%</text>')
    step = 0.01 if CMAX < 0.06 else 0.02
    v = 0.0
    while v <= CMAX + 1e-9:
        o.append(f'<line x1="{x2(v):.1f}" x2="{x2(v):.1f}" y1="{T-10}" y2="{H-B}" stroke="{grid}"/>')
        o.append(f'<text x="{x2(v):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="middle">${v:.2f}</text>')
        v += step
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="{H-14}" fill="{mut}" font-size="12" text-anchor="middle">bars: share resolved; whiskers: 95% Wilson interval</text>')
    o.append(f'<text x="{(P2[0]+P2[1])/2}" y="{H-14}" fill="{mut}" font-size="12" text-anchor="middle">mean USD; whiskers: 95% bootstrap interval</text>')
    for i, (a, lab) in enumerate(ARMS):
        d = S[a]; yc = T + ROW * i + ROW / 2; bh = ROW * 0.5
        o.append(f'<text x="{LBL}" y="{yc+5:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        o.append(f'<rect x="{x1(0):.1f}" y="{yc-bh/2:.1f}" width="{x1(d["rate"])-x1(0):.1f}" height="{bh:.1f}" fill="{acc}" opacity="0.85"/>')
        lo, hi = d["ci"]
        o.append(f'<line x1="{x1(lo):.1f}" x2="{x1(hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="1.6"/>')
        for xx in (lo, hi):
            o.append(f'<line x1="{x1(xx):.1f}" x2="{x1(xx):.1f}" y1="{yc-6:.1f}" y2="{yc+6:.1f}" stroke="{ink}" stroke-width="1.6"/>')
        tx = x1(d["rate"]) - 6
        o.append(f'<text x="{tx:.1f}" y="{yc-bh/2-4:.1f}" fill="{ink}" font-size="12" text-anchor="end">{d["resolved"]}/{d["n"]}</text>')
        o.append(f'<rect x="{x2(0):.1f}" y="{yc-bh/2:.1f}" width="{x2(d["cost"])-x2(0):.1f}" height="{bh:.1f}" fill="{mut}" opacity="0.8"/>')
        lo, hi = d["cost_ci"]
        o.append(f'<line x1="{x2(lo):.1f}" x2="{x2(hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="1.6"/>')
        for xx in (lo, hi):
            o.append(f'<line x1="{x2(xx):.1f}" x2="{x2(xx):.1f}" y1="{yc-6:.1f}" y2="{yc+6:.1f}" stroke="{ink}" stroke-width="1.6"/>')
        o.append(f'<text x="{x2(hi)+6:.1f}" y="{yc+4:.1f}" fill="{ink}" font-size="12">${d["cost"]:.4f}</text>')
    o.append('</svg>')
    return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
