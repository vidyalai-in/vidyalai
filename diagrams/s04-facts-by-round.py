# Generates public/diagrams/s04-facts-by-round.svg and -dark.svg from the Part 4 demo's summary-sonnet.json.
# Usage: python3 diagrams/s04-facts-by-round.py <summary-sonnet.json> public/diagrams/s04-facts-by-round
# then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))['share']
W, H = 780, 440; L, R, T, B = 70, 24, 56, 64
X = {0: 0, 1: 1, 2: 2, 4: 3}
def sx(k, off=0): return L + 70 + X[k] * (W - L - R - 140) / 3 + off
def sy(v): return H - B - v * (H - T - B)
def svg(th):
    ink, mut, grid, acc, surf, alt = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v in (0, .25, .5, .75, 1):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(v)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{v:.0%}</text>')
    for k, t in ((0, 'ticket only'), (1, 'after round 1'), (2, 'after round 2'), (4, 'final file')):
        o.append(f'<text x="{sx(k):.1f}" y="{H-B+22}" fill="{mut}" font-size="13" text-anchor="middle">{t}</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Point in the interview when intent.md was saved</text>')
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Requester-only facts stated in the file</text>')
    def mark(x, s, c, sq, side, dy):
        y = sy(s['mean'])
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(s["lo"]):.1f}" y2="{sy(s["hi"]):.1f}" stroke="{c}" stroke-width="2"/>')
        for e in ('lo', 'hi'):
            o.append(f'<line x1="{x-5:.1f}" x2="{x+5:.1f}" y1="{sy(s[e]):.1f}" y2="{sy(s[e]):.1f}" stroke="{c}" stroke-width="2"/>')
        o.append(f'<rect x="{x-6:.1f}" y="{y-6:.1f}" width="12" height="12" fill="{c}" stroke="{surf}" stroke-width="2"/>' if sq else
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="{c}" stroke="{surf}" stroke-width="2"/>')
        o.append(f'<text x="{x+11*side:.1f}" y="{y+dy:.1f}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="{"start" if side > 0 else "end"}">{s["mean"]:.0%}</text>')
    arms = (('checklist', acc, False, -16, -1), ('interview', alt, True, 16, 1))
    for a, c, sq, dx, side in arms:
        pts = ' '.join(f'{sx(k, dx):.1f},{sy(S[f"{a}-k{k}"]["requester"]["mean"]):.1f}' for k in (1, 2, 4))
        o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.5" points="{pts}"/>')
    for a, c, sq, dx, side in arms:
        for k in (1, 2, 4):
            mark(sx(k, dx), S[f'{a}-k{k}']['requester'], c, sq, side, -8 if side < 0 else 18)
    mark(sx(0), S['oneshot']['requester'], mut, False, 1, -8)
    x = L
    for name, c, sq in (('interview with topic checklist', acc, False), ('plain interview', alt, True), ('one-shot, no interview', mut, False)):
        o.append(f'<rect x="{x+2}" y="17" width="12" height="12" fill="{c}"/>' if sq else f'<circle cx="{x+8}" cy="23" r="6.5" fill="{c}"/>')
        o.append(f'<text x="{x+22}" y="28" fill="{ink}" font-size="14">{name}</text>')
        x += 46 + 7.1 * len(name)
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#c2570c')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#fb923c')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
