# Generates public/diagrams/c01-harness-cost.svg and c01-harness-cost-dark.svg (data: c01-how-claude-code-works.md).
# List-price estimate per run on the 28 Agentic AI Part 8 tasks: that part's 150-line harness (full kit, from
# a08-coding-agents.md, no interval published) versus Claude Code 2.1.346 (this part's baseline, mean with a 95%
# bootstrap interval over tasks), for Haiku 5.5 and Sonnet 5.5 at effort medium. Labels give resolved runs.
# Usage: python3 diagrams/c01-harness-cost.py public/diagrams/c01-harness-cost
import sys
# (label, mean $, lo, hi, resolved label, group); Claude Code rows from the lab's summary.json (c01/analyze.py).
import math
ROWS = [
    ("Part 8 harness, Haiku", 0.00177, None, None, "83/84", 0),
    ("Claude Code, Haiku", 0.00607, 0.00524, 0.00703, "84/84", 1),
    ("Part 8 harness, Sonnet", 0.0152, None, None, "81/84", 0),
    ("Claude Code, Sonnet", 0.1006, 0.0887, 0.1139, "27/28", 1),
]
W, H = 780, 330; L, R, T, B = 200, 130, 20, 60
X0, X1 = 0.001, 0.3
def sx(x): return L + (math.log10(x) - math.log10(X0)) / (math.log10(X1) - math.log10(X0)) * (W - L - R)
def svg(th, cols):
    ink, mut, grid, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    for x in [0.001, 0.003, 0.01, 0.03, 0.1, 0.3]:
        o.append(f'<line x1="{sx(x):.1f}" x2="{sx(x):.1f}" y1="{T}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(x):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">${x:g}</text>')
    rh = (H - T - B) / len(ROWS)
    for k, (lab, m, lo, hi, res, g) in enumerate(ROWS):
        yc = T + rh * (k + 0.5)
        o.append(f'<text x="{L-10}" y="{yc+5:.1f}" fill="{ink}" font-size="14" text-anchor="end">{lab}</text>')
        o.append(f'<rect x="{L}" y="{yc-rh*0.3:.1f}" width="{sx(m)-L:.1f}" height="{rh*0.6:.1f}" fill="{cols[g]}"/>')
        xe = sx(m)
        if lo is not None:
            o.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="2"/>')
            for xx in (lo, hi):
                o.append(f'<line x1="{sx(xx):.1f}" x2="{sx(xx):.1f}" y1="{yc-7:.1f}" y2="{yc+7:.1f}" stroke="{ink}" stroke-width="2"/>')
            xe = sx(hi)
        o.append(f'<text x="{xe+8:.1f}" y="{yc+5:.1f}" fill="{ink}" font-size="13" font-weight="bold">${m:.4f}, {res} resolved</text>')
    o.append(f'<line x1="{L}" x2="{L}" y1="{T}" y2="{H-B}" stroke="{mut}" stroke-width="1"/>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">List-price estimate per run (USD, log scale)</text>')
    o.append('</svg>'); return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light, ('#2a78d6', '#eb6834')))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark, ('#3987e5', '#d95926')))
