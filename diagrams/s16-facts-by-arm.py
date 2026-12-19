# Generates public/diagrams/s16-facts-by-arm.svg and -dark.svg from the Part 16 demo's summary.json.
# Usage: python3 diagrams/s16-facts-by-arm.py <summary.json> public/diagrams/s16-facts-by-arm
# then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))['haiku']['arms']
ROWS = (('oneshot', 'Ticket only'), ('intent', 'Interview'), ('intent-review', 'Interview, review'), ('full', 'Full loop'))
CRS = (('cr13', 'Delete a member', 10), ('cr14', 'One payment', 10), ('cr15', 'Lend equipment', 9), ('cr16', 'Titles to buy', 9))
W, H = 780, 330; L, T = 164, 62; CW, CH = 116, 52
def svg(th):
    ink, mut, grid, acc, surf, alt = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for i, (c, name, n) in enumerate(CRS):
        x = L + i * CW + CW / 2
        o.append(f'<text x="{x}" y="{T-28}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">{name}</text>')
        o.append(f'<text x="{x}" y="{T-10}" fill="{mut}" font-size="13" text-anchor="middle">{n} rules</text>')
    o.append(f'<text x="{W-70}" y="{T-28}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Price per change</text>')
    o.append(f'<text x="{W-70}" y="{T-10}" fill="{mut}" font-size="13" text-anchor="middle">list-price estimate</text>')
    for j, (a, label) in enumerate(ROWS):
        y = T + j * CH; s = S[a]
        o.append(f'<line x1="16" x2="{W-16}" y1="{y}" y2="{y}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="16" y="{y+CH/2+5}" fill="{ink}" font-size="14">{label}</text>')
        for i, (c, _, n) in enumerate(CRS):
            v = s['per_request'][c]; x0, w = L + i * CW + 10, CW - 20
            o.append(f'<rect x="{x0}" y="{y+30}" width="{w}" height="9" rx="4" fill="{grid}"/>')
            o.append(f'<rect x="{x0}" y="{y+30}" width="{w*v/n:.1f}" height="9" rx="4" fill="{alt if a == "oneshot" else acc}"/>')
            o.append(f'<text x="{x0+w/2}" y="{y+23}" fill="{ink}" font-size="15" text-anchor="middle">{v:.1f}</text>')
        o.append(f'<text x="{W-70}" y="{y+CH/2+6}" fill="{ink}" font-size="16" text-anchor="middle">${s["usd"]:.3f}</text>')
    y = T + len(ROWS) * CH
    o.append(f'<line x1="16" x2="{W-16}" y1="{y}" y2="{y}" stroke="{grid}" stroke-width="1"/>')
    o.append(f'<text x="16" y="{y+26}" fill="{mut}" font-size="13">Rules whose hidden test passed, averaged over three runs. Claude Haiku 5.5.</text>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#c2570c')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#fb923c')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
