# Generates public/diagrams/s11-triage-grid.svg and s11-triage-grid-dark.svg (data: s11/triage/summary.json of the lab, typed in below).
# Usage: python3 diagrams/s11-triage-grid.py public/diagrams/s11-triage-grid, then render the PNG with sharp at density 144.
import sys
COLS = [("Log only", "3 runs"), ("Log, diff and code", "3 runs"), ("Rerun three times", "no model")]
# R right, U unclear, W wrong: one letter per run; the rerun rule gives one answer per case
G = [("The change broke it", [("Wrong late fee", "RUR", "RRR", "R"), ("Renamed headers", "UUU", "RRR", "R"), ("Unordered queue (fails sometimes)", "UUU", "RRR", "W"),
                              ("Calls an unreachable server", "WWW", "RRR", "R"), ("Cache shared between tests", "RUR", "RRR", "R")]),
     ("Flaky test", [("Set order", "RRR", "RRR", "R"), ("Random input", "URR", "RRR", "R"), ("Race between threads", "RRR", "RRR", "R"), ("Real clock", "RUR", "RRR", "W"), ("Port clash", "RRR", "RRR", "W")]),
     ("Build machine", [("Package server not found", "RRR", "RRR", "W"), ("Disk too small", "RRR", "RRR", "W")])]
W, L, T, RH, CW, GH = 780, 262, 60, 30, 170, 30
H = T + sum(GH + RH * len(r) for _, r in G) + 46
def svg(th):
    ink, mut, grid, surf, bad, badtxt, ok, oktxt, unc, unctxt = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    sty = {"R": (ok, oktxt, "right"), "U": (unc, unctxt, "unclear"), "W": (bad, badtxt, "wrong")}
    for c, (a, b) in enumerate(COLS):
        x = L + CW * c + CW / 2
        o.append(f'<text x="{x}" y="26" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">{a}</text><text x="{x}" y="44" fill="{mut}" font-size="13" text-anchor="middle">{b}</text>')
    y = T
    for name, rows in G:
        o.append(f'<text x="14" y="{y + 21}" fill="{mut}" font-size="13" font-weight="bold">{name}</text>'); y += GH
        for label, *cells in rows:
            o.append(f'<text x="14" y="{y + 20}" fill="{ink}" font-size="14">{label}</text>')
            for c, v in enumerate(cells):
                w = (CW - 12) / len(v)
                for k, ch in enumerate(v):
                    f, t, s = sty[ch]; x = L + CW * c + 6 + w * k
                    o.append(f'<rect x="{x + 1.5:.1f}" y="{y + 3}" width="{w - 3:.1f}" height="{RH - 6}" rx="4" fill="{f}"/><text x="{x + w/2:.1f}" y="{y + 19}" fill="{t}" font-size="12" text-anchor="middle">{s}</text>')
            y += RH
    o.append(f'<text x="14" y="{y + 30}" fill="{mut}" font-size="13">Each box is one answer. Haiku 5.5; the rerun rule says "flaky" if any of three reruns passes, and "change" if not.</text>')
    return "\n".join(o + ["</svg>"])
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff', '#b93815', '#ffffff', '#dbe9ff', '#0b3f91', '#e9edf4', '#33415c')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d', '#f97352', '#1c0a04', '#17335f', '#cfe3ff', '#2a3850', '#d5deef')
open(sys.argv[1] + '.svg', 'w').write(svg(light)); open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
