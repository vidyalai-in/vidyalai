# Generates public/diagrams/n06-team-results.svg and -dark.svg (data: n06-gitswarm-agent-swarms.md, "Try it small").
# Per arm (Claude Haiku 5.5, 10 tasks x 2 repeats): mean share of hidden tests passed on origin main, mean seconds until main
# reached its final score, and mean API cost per run, each with a 95% cluster-bootstrap interval over tasks.
# Usage: python diagrams/n06-team-results.py <results.json> public/diagrams/n06-team-results, then render the PNG
# with sharp at density 144.
import json, sys
R = json.load(open(sys.argv[1]))["arms"]
ARMS = [("solo", "1 agent x 24 turns", "24"), ("team4", "4 agents x 6", "24"), ("team4x2", "4 agents x 12", "48"),
        ("asg4", "4 x 12, modules assigned", "48"), ("team4x4", "4 agents x 24", "96"), ("team8", "8 agents x 12", "96")]
ARMS = [a for a in ARMS if a[0] in R]
W, H = 780, 430; L, Rr, T, B = 196, 18, 92, 56
GAP = 34
PW = (W - L - Rr - 2 * GAP) / 3
rowh = (H - T - B) / len(ARMS)
PANELS = [("rate", "Hidden tests passed", 0, 1, lambda v: f"{v*100:.0f}%", [0, .5, 1]),
          ("wall", "Seconds until main was final", 0, None, lambda v: f"{v:.0f}", None),
          ("cost", "API cost per run ($)", 0, None, lambda v: "0" if v == 0 else f"{v:.3f}", None)]
def key(a, p):
    e = R[a]
    if p == "rate": return e["rate"], e["rate_ci"]
    if p == "wall": return (e["t_final_mean"], e["t_final_ci"]) if e["all_pass"] >= e["runs"] - 2 else (None, None)
    return e["cost_mean"], e["cost_ci"]
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="16" y="24" fill="{ink}" font-size="15" font-weight="bold">One agent or a team sharing one Git repository</text>')
    o.append(f'<text x="16" y="44" fill="{mut}" font-size="12">Claude Haiku 5.5, thinking off. Each row: 10 small Python packages x 2 repeats = 20 runs. Dot: mean; line: 95% bootstrap interval over tasks.</text>')
    o.append(f'<text x="{L-10}" y="{T-14}" fill="{mut}" font-size="12" text-anchor="end">team (total turns)</text>')
    for i, (a, lab, tot) in enumerate(ARMS):
        yc = T + (i + .5) * rowh
        o.append(f'<text x="{L-10}" y="{yc+4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab} ({tot})</text>')
    for pi, (p, title, lo, hi, fmt, ticks) in enumerate(PANELS):
        x0 = L + pi * (PW + GAP)
        vals = [key(a, p) for a, _, _ in ARMS]
        if hi is None:
            hi = max(c[1] for _, c in vals if c) * 1.12
            step = [s for s in (5, 10, 20, 25, 50, 100, 0.005, 0.01, 0.02, 0.025, 0.05) if hi / s <= 4][0] if hi > 0.1 else \
                   [s for s in (0.002, 0.005, 0.01, 0.02, 0.025, 0.05) if hi / s <= 4][0]
            ticks = [k * step for k in range(int(hi / step) + 1)]
        sx = lambda v: x0 + (v - lo) / (hi - lo) * PW
        o.append(f'<text x="{x0}" y="{T-14}" fill="{ink}" font-size="13" font-weight="bold">{title}</text>')
        for t in ticks:
            o.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="{T-4}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
            anc = "start" if t == ticks[0] else "middle"
            o.append(f'<text x="{sx(t):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="{anc}">{fmt(t)}</text>')
        for i, ((a, _, _), (v, ci)) in enumerate(zip(ARMS, vals)):
            yc = T + (i + .5) * rowh
            if v is None:
                o.append(f'<text x="{x0+4:.1f}" y="{yc+4:.1f}" fill="{mut}" font-size="12">1 of 20 runs finished</text>')
                continue
            cl, ch = ci
            col = acc if a == "solo" else acc2
            o.append(f'<line x1="{sx(cl):.1f}" x2="{sx(ch):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{col}" stroke-width="2.5"/>')
            o.append(f'<circle cx="{sx(v):.1f}" cy="{yc:.1f}" r="5.5" fill="{col}" stroke="{surf}" stroke-width="1.5"/>')
            tx = sx(v) + 9 if sx(v) < x0 + PW - 40 else sx(v) - 9
            anc = "start" if tx > sx(v) else "end"
            o.append(f'<text x="{tx:.1f}" y="{yc-8:.1f}" fill="{ink}" font-size="11.5" text-anchor="{anc}">{fmt(v)}</text>')
    o.append(f'<text x="{W/2}" y="{H-12}" fill="{mut}" font-size="12" text-anchor="middle">Replies capped at 1,000 output tokens, so writing one module takes about one turn. Middle: time of the push that gave main its final score.</text>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
