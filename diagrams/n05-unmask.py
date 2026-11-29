# Generates public/diagrams/n05-unmask.svg and n05-unmask-dark.svg (data: n05-diffusion-language-models.md).
# Data: diagrams/n05-unmask.json (one demo answer, the pass at which each token was committed).
# Usage: python3 diagrams/n05-unmask.py public/diagrams/n05-unmask, then render the PNG with sharp at density 144.
import json, os, sys
from xml.sax.saxutils import escape

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'n05-unmask.json')))
W = 780
L, R = 24, 24
CW, LH, FS = 7.9, 30, 13      # px per character, line height, font size
MAXPASS = 32


def mix(c1, c2, f):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(x + (y - x) * f) for x, y in zip(a, b))


def lum(c):
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def layout(panel):
    """Place tokens left to right, wrapping at the panel width; returns boxes."""
    x, line, boxes = L, 0, []
    for tok, p in zip(panel['tokens'], panel['commit_pass']):
        nl = '\n' in tok
        t = tok.replace('\n', '').strip(' ') if tok.strip() else tok
        lead = tok.startswith(' ')
        if lead:
            x += CW * 0.6
        if t:
            w = max(len(t) * CW + 6, 12)
            if x + w > W - R:
                x, line = L, line + 1
            boxes.append((x, line, w, t, p))
            x += w + 1
        if nl:
            x, line = L, line + 1
    return boxes, line + 1


def svg(th):
    ink, mut, grid, acc, surf = th
    lo_c, hi_c = (mix(surf, acc, 0.12), acc)
    panels = D['panels']
    lay = [layout(p) for p in panels]
    H = 70 + sum(60 + n * LH for _, n in lay) + 70
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    o.append(f'<text x="{L}" y="30" fill="{ink}" font-size="16" font-weight="bold">{escape(D["title"])}</text>')
    o.append(f'<text x="{L}" y="52" fill="{mut}" font-size="13">{escape(D["subtitle"])}</text>')
    y0 = 70
    for (boxes, n), p in zip(lay, panels):
        o.append(f'<text x="{L}" y="{y0+30}" fill="{ink}" font-size="15" font-weight="bold">{escape(p["label"])}</text>')
        top = y0 + 46
        for x, line, w, t, ps in boxes:
            f = (ps - 1) / (MAXPASS - 1)
            fill = mix(lo_c, hi_c, f)
            tc = '#0b1a33' if lum(fill) > 0.5 else '#ffffff'
            yy = top + line * LH
            o.append(f'<rect x="{x:.1f}" y="{yy}" width="{w:.1f}" height="{LH-6}" rx="3" fill="{fill}"/>')
            o.append(f'<text x="{x+w/2:.1f}" y="{yy+17}" fill="{tc}" font-size="{FS}" font-family="Menlo,Consolas,monospace" text-anchor="middle">{escape(t)}</text>')
        y0 = top + n * LH + 14
    # legend
    gx, gw, gy = L + 150, 300, y0 + 18
    o.append(f'<text x="{L}" y="{gy+13}" fill="{ink}" font-size="13">Committed at pass</text>')
    for i in range(60):
        o.append(f'<rect x="{gx + i*gw/60:.1f}" y="{gy}" width="{gw/60+0.5:.1f}" height="16" fill="{mix(lo_c, hi_c, i/59)}"/>')
    o.append(f'<text x="{gx}" y="{gy+34}" fill="{mut}" font-size="12" text-anchor="middle">1</text>')
    o.append(f'<text x="{gx+gw/2}" y="{gy+34}" fill="{mut}" font-size="12" text-anchor="middle">16</text>')
    o.append(f'<text x="{gx+gw}" y="{gy+34}" fill="{mut}" font-size="12" text-anchor="middle">32</text>')
    o.append('</svg>')
    return '\n'.join(o), H


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light)[0])
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark)[0])
