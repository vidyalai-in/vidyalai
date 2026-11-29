# Generates public/diagrams/n08-strip.svg and -dark.svg (data: n08-world-models-genie.md, "Try it small").
# One LanternWorld test episode: the true frames and two open-loop rollouts of models trained here
# (4 frames of context; 16 frames of context with noise augmentation), at several steps. Cells the model
# got wrong are outlined. Usage: python diagrams/n08-strip.py <strip.json> public/diagrams/n08-strip
import json, sys
S = json.load(open(sys.argv[1]))
STEPS = S["steps"]; ROWS = S["rows"]  # rows: [{"label":..., "frames": {step: 16x16}}], first row = truth
cs = 6; fw = 16 * cs; gap = 14; L = 150; T = 40
W = L + len(STEPS) * (fw + gap) + 10; H = T + len(ROWS) * (fw + 30) + 40
def svg(th):
    ink, mut, surf, pal, bad = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for j, s in enumerate(STEPS):
        o.append(f'<text x="{L + j*(fw+gap) + fw/2}" y="{T-12}" fill="{mut}" font-size="13" text-anchor="middle">step {s}</text>')
    truth = ROWS[0]["frames"]
    for i, row in enumerate(ROWS):
        y0 = T + i * (fw + 30)
        for k, line in enumerate(row["label"].split("|")):
            o.append(f'<text x="{L-12}" y="{y0 + fw/2 - 2 + k*16 - (len(row["label"].split("|"))-1)*8:.1f}" fill="{ink}" font-size="13" text-anchor="end">{line}</text>')
        for j, s in enumerate(STEPS):
            x0 = L + j * (fw + gap); f = row["frames"][str(s)]; tr = truth[str(s)]
            for r in range(16):
                for c in range(16):
                    o.append(f'<rect x="{x0+c*cs}" y="{y0+r*cs}" width="{cs}" height="{cs}" fill="{pal[f[r][c]]}"/>')
            if i > 0:
                for r in range(16):
                    for c in range(16):
                        if f[r][c] != tr[r][c]:
                            o.append(f'<circle cx="{x0+c*cs+cs/2}" cy="{y0+r*cs+cs/2}" r="1.6" fill="{bad}"/>')
    ly = H - 22; lx = L
    for name, col in [("dark", pal[0]), ("floor", pal[1]), ("wall", pal[2]), ("agent", pal[3]), ("box", pal[4]), ("gem", pal[5])]:
        o.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" fill="{col}" stroke="{mut}" stroke-width="0.5"/>')
        o.append(f'<text x="{lx+18}" y="{ly}" fill="{ink}" font-size="13">{name}</text>'); lx += 30 + 8 * len(name) + 14
    o.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" fill="{pal[1]}"/><circle cx="{lx+6}" cy="{ly-4}" r="2.2" fill="{bad}"/>')
    o.append(f'<text x="{lx+18}" y="{ly}" fill="{ink}" font-size="13">cell that differs from the true frame</text>')
    o.append('</svg>'); return '\n'.join(o)
# palette: dark, floor, wall, agent, box, gem
light = ('#0b1a33', '#4a5b78', '#ffffff', ['#1b2333', '#e9edf3', '#6b7a90', '#0b5fd6', '#b7791f', '#12a37f'], '#e11d48')
dark = ('#e8eefc', '#9fb0cf', '#0b162d', ['#05080f', '#c9d3e3', '#56657d', '#38bdf8', '#d69e2e', '#2fd3a4'], '#fb7185')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
