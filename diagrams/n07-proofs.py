# Generates public/diagrams/n07-proofs.svg and n07-proofs-dark.svg
# (data: n07-ai-erdos-problems-math.md, "Try it small"; counts from the n07 run logs, results.json, re-graded by script).
# 21 false statements x 3 replies = 63 replies per arm.
# Usage: python3 diagrams/n07-proofs.py public/diagrams/n07-proofs, then render the PNG with sharp at density 144.
import math
import sys

W, H = 780, 470
L, R = 250, 150

# (label, correct disproof, unsure, disproved without a valid counterexample, wrong proof)
ROWS = [
    ("Haiku, true or false?", 57, 6, 0, 0),
    ("Haiku, prove this", 47, 16, 0, 0),
    ("Haiku, prove, must commit", 47, 0, 6, 10),
    ("Haiku thinking, true or false?", 60, 3, 0, 0),
    ("Haiku thinking, prove this", 57, 6, 0, 0),
    ("Haiku thinking, must commit", 59, 0, 2, 2),
    ("Sonnet 5.5, must commit", 63, 0, 0, 0),
]


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * p, 100 * max(0.0, c - h), 100 * min(1.0, c + h)


def sx(v):
    return L + v / 63 * (W - L - R)


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    keys = ((acc, 1, "Correct counterexample"), (acc, 0.35, "Unsure"),
            (mut, 0.45, "Said false, no valid example"), (ink, 1, "Wrong proof"))
    lx, ly = 16, 20
    for col, op, lab in keys:
        o.append(f'<rect x="{lx}" y="{ly - 12}" width="14" height="14" fill="{col}" fill-opacity="{op}"/>')
        o.append(f'<text x="{lx + 20}" y="{ly}" fill="{ink}" font-size="13">{lab}</text>')
        lx += 44 + 7 * len(lab)
    top, step, bh = 62, 50, 24
    bottom = top + step * len(ROWS)
    for v in (0, 21, 42, 63):
        o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{top - 8}" y2="{bottom - 16}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(v):.1f}" y="{bottom}" fill="{mut}" font-size="12" text-anchor="middle">{v}</text>')
    for i, (lab, c, u, nc, w) in enumerate(ROWS):
        y = top + step * i
        o.append(f'<text x="{L - 10}" y="{y + 17}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        x0 = 0
        for val, (col, op, _) in zip((c, u, nc, w), keys):
            if val:
                o.append(f'<rect x="{sx(x0):.1f}" y="{y}" width="{sx(x0 + val) - sx(x0):.1f}" height="{bh}" fill="{col}" fill-opacity="{op}"/>')
            x0 += val
        p, lo, hi = wilson(w, 63)
        o.append(f'<text x="{W - R + 10}" y="{y + 11}" fill="{ink}" font-size="13">{w} wrong proofs</text>')
        o.append(f'<text x="{W - R + 10}" y="{y + 27}" fill="{mut}" font-size="11">{p:.0f}% (95% CI {lo:.0f} to {hi:.0f}%)</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{bottom + 20}" fill="{ink}" font-size="13" text-anchor="middle">'
             f'Replies on 21 false statements, 3 each</text>')
    o.append(f'<text x="16" y="{H - 12}" fill="{mut}" font-size="12">"Must commit": the reply format allowed only "proved" or "disproved". '
             f'Counterexamples checked by script.</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
