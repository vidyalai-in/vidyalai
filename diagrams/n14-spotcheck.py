# Generates public/diagrams/n14-spotcheck.svg and n14-spotcheck-dark.svg
# (data: n14-frontier-models-november-2026.md, "Try it small"). Counts from the n14 run logs
# (scratch folder n14/runs/*.jsonl, summarized in n14/results/spotcheck.json by scripts/analyze.py).
# Usage: python3 diagrams/n14-spotcheck.py public/diagrams/n14-spotcheck, then render the PNG with sharp at density 144.
import math
import sys

W, H = 780, 520
L, R = 250, 60
X0, X1 = 0.0, 100.0

# (label, thinking off?, correct replies, replies), from results/spotcheck.json
HAIKU = [
    ("low effort, thinking off", True, 126, 360),
    ("same, working shown in reply", True, 346, 360),
    ("low effort, adaptive thinking", False, 343, 360),
    ("medium effort, adaptive", False, 357, 360),
    ("high effort, adaptive", False, 358, 360),
    ("max effort, adaptive", False, 120, 120),
]
SONNET = [
    ("low effort, thinking off", True, 146, 360),
    ("same, working shown in reply", True, 119, 120),
    ("low effort, adaptive thinking", False, 86, 120),
    ("high effort, adaptive", False, 117, 120),
]


def sx(v):
    return L + (v - X0) / (X1 - X0) * (W - L - R)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * p, 100 * max(0.0, c - h), 100 * min(1.0, c + h)


def panel(o, rows, top, title, th):
    ink, mut, grid, acc, surf, acc2 = th
    o.append(f'<text x="16" y="{top}" fill="{ink}" font-size="15" font-weight="bold">{title}</text>')
    y0, step = top + 24, 34
    bottom = y0 + step * len(rows)
    for v in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{y0 - 8}" y2="{bottom - 12}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(v):.1f}" y="{bottom + 4}" fill="{mut}" font-size="12" text-anchor="middle">{v}%</text>')
    for i, (lab, off, k, n) in enumerate(rows):
        y = y0 + step * i + 6
        p, lo, hi = wilson(k, n)
        col = acc2 if off else acc
        o.append(f'<text x="{L - 12}" y="{y + 5}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        o.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{y}" y2="{y}" stroke="{mut}" stroke-width="2.5"/>')
        for e in (lo, hi):
            o.append(f'<line x1="{sx(e):.1f}" x2="{sx(e):.1f}" y1="{y - 6}" y2="{y + 6}" stroke="{mut}" stroke-width="2"/>')
        o.append(f'<circle cx="{sx(p):.1f}" cy="{y}" r="6" fill="{col}" stroke="{surf}" stroke-width="2"/>')
        tx, anchor = sx(hi) + 10, "start"
        if tx > W - 70:
            tx, anchor = sx(lo) - 14, "end"
        o.append(f'<text x="{tx:.1f}" y="{y + 5}" fill="{ink}" font-size="12" text-anchor="{anchor}">{p:.1f}% ({k}/{n})</text>')
    return bottom + 30


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    nxt = panel(o, HAIKU, 28, "Claude Haiku 5.5: share of programs answered correctly", th)
    end = panel(o, SONNET, nxt + 8, "Claude Sonnet 5.5", th)
    o.append(f'<text x="16" y="{end}" fill="{mut}" font-size="12">120 programs written for this test; answer key by '
             f'running them. Orange: thinking off.</text>')
    o.append(f'<text x="16" y="{end + 18}" fill="{mut}" font-size="12">Bars: 95% Wilson intervals over replies. '
             f'Unless marked, the reply is JSON with the answer only.</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
