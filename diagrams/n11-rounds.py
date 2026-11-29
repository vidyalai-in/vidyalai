# Generates public/diagrams/n11-rounds.svg and -dark.svg (data: n11-self-improving-agents.md, "Try it small").
# Claude Haiku 5.5 agent (thinking off) on a scheduling-code task; an optimizer (Haiku 5.5 or Sonnet 5.5) rewrites its
# system prompt from train failures each round. Per round: strict accuracy on train (40 items), held-out (100) and
# shifted (100), pooled over 3 optimizer seeds; bars are 95% bootstrap intervals over items. Grey dashed lines: the
# format-only base prompt and the rules-included oracle prompt on the held-out split (3 repeats each). Dashed: held-out
# accuracy counting only replies that are exactly the code line, the format the task specified.
# Usage: python diagrams/n11-rounds.py <results.json> public/diagrams/n11-rounds, then render the PNG with sharp at density 144.
import json, sys
D = json.load(open(sys.argv[1]))
ARMS = [("haiku", "Optimizer: Claude Haiku 5.5"), ("sonnet", "Optimizer: Claude Sonnet 5.5")]
SPL = [("train", "Train (40, seen by optimizer)"), ("heldout", "Held-out (100, same style)"), ("shifted", "Shifted (100, email style)")]
W, H = 780, 510; L, Rr, T, B = 56, 18, 140, 70
GAP = 30
PW = (W - L - Rr - GAP) / 2
def svg(th):
    ink, mut, grid, surf, cols = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="16" y="24" fill="{ink}" font-size="15" font-weight="bold">A model rewriting its agent\'s prompt: train vs held-out vs shifted</text>')
    o.append(f'<text x="16" y="44" fill="{mut}" font-size="12">Strict accuracy (exactly one code line, all six fields right). Mean of 3 optimizer seeds; bars: 95% bootstrap interval over items.</text>')
    lx = 16
    for (k, lab), c in zip(SPL, cols):
        o.append(f'<line x1="{lx}" x2="{lx+18}" y1="64" y2="64" stroke="{c}" stroke-width="3"/><circle cx="{lx+9}" cy="64" r="4" fill="{c}"/>')
        o.append(f'<text x="{lx+24}" y="68" fill="{ink}" font-size="12">{lab}</text>')
        lx += 24 + 6.6 * len(lab) + 16
    o.append(f'<line x1="16" x2="34" y1="84" y2="84" stroke="{cols[1]}" stroke-width="2.4" stroke-dasharray="4 3"/>')
    o.append(f'<text x="40" y="88" fill="{ink}" font-size="12">Held-out, counting only replies that are just the code line (the format the task asked for)</text>')
    b, orc = D["refs"]["base"]["strict"]["heldout"]["mean"], D["refs"]["oracle"]["strict"]["heldout"]["mean"]
    o.append(f'<line x1="16" x2="34" y1="104" y2="104" stroke="{mut}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    o.append(f'<text x="40" y="108" fill="{ink}" font-size="12">Held-out with fixed prompts: format only {b*100:.0f}%, all ten rules written out {orc*100:.0f}%</text>')
    sy = lambda v: T + (1 - v) * (H - T - B)
    for pi, (arm, title) in enumerate(ARMS):
        rounds = D["arms"][arm]["rounds"]
        n = len(rounds)
        x0 = L + pi * (PW + GAP)
        sx = lambda r: x0 + 14 + r / (n - 1) * (PW - 28)
        o.append(f'<text x="{x0}" y="{T-10}" fill="{ink}" font-size="13" font-weight="bold">{title}</text>')
        for t in (0, .25, .5, .75, 1):
            o.append(f'<line x1="{x0}" x2="{x0+PW}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{grid}" stroke-width="1"/>')
            if pi == 0:
                o.append(f'<text x="{x0-6}" y="{sy(t)+4:.1f}" fill="{mut}" font-size="12" text-anchor="end">{t*100:.0f}%</text>')
        for r in range(n):
            o.append(f'<text x="{sx(r):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="middle">{r}</text>')
        o.append(f'<text x="{x0+PW/2:.1f}" y="{H-B+38}" fill="{ink}" font-size="12.5" text-anchor="middle">Round (0 = format-only prompt)</text>')
        for name, lab in (("oracle", "rules written out"), ("base", "format only")):
            v = D["refs"][name]["strict"]["heldout"]["mean"]
            o.append(f'<line x1="{x0}" x2="{x0+PW}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{mut}" stroke-width="1.5" stroke-dasharray="5 4"/>')
        for si, ((k, _), c) in enumerate(zip(SPL, cols)):
            off = (si - 1) * 4
            pts = []
            for r, rd in enumerate(rounds):
                s = rd["strict"][k]; lo, hi = s["ci"]
                x = sx(r) + off
                o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(lo):.1f}" y2="{sy(hi):.1f}" stroke="{c}" stroke-width="1.6" opacity="0.8"/>')
                pts.append(f"{x:.1f},{sy(s['mean']):.1f}")
            o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.4" points="{" ".join(pts)}"/>')
            if k == "heldout":
                ex = [f"{sx(r) + off:.1f},{sy(rd['exact']['heldout']['mean']):.1f}" for r, rd in enumerate(rounds)]
                o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.2" stroke-dasharray="4 3" points="{" ".join(ex)}"/>')
            for p in pts:
                x, y = p.split(",")
                o.append(f'<circle cx="{x}" cy="{y}" r="3.8" fill="{c}" stroke="{surf}" stroke-width="1"/>')
    o.append(f'<text x="{W/2}" y="{H-10}" fill="{mut}" font-size="12" text-anchor="middle">Agent: claude-haiku-5-5, thinking off. Each round the optimizer saw only train messages, the agent\'s replies and the expected codes.</text>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff', ('#0b5fd6', '#eb6834', '#1f9d6b'))
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d', ('#38bdf8', '#d95926', '#34d399'))
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
