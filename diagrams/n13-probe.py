# Generates public/diagrams/n13-probe.svg and n13-probe-dark.svg from the logged probe and swap results
# (n13 demo, 8-hop problems, 1,000 test problems): for the continuous-thought models of seeds 0 and 2, can thought j
# be read as the node j hops from the start (linear probe, the model's own output layer, nearest token embedding),
# and does the model use it (swap thought j with another problem's: share of answers that follow the swapped-in node)?
# Usage: python diagrams/n13-probe.py <summary.json> public/diagrams/n13-probe, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))
P, M = S["probes"]["latent"], S["modes"]["latent"]
W, H = 780, 480
L, R, T, B = 64, 16, 40, 112
GAP = 40
PW = (W - L - R - GAP) / 2
J = list(range(1, 8))
def sx(panel, j): return L + panel * (PW + GAP) + (j - 1) / 6 * PW
def sy(a): return H - B - a * (H - T - B)
def series(i):
    pos = P["positions"]
    return [("Linear probe on the thought", 3, "", "square", [P["current"][pos[j - 1]]["final"][i] for j in J]),
            ("Model's own output layer", 2, "2 4", "circle", [P["head_readout_acc"][i][j - 1] for j in J]),
            ("Nearest token embedding", 1, "", "triangle", [P["nearest_emb_acc"][i][j - 1] for j in J]),
            ("Swap test: answer follows the swapped-in node", 5, "6 4", "diamond", [M["swap_k8"][str(j - 1)]["follows_donor"][i] for j in J])]
def marker(kind, x, y, col, surf):
    if kind == "circle": return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    if kind == "square": return f'<rect x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    if kind == "diamond": return f'<polygon points="{x:.1f},{y-6:.1f} {x+6:.1f},{y:.1f} {x:.1f},{y+6:.1f} {x-6:.1f},{y:.1f}" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    return f'<polygon points="{x:.1f},{y-6:.1f} {x+6:.1f},{y+5:.1f} {x-6:.1f},{y+5:.1f}" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    cols = {1: mut, 2: ink, 3: acc, 5: acc2}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for panel, (i, title) in enumerate([(0, "Seed 0: right at 8 hops 98.6% of the time"), (2, "Seed 2: right at 8 hops 90.3% of the time")]):
        x0 = L + panel * (PW + GAP)
        if panel == 0:
            o.append(f'<text x="{x0 + PW/2:.1f}" y="{sy(0.66):.1f}" fill="{mut}" font-size="13" text-anchor="middle">All four lines lie between 95% and 100%:</text>')
            o.append(f'<text x="{x0 + PW/2:.1f}" y="{sy(0.66)+18:.1f}" fill="{mut}" font-size="13" text-anchor="middle">each thought reads as its node and is used as one</text>')
        o.append(f'<text x="{x0 + PW/2:.1f}" y="{T-16}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">{title}</text>')
        for a in (0, 0.25, 0.5, 0.75, 1.0):
            o.append(f'<line x1="{x0:.1f}" x2="{x0+PW:.1f}" y1="{sy(a):.1f}" y2="{sy(a):.1f}" stroke="{grid}" stroke-width="1"/>')
            if panel == 0:
                o.append(f'<text x="{L-8}" y="{sy(a)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{int(a*100)}%</text>')
        for j in J:
            o.append(f'<text x="{sx(panel, j):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{j}</text>')
        o.append(f'<text x="{x0 + PW/2:.1f}" y="{H-B+42}" fill="{ink}" font-size="13" text-anchor="middle">Thought j (should hold the node j hops on)</text>')
        for lab, ci, dash, mk, vals in series(i):
            col = cols[ci]
            pts = [(sx(panel, j), sy(v)) for j, v in zip(J, vals)]
            o.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
            for x, y in pts:
                o.append(marker(mk, x, y, col, surf))
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="13" text-anchor="middle">Share of 1,000 test problems</text>')
    ly = H - B + 66
    for n, (lab, ci, dash, mk, vals) in enumerate(series(0)):
        col = cols[ci]
        x = L + (n % 2) * 340
        y = ly + (n // 2) * 24
        o.append(f'<line x1="{x}" x2="{x+28}" y1="{y}" y2="{y}" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}"/>')
        o.append(marker(mk, x + 14, y, col, surf))
        o.append(f'<text x="{x+36}" y="{y+4}" fill="{ink}" font-size="13">{lab}</text>')
    o.append('</svg>')
    return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
