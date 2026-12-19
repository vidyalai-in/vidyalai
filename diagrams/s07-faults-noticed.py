# Generates public/diagrams/s07-faults-noticed.svg and s07-faults-noticed-dark.svg.
# Data: the "haiku/..." blocks of s07/summary.json in the lab (python s07_analyze.py), passed as the second argument.
# Usage: python3 diagrams/s07-faults-noticed.py public/diagrams/s07-faults-noticed <summary.json>, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[2]))
ROWS = [("Short ticket only", "haiku/ticket"), ("Ticket + intent, spec or plan", "haiku/written"), ("Every rule written down", "haiku/all rules")]
PANELS = [("Faults in changed lines", "noticed by the agent's tests", "score"), ("Rules of the request", "missed by the code", "facts_missed")]
W, L, GAP, PW, T, RH = 780, 218, 44, 244, 62, 46
H = T + RH * len(ROWS) + 34
def svg(th):
    ink, mut, grid, acc, surf, bad = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for p, (title, sub, key) in enumerate(PANELS):
        x0 = L + p * (PW + GAP); sx = lambda v: x0 + v * (PW - 8); c = bad if p else acc
        o.append(f'<text x="{x0}" y="22" fill="{ink}" font-size="14" font-weight="bold">{title}</text><text x="{x0}" y="42" fill="{mut}" font-size="13">{sub}</text>')
        for v in (0, .5, 1):
            o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{T - 8}" y2="{H - 30}" stroke="{grid}" stroke-width="1"/><text x="{sx(v):.1f}" y="{H - 10}" fill="{mut}" font-size="13" text-anchor="middle">{v:.0%}</text>')
        for i, (name, k) in enumerate(ROWS):
            y = T + i * RH; d = S[k][key]; m = y + 26
            if not p: o.append(f'<text x="14" y="{m + 1}" fill="{ink}" font-size="14">{name}</text>')
            o.append(f'<rect x="{sx(0):.1f}" y="{y + 18}" width="{max(sx(d["share"]) - sx(0), 1):.1f}" height="16" rx="3" fill="{c}"/>')
            o.append(f'<path d="M{sx(d["lo"]):.1f} {m}H{sx(d["hi"]):.1f}M{sx(d["lo"]):.1f} {m - 5}v10M{sx(d["hi"]):.1f} {m - 5}v10" stroke="{ink}" stroke-width="1.6" fill="none"/>')
            o.append(f'<text x="{sx(0) + 2:.1f}" y="{y + 13}" fill="{ink}" font-size="13">{100 * d["share"]:.0f}%</text>')
    return "\n".join(o + ["</svg>"])
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#b93815')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#f97352')
open(sys.argv[1] + '.svg', 'w').write(svg(light)); open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
