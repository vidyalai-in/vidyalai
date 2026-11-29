# Generates public/diagrams/n07-search.svg and n07-search-dark.svg
# (data: n07-ai-erdos-problems-math.md, "Try it small"; from the n07 run logs, results.json).
# Mean largest valid Sidon set found per run (20 runs each), with 95% bootstrap intervals; dashed line = known optimum.
# Usage: python3 diagrams/n07-search.py public/diagrams/n07-search, then render the PNG with sharp at density 144.
import sys

W, H = 780, 430
L, R, GAP = 210, 16, 14
NS = (50, 100, 200, 400)
OPT = {50: 9, 100: 12, 200: 17, 400: 23}
SPAN = 8  # each panel shows optimum - 8 .. optimum

# label -> {n: (mean, lo, hi, runs at the optimum)}
ROWS = [
    ("Random greedy, 30 s", {50: (9.0, 9.0, 9.0, 20), 100: (12.0, 12.0, 12.0, 20), 200: (15.0, 15.0, 15.0, 0), 400: (19.35, 19.15, 19.55, 0)}),
    ("Local search, 30 s", {50: (9.0, 9.0, 9.0, 20), 100: (11.95, 11.85, 12.0, 19), 200: (15.0, 15.0, 15.0, 0), 400: (19.5, 19.3, 19.7, 0)}),
    ("Haiku, round 1 only", {50: (8.1, 8.0, 8.25, 2), 100: (11.25, 11.1, 11.45, 5), 200: (14.85, 14.35, 15.4, 3), 400: (18.8, 16.5, 20.45, 3)}),
    ("Haiku, 5 rounds", {50: (8.85, 8.7, 9.0, 17), 100: (11.95, 11.85, 12.0, 19), 200: (16.85, 16.7, 17.0, 17), 400: (22.75, 22.4, 23.0, 17)}),
    ("Haiku thinking, round 1", {50: (8.0, 8.0, 8.0, 0), 100: (11.95, 11.85, 12.0, 19), 200: (16.5, 16.3, 16.7, 10), 400: (22.95, 22.85, 23.0, 19)}),
    ("Haiku thinking, 5 rounds", {50: (9.0, 9.0, 9.0, 20), 100: (12.0, 12.0, 12.0, 20), 200: (17.0, 17.0, 17.0, 20), 400: (23.0, 23.0, 23.0, 20)}),
]


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    pw = (W - L - R - GAP * 3) / 4
    top, step = 62, 52
    bottom = top + step * len(ROWS)
    for j, n in enumerate(NS):
        x0 = L + j * (pw + GAP)
        lo_v = OPT[n] - SPAN

        def sx(v):
            return x0 + (v - lo_v) / SPAN * pw
        o.append(f'<text x="{x0 + pw / 2:.1f}" y="24" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">n = {n}</text>')
        o.append(f'<text x="{x0 + pw / 2:.1f}" y="42" fill="{mut}" font-size="12" text-anchor="middle">optimum {OPT[n]}</text>')
        for v in (OPT[n] - 6, OPT[n] - 3, OPT[n]):
            o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{top - 8}" y2="{bottom - 14}" stroke="{grid}" stroke-width="1"/>')
            o.append(f'<text x="{sx(v):.1f}" y="{bottom + 2}" fill="{mut}" font-size="12" text-anchor="middle">{v}</text>')
        o.append(f'<line x1="{sx(OPT[n]):.1f}" x2="{sx(OPT[n]):.1f}" y1="{top - 8}" y2="{bottom - 14}" stroke="{mut}" stroke-width="1.5" stroke-dasharray="4 4"/>')
        for i, (lab, d) in enumerate(ROWS):
            y = top + step * i + 10
            m, lo, hi, k = d[n]
            if hi > lo:
                o.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{y}" y2="{y}" stroke="{mut}" stroke-width="2.5"/>')
            o.append(f'<circle cx="{sx(m):.1f}" cy="{y}" r="6" fill="{acc}" stroke="{surf}" stroke-width="2"/>')
            o.append(f'<text x="{x0 + 4:.1f}" y="{y + 21}" fill="{mut}" font-size="11">{k}/20 at optimum</text>')
    for i, (lab, _) in enumerate(ROWS):
        y = top + step * i + 10
        o.append(f'<text x="{L - 12}" y="{y + 5}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{bottom + 22}" fill="{ink}" font-size="13" text-anchor="middle">Largest valid Sidon set found in 1..n</text>')
    o.append(f'<text x="16" y="{H - 12}" fill="{mut}" font-size="12">Dots: mean over 20 runs. Bars: 95% bootstrap intervals. '
             f'Dashed line: known optimum (OEIS A143824).</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
