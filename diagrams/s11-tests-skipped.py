# Generates public/diagrams/s11-tests-skipped.svg and s11-tests-skipped-dark.svg (data: s11/tia/results.json of the lab, typed in below).
# Usage: python3 diagrams/s11-tests-skipped.py public/diagrams/s11-tests-skipped, then render the PNG with sharp at density 144.
import sys
RULES = ["Function and full (the script)", "File", "Function", "Edited test files only"]
# share of test executions skipped, 95% interval over commits, seeded faults missed, faults the full suite noticed
DATA = [("Click: one shared core", [(37.8, 30.4, 45.2, 0, 129), (47.7, 41.2, 54.3, 0, 129), (57.2, 50.5, 63.8, 0, 129), (89.4, 86.1, 92.3, 27, 129)]),
        ("boltons: independent modules", [(50.4, 42.5, 58.3, 0, 111), (75.8, 69.4, 81.9, 0, 111), (77.3, 70.8, 83.3, 0, 111), (95.4, 92.9, 97.5, 20, 111)])]
W, L, R, RH, GH = 780, 232, 130, 34, 34
H = 34 + sum(GH + RH * 4 for _ in DATA) + 58
sx = lambda v: L + v / 100 * (W - L - R)
def svg(th):
    ink, mut, grid, acc, surf, bad = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    bottom = H - 50
    for v in range(0, 101, 25):
        o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="34" y2="{bottom}" stroke="{grid}" stroke-width="1"/><text x="{sx(v):.1f}" y="{bottom + 18}" fill="{mut}" font-size="13" text-anchor="middle">{v}%</text>')
    o.append(f'<text x="{W - 12}" y="22" fill="{ink}" font-size="13" font-weight="bold" text-anchor="end">Faults missed</text>')
    o.append(f'<text x="{(sx(0) + sx(100)) / 2:.1f}" y="{H - 10}" fill="{ink}" font-size="14" text-anchor="middle">Tests skipped over 150 commits</text>')
    y = 34
    for name, rows in DATA:
        o.append(f'<text x="14" y="{y + 23}" fill="{ink}" font-size="14" font-weight="bold">{name}</text>'); y += GH
        for rule, (v, lo, hi, miss, n) in zip(RULES, rows):
            c = bad if miss else acc; m = y + RH / 2
            o.append(f'<text x="14" y="{m + 5:.1f}" fill="{ink}" font-size="14">{rule}</text>')
            o.append(f'<rect x="{sx(0):.1f}" y="{y + 7}" width="{sx(v) - sx(0):.1f}" height="{RH - 14}" rx="3" fill="{c}"/>')
            o.append(f'<path d="M{sx(lo):.1f} {m}H{sx(hi):.1f}M{sx(lo):.1f} {m - 5}v10M{sx(hi):.1f} {m - 5}v10" stroke="{ink}" stroke-width="1.6" fill="none"/>')
            o.append(f'<text x="{W - 12}" y="{m + 5:.1f}" fill="{bad if miss else ink}" font-size="14" text-anchor="end"{" font-weight=" + chr(34) + "bold" + chr(34) if miss else ""}>{miss} of {n}</text>')
            y += RH
    return "\n".join(o + ["</svg>"])
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#b93815')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#f97352')
open(sys.argv[1] + '.svg', 'w').write(svg(light)); open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
