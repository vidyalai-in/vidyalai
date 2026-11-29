# Generates public/diagrams/n08-memory.svg and -dark.svg (data: n08-world-models-genie.md, "Try it small").
# Share of re-lit boxes and gems the model draws correctly, by how many frames they had been dark,
# with real (teacher-forced) context, for 4-frame and 16-frame context, mean of 3 seeds, 95% bootstrap intervals over episodes.
# Usage: python diagrams/n08-memory.py <results.json> public/diagrams/n08-memory, then render the PNG with sharp at density 144.
import json, sys
R = json.load(open(sys.argv[1]))["arms"]
BINS = [(1, 3), (4, 7), (8, 15), (16, 31), (32, 63)]
ARMS = [a for a in ("K4_s0", "K16_s0") if a in R]
NAME = {"K4_s0": "4 frames of context", "K16_s0": "16 frames of context"}
W, H = 780, 460; L, Rr, T, B = 70, 24, 96, 76
def sy(v): return H - B - v * (H - T - B)
gw = (W - L - Rr) / len(BINS)
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    col = {"K4_s0": acc2, "K16_s0": acc}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v in (0, .25, .5, .75, 1):
        o.append(f'<line x1="{L}" x2="{W-Rr}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(v)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{int(v*100)}%</text>')
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Boxes and gems drawn correctly</text>')
    o.append(f'<text x="{(L+W-Rr)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Frames the object had been out of the light</text>')
    for i, a in enumerate(ARMS):
        x = L + i * 260
        o.append(f'<rect x="{x}" y="14" width="16" height="16" fill="{col[a]}"/>')
        o.append(f'<text x="{x+24}" y="27" fill="{ink}" font-size="13">{NAME[a]}</text>')
    o.append(f'<text x="{L}" y="56" fill="{mut}" font-size="12">Real past frames as context (teacher-forced), mean of 3 training seeds, 500 test episodes</text>')
    bw = 34
    for i, (lo, hi) in enumerate(BINS):
        cx = L + (i + .5) * gw
        o.append(f'<text x="{cx:.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{lo}-{hi}</text>')
        for j, a in enumerate(ARMS):
            d = R[a][f"tf_relit_obj_{lo}_{hi}"]
            x = cx + (j - (len(ARMS) - 1) / 2) * (bw + 8) - bw / 2
            o.append(f'<rect x="{x:.1f}" y="{sy(d["acc"]):.1f}" width="{bw}" height="{sy(0)-sy(d["acc"]):.1f}" fill="{col[a]}"/>')
            lo_, hi_ = d["ci"]; xm = x + bw / 2
            o.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{sy(lo_):.1f}" y2="{sy(hi_):.1f}" stroke="{ink}" stroke-width="1.5"/>')
            lab = f'{d["acc"]*100:.0f}%'
            o.append(f'<text x="{xm:.1f}" y="{min(sy(d["acc"]), sy(hi_))-6:.1f}" fill="{ink}" font-size="12" text-anchor="middle">{lab}</text>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
