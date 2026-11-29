# Generates public/diagrams/n13-hops.svg and n13-hops-dark.svg from the logged evaluation summary
# (n13 demo: accuracy vs hop count per training mode; mean over 3 seeds with bars = lowest to highest seed,
# except continuous thoughts, drawn one line per seed because the seeds split, and answers-only, one seed).
# Usage: python diagrams/n13-hops.py <summary.json> public/diagrams/n13-hops, then render the PNG with sharp at density 144.
import json, sys
D = json.load(open(sys.argv[1]))
W, H = 780, 470
L, R, T, B = 70, 210, 24, 62
KS = list(range(1, 9))
def sx(k): return L + (k - 1) / 7 * (W - L - R)
def sy(a): return H - B - a * (H - T - B)
SERIES = [  # key, label, colour index, dash, marker
    ("cot", "Written steps (CoT)", 2, "", "circle"),
    ("latent", "Continuous thoughts", 3, "", "square"),   # drawn per seed
    ("pause", "Pause tokens", 5, "6 4", "diamond"),
    ("direct", "Direct, curriculum", 1, "2 4", "triangle"),
    ("answer_only", "Answers only (1 seed)", 1, "", "cross"),
]
def marker(kind, x, y, col, surf):
    if kind == "circle": return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    if kind == "square": return f'<rect x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    if kind == "diamond": return f'<polygon points="{x:.1f},{y-6:.1f} {x+6:.1f},{y:.1f} {x:.1f},{y+6:.1f} {x-6:.1f},{y:.1f}" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    if kind == "triangle": return f'<polygon points="{x:.1f},{y-6:.1f} {x+6:.1f},{y+5:.1f} {x-6:.1f},{y+5:.1f}" fill="{col}" stroke="{surf}" stroke-width="1.5"/>'
    return f'<path d="M{x-5:.1f},{y-5:.1f} L{x+5:.1f},{y+5:.1f} M{x-5:.1f},{y+5:.1f} L{x+5:.1f},{y-5:.1f}" stroke="{col}" stroke-width="2.5"/>'
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    cols = {1: mut, 2: ink, 3: acc, 5: acc2}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for a in (0, 0.25, 0.5, 0.75, 1.0):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(a):.1f}" y2="{sy(a):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(a)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{int(a*100)}%</text>')
    for k in KS:
        o.append(f'<text x="{sx(k):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{k}</text>')
    ch = D["task"]["chance"]
    o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(ch):.1f}" y2="{sy(ch):.1f}" stroke="{mut}" stroke-width="1.5" stroke-dasharray="3 4"/>')
    o.append(f'<text x="{L+6}" y="{sy(ch)+18:.1f}" fill="{mut}" font-size="12">chance (1 in 11)</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Hops to follow (k)</text>')
    o.append(f'<text transform="translate(20,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Answer accuracy, 1,000 problems per k</text>')
    off = {"cot": -6, "latent": -3, "pause": 0, "direct": 3, "answer_only": 6}
    for key, lab, ci, dash, mk in SERIES:
        m = D["modes"].get(key)
        if not m: continue
        col = cols[ci]
        if key == "latent":
            for i, sd in enumerate(m["seeds"]):
                pts = [(sx(k) + off[key], sy(m["by_k"][str(k)]["per_seed"][i])) for k in KS]
                o.append(f'<polyline fill="none" stroke="{col}" stroke-width="1.5" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
                for x, y in pts:
                    o.append(marker(mk, x, y, col, surf))
                x, y = pts[-1]
                dy = {0: -6, 1: -4, 2: 12}.get(sd, 4)
                o.append(f'<text x="{x+10:.1f}" y="{y+dy:.1f}" fill="{col}" font-size="12">seed {sd}</text>')
            continue
        pts = [(sx(k) + off[key], sy(m["by_k"][str(k)]["mean"])) for k in KS]
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
        for k, (x, y) in zip(KS, pts):
            r = m["by_k"][str(k)]
            if r["hi"] - r["lo"] > 0.004:
                o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(r["lo"]):.1f}" y2="{sy(r["hi"]):.1f}" stroke="{col}" stroke-width="1.5"/>')
            o.append(marker(mk, x, y, col, surf))
    # legend
    ly = sy(0.8)
    for key, lab, ci, dash, mk in SERIES:
        if key not in D["modes"]: continue
        col = cols[ci]
        o.append(f'<line x1="{W-R+12}" x2="{W-R+40}" y1="{ly}" y2="{ly}" stroke="{col}" stroke-width="2" stroke-dasharray="{dash}"/>')
        o.append(marker(mk, W - R + 26, ly, col, surf))
        o.append(f'<text x="{W-R+48}" y="{ly+4}" fill="{ink}" font-size="13">{lab}</text>')
        ly += 26
    for i, t in enumerate(["Mean of 3 seeds; bars:", "lowest to highest seed.", "Continuous thoughts:", "one line per seed."]):
        o.append(f'<text x="{W-R+12}" y="{ly+14+16*i}" fill="{mut}" font-size="12">{t}</text>')
    o.append('</svg>')
    return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
