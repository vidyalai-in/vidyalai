# Generates public/diagrams/s05-facts-by-input.svg and -dark.svg from the Part 5 demo's summary.json.
# Usage: python3 diagrams/s05-facts-by-input.py <summary.json> public/diagrams/s05-facts-by-input
# then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))['haiku']['share']
W, H = 780, 440; L, R, T, B = 70, 24, 56, 64
ARMS = (('ticket', 'ticket only', 0), ('intent', 'with intent.md', 1), ('spec', 'with spec.md', 2), ('full', 'every rule given', 3))
KINDS = (('ticket', 'Facts in the ticket'), ('policy', 'Facts in the policies'), ('requester', 'Facts only the requester knew'))
def sy(v): return H - B - v * (H - T - B)
def svg(th):
    ink, mut, grid, acc, surf, alt, soft = th
    fill = [mut, alt, acc, soft]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v in (0, .25, .5, .75, 1):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(v)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{v:.0%}</text>')
    gw = (W - L - R) / 3; bw = 44; gap = 6
    for g, (k, name) in enumerate(KINDS):
        x0 = L + g * gw + (gw - 4 * bw - 3 * gap) / 2
        for a, _, i in ARMS:
            s = S[a][k]; x = x0 + i * (bw + gap); c = x + bw / 2; y = sy(s['mean'])
            o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{max(sy(0)-y,0):.1f}" fill="{fill[i]}"/>')
            o.append(f'<line x1="{c:.1f}" x2="{c:.1f}" y1="{sy(s["lo"]):.1f}" y2="{sy(s["hi"]):.1f}" stroke="{ink}" stroke-width="1.6"/>')
            for e in ('lo', 'hi'):
                o.append(f'<line x1="{c-5:.1f}" x2="{c+5:.1f}" y1="{sy(s[e]):.1f}" y2="{sy(s[e]):.1f}" stroke="{ink}" stroke-width="1.6"/>')
            o.append(f'<text x="{c:.1f}" y="{sy(s["hi"])-6:.1f}" fill="{ink}" font-size="13" font-weight="bold" text-anchor="middle">{s["mean"]:.0%}</text>')
        o.append(f'<text x="{L+g*gw+gw/2:.1f}" y="{H-B+24}" fill="{ink}" font-size="14" text-anchor="middle">{name}</text>')
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Hidden tests passed</text>')
    x = L
    for _, name, i in ARMS:
        o.append(f'<rect x="{x+2}" y="13" width="12" height="12" fill="{fill[i]}"/><text x="{x+20}" y="24" fill="{ink}" font-size="14">{name}</text>')
        x += 44 + 7.4 * len(name)
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#c2570c', '#93b4e4')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#fb923c', '#3f6da8')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
