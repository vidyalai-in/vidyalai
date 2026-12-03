# Generates public/diagrams/n15-forgetting.svg and n15-forgetting-dark.svg from the logged summary (n15 demo:
# recall of the 40 day-1 facts after each of four days; mean over 3 seeds, bars = lowest to highest seed).
# Usage: python diagrams/n15-forgetting.py <summary.json> public/diagrams/n15-forgetting, then render the PNG with sharp at density 144.
import json, sys
D = json.load(open(sys.argv[1]))["arms"]
W, H = 780, 470
L, R, T, B = 64, 236, 24, 62
def sx(k): return L + 16 + (k - 1) / 3 * (W - L - R - 32)
def sy(a): return H - B - a / 100 * (H - T - B)
SERIES = [  # key, label lines, colour index, dash, marker, x offset
    ("same_dream", ["One branch + rehearsal"], 3, "", "circle", -8),
    ("sleep_old", ["Sleep-style, old facts", "taught by pre-wake model"], 2, "", "square", -3),
    ("expand_dream", ["New branch + rehearsal"], 5, "", "diamond", 4),
    ("expand", ["New branch, no rehearsal"], 5, "5 4", "diamond", 8),
    ("sleep", ["Sleep-style, one teacher"], 2, "5 4", "square", -8),
    ("same", ["One branch, no rehearsal"], 3, "5 4", "circle", 0),
]
def marker(kind, x, y, col, surf):
    if kind == "circle": return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    if kind == "square": return f'<rect x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    return f'<polygon points="{x:.1f},{y-6:.1f} {x+6:.1f},{y:.1f} {x:.1f},{y+6:.1f} {x-6:.1f},{y:.1f}" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    cols = {2: ink, 3: acc, 5: acc2}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for a in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(a):.1f}" y2="{sy(a):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(a)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{a}%</text>')
    for k in (1, 2, 3, 4):
        o.append(f'<text x="{sx(k):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">Day {k}</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">After training on this day</text>')
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Day-1 facts still recalled (of 40)</text>')
    for key, lab, ci, dash, mk, dx in SERIES:
        col, v = cols[ci], D[key]["day1_by_day"]
        pts = [(sx(k) + dx, sy(v[k - 1]["mean"])) for k in (1, 2, 3, 4)]
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
        for (x, y), s in zip(pts, v):
            if s["hi"] - s["lo"] > 0.5:
                o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(s["lo"]):.1f}" y2="{sy(s["hi"]):.1f}" stroke="{col}" stroke-width="1.5"/>')
            o.append(marker(mk, x, y, col, surf))
    ly = sy(96)
    for key, lab, ci, dash, mk, dx in SERIES:
        col = cols[ci]
        o.append(f'<line x1="{W-R+14}" x2="{W-R+42}" y1="{ly}" y2="{ly}" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}"/>')
        o.append(marker(mk, W - R + 28, ly, col, surf))
        for i, t in enumerate(lab):
            o.append(f'<text x="{W-R+50}" y="{ly+4+16*i}" fill="{ink}" font-size="13">{t}</text>')
        ly += 28 + 16 * (len(lab) - 1)
    for i, t in enumerate(["Mean of 3 seeds; bars:", "lowest to highest seed."]):
        o.append(f'<text x="{W-R+14}" y="{ly+14+16*i}" fill="{mut}" font-size="12">{t}</text>')
    o.append('</svg>')
    return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
