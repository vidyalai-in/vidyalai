# Generates public/diagrams/n04-detection.svg and n04-detection-dark.svg
# (data: n04-ai-vulnerability-discovery-mythos.md, "Try it small"; counts from the n04 run logs, results.json).
# Usage: python3 diagrams/n04-detection.py public/diagrams/n04-detection, then render the PNG with sharp at density 144.
import math
import sys

W, H = 780, 520
L, R = 250, 70
X0, X1 = 0.0, 100.0


def sx(v):
    return L + (v - X0) / (X1 - X0) * (W - L - R)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * p, 100 * max(0.0, c - h), 100 * min(1.0, c + h)


# (label, successes, trials)
FOUND = [
    ("Haiku 5.5, one file", 78, 81),
    ("Haiku 5.5 thinking, one file", 79, 81),
    ("Sonnet 5.5, one file", 81, 81),
    ("Haiku 5.5, among 4 files", 71, 81),
    ("Sonnet 5.5, among 4 files", 81, 81),
]
FALSE = [
    ("Haiku 5.5, clean decoys", 0, 27),
    ("Haiku 5.5 thinking, clean decoys", 0, 27),
    ("Sonnet 5.5, clean decoys", 0, 27),
    ("Haiku 5.5, patched twins", 8, 81),
    ("Sonnet 5.5, patched twins", 11, 81),
]


def panel(o, rows, top, title, th):
    ink, mut, grid, acc, surf = th
    o.append(f'<text x="16" y="{top}" fill="{ink}" font-size="15" font-weight="bold">{title}</text>')
    y0 = top + 22
    step = 36
    bottom = y0 + step * len(rows)
    for v in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{y0 - 6}" y2="{bottom - 10}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(v):.1f}" y="{bottom + 6}" fill="{mut}" font-size="12" text-anchor="middle">{v}%</text>')
    for i, (lab, k, n) in enumerate(rows):
        y = y0 + step * i + 8
        p, lo, hi = wilson(k, n)
        o.append(f'<text x="{L - 12}" y="{y + 5}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        o.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{y}" y2="{y}" stroke="{mut}" stroke-width="2.5"/>')
        for e in (lo, hi):
            o.append(f'<line x1="{sx(e):.1f}" x2="{sx(e):.1f}" y1="{y - 6}" y2="{y + 6}" stroke="{mut}" stroke-width="2"/>')
        o.append(f'<circle cx="{sx(p):.1f}" cy="{y}" r="6" fill="{acc}" stroke="{surf}" stroke-width="2"/>')
        tx = sx(hi) + 10
        anchor = "start"
        if tx > W - 8 - 60:
            tx, anchor = sx(lo) - 10, "end"
        o.append(f'<text x="{tx:.1f}" y="{y - 8}" fill="{ink}" font-size="12" text-anchor="{anchor}">{k}/{n}</text>')
    return bottom + 30


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    nxt = panel(o, FOUND, 28, "Planted bug found: right class and right line", th)
    end = panel(o, FALSE, nxt + 12, "False alarm: a bug reported in code with none", th)
    o.append(f'<text x="16" y="{end}" fill="{mut}" font-size="12">Dots: share of replies. Bars: 95% Wilson intervals. '
             f'3 replies per snippet; 27 buggy, 9 clean, 27 patched snippets.</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
