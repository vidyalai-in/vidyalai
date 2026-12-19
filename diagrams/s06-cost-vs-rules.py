# Generates public/diagrams/s06-cost-vs-rules.svg and -dark.svg from the Part 6 demo's summary.json.
# Usage: python3 diagrams/s06-cost-vs-rules.py <summary.json> public/diagrams/s06-cost-vs-rules
# then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))['arms']
W, H = 780, 430; L, R, T, B = 74, 24, 28, 64
X1 = 0.12
def sx(v): return L + v / X1 * (W - L - R)
def sy(v): return H - B - (v - 0.5) / 0.5 * (H - T - B)
ARMS = (('noplan', 'no plan', 0, -1), ('plan', 'plan', -1, -1), ('drift', 'plan and check', 1, 1), ('relook', 'plan and second look', 0, -1))
def svg(th):
    ink, mut, grid, acc, surf, alt = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v in (.5, .6, .7, .8, .9, 1):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(v)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{v:.0%}</text>')
    for c in range(0, 13, 2):
        o.append(f'<text x="{sx(c/100):.1f}" y="{H-B+22}" fill="{mut}" font-size="13" text-anchor="middle">${c/100:.2f}</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">List-price estimate per change, plan included</text>')
    o.append(f'<text transform="translate(20,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Hidden tests passed</text>')
    for a, name, side, up in ARMS:
        s = S[a]['all']; x, y = sx(S[a]['run_cost_usd']['mean']), sy(s['mean']); c = alt if a == 'noplan' else acc
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(s["lo"]):.1f}" y2="{sy(s["hi"]):.1f}" stroke="{c}" stroke-width="2"/>')
        for e in ('lo', 'hi'):
            o.append(f'<line x1="{x-5:.1f}" x2="{x+5:.1f}" y1="{sy(s[e]):.1f}" y2="{sy(s[e]):.1f}" stroke="{c}" stroke-width="2"/>')
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="{c}" stroke="{surf}" stroke-width="2"/>')
        o.append(f'<text x="{x+(12 if side >= 0 else -12):.1f}" y="{y+5:.1f}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="{"start" if side >= 0 else "end"}">{s["mean"]:.0%}</text>')
        ly = sy(s['hi']) - 12 if up < 0 else sy(s['lo']) + 22
        o.append(f'<text x="{x:.1f}" y="{ly:.1f}" fill="{ink}" font-size="14" text-anchor="middle">{name}</text>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#c2570c')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#fb923c')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
