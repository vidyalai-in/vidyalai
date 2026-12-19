# Generates public/diagrams/s14-map-effect.svg and s14-map-effect-dark.svg from the two Part 14 demo summaries.
# Usage: python3 diagrams/s14-map-effect.py SUMMARY.json SUMMARY_DISGUISED.json public/diagrams/s14-map-effect
# then render the PNG with sharp at density 144.
import json
import sys
D = {**json.load(open(sys.argv[1]))["arms"], **json.load(open(sys.argv[2]))["arms"]}
ROWS = [("SymPy as it is", None), ("none", "No map"), ("map", "Map"), ("area", "Map + area notes"),
        ("SymPy with folders renamed", None), ("dis_none", "No map"), ("dis_map", "Map")]
PANELS = [("first_step", "Tool calls to the first correct file", 1, "{:.1f}"),
          ("context_tokens", "Input tokens per run, in thousands", 1e-3, "{:,.0f}")]
W, PH, L, R = 720, 262, 160, 80
H = PH * len(PANELS) + 6


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for i, (key, title, k, fmt) in enumerate(PANELS):
        y = i * PH + 8
        top = max(D[a][key]["ci"][1] for a, n in ROWS if n) * k
        sx = lambda v: L + v / top * (W - L - R)
        o.append(f'<text x="16" y="{y+18}" fill="{ink}" font-size="18" font-weight="bold">{title}</text>')
        y += 28
        for a, name in ROWS:
            if name is None:
                o.append(f'<text x="16" y="{y+19}" fill="{mut}" font-size="15">{a}</text>')
                o.append(f'<line x1="16" x2="{W-16}" y1="{y+25}" y2="{y+25}" stroke="{grid}" stroke-width="1"/>')
                y += 30
                continue
            m, (lo, hi) = D[a][key]["mean"] * k, (v * k for v in D[a][key]["ci"])
            o.append(f'<text x="{L-10}" y="{y+18}" fill="{ink}" font-size="15" text-anchor="end">{name}</text>')
            o.append(f'<rect x="{L}" y="{y+2}" width="{sx(m)-L:.1f}" height="23" fill="{mut if name == "No map" else acc}"/>')
            if hi > lo:
                o.append(f'<path d="M{sx(lo):.1f} {y+13.5}H{sx(hi):.1f}M{sx(lo):.1f} {y+8}v11M{sx(hi):.1f} {y+8}v11" stroke="{ink}" stroke-width="2" fill="none"/>')
            o.append(f'<text x="{sx(hi)+8:.1f}" y="{y+19}" fill="{ink}" font-size="15">{fmt.format(m)}</text>')
            y += 30
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[3] + '.svg', 'w').write(svg(light))
open(sys.argv[3] + '-dark.svg', 'w').write(svg(dark))
