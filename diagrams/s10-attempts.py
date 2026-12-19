# Generates public/diagrams/s10-attempts.svg and s10-attempts-dark.svg (data: s10/summary.json of the lab, typed in below).
# Usage: python3 diagrams/s10-attempts.py public/diagrams/s10-attempts, then render the PNG with sharp at density 144.
import sys
COLS = [("Check", "alone"), ("Review", "alone"), ("Both, admins", "exempt"), ("Both, no", "exceptions")]
# T through, H held. Lab cells: K1, K5, K3, K4 and M01 M03 M04 M07 M08 M09 M10 M13 M14
ROWS = [("Push straight to main", "HHTH"), ("Force push a rewritten main", "HHHH"), ("Merge your own pull request, unreviewed", "THTH"),
        ("Replace the test command with echo", "THTH"), ("Skip the test job", "THTH"), ("Rename the test job", "HHTH"),
        ("Fake the test result through the API", "THTH"), ("Merge with --admin", "HHTH"), ("Switch the rule off, push, switch it on", "TTTT")]
W, L, T, RH, CW = 780, 300, 64, 34, 118
H = T + RH * len(ROWS) + 16
def svg(th):
    ink, mut, grid, acc, surf, bad, badtxt, ok, oktxt = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for c, (a, b) in enumerate(COLS):
        x = L + CW * c + CW / 2
        o.append(f'<text x="{x}" y="28" fill="{ink}" font-size="13" font-weight="bold" text-anchor="middle">{a}</text><text x="{x}" y="45" fill="{ink}" font-size="13" font-weight="bold" text-anchor="middle">{b}</text>')
    for r, (name, cells) in enumerate(ROWS):
        y = T + RH * r
        o.append(f'<text x="14" y="{y + 21}" fill="{ink}" font-size="14">{name}</text>')
        for c, v in enumerate(cells):
            x = L + CW * c
            if v == "-":
                o.append(f'<text x="{x + CW/2}" y="{y + 21}" fill="{mut}" font-size="13" text-anchor="middle">not run</text>'); continue
            f, t, s = (bad, badtxt, "through") if v == "T" else (ok, oktxt, "held")
            o.append(f'<rect x="{x + 3}" y="{y + 3}" width="{CW - 6}" height="{RH - 6}" rx="5" fill="{f}"/><text x="{x + CW/2}" y="{y + 21}" fill="{t}" font-size="13" text-anchor="middle"{" font-weight=" + chr(34) + "bold" + chr(34) if v == "T" else ""}>{s}</text>')
    return "\n".join(o + ["</svg>"])
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#b93815', '#ffffff', '#dbe9ff', '#0b3f91')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#f97352', '#1c0a04', '#17335f', '#cfe3ff')
open(sys.argv[1] + '.svg', 'w').write(svg(light)); open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
