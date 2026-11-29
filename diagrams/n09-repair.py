# Generates public/diagrams/n09-repair.svg and -dark.svg (data: n09-llms-rewrite-own-weights.md, "Try it small").
# For each repair method and damage type: test-split perplexity above the undamaged model's, in percent, log scale
# (the undamaged SmolLM2-135M scores 22.37). Small dots: single runs (3 damage seeds; agents x repeats);
# big dot: geometric mean of perplexity; line: lowest to highest.
# Usage: python diagrams/n09-repair.py <summary.json> public/diagrams/n09-repair, then render the PNG with sharp at density 144.
import json, sys, math
J = json.load(open(sys.argv[1]))
S = J["per_instance"]
BASE = J["base"]["ppl"]
METHODS = [("zero_outlier_rows", "Script: zero outlier rows (blind)"), ("clip15_all", "Script: clip at 15x median (blind)"),
           ("zero_matrix", "Script: flag matrix, zero it"), ("neighbour_mean", "Script: flag, average neighbours"),
           ("clip15_flagged", "Script: flag, clip at 15x median"), ("lowrank_denoise", "Script: flag, drop big singular values"),
           ("haiku", "Haiku 5.5, thinking off"), ("haiku_think", "Haiku 5.5, thinking on"), ("sonnet", "Sonnet 5.5, thinking off")]
KINDS = [("rows", "Damage A: 8 noisy rows, one MLP matrix"), ("lowrank", "Damage B: rank-4 add-on, attention")]
W, H = 820, 520; L, R, T, B = 236, 18, 96, 58
GAP = 30
PW = (W - L - R - GAP) / 2
rowh = (H - T - B) / len(METHODS)
LO, HI = -2, 6  # log10 of the excess in percent: 0.01% to 1,000,000%
def ex(ppl): return math.log10(max(100 * (ppl / BASE - 1), 0.01))
TICKS = [(-2, "0.01%"), (0, "1%"), (2, "100%"), (4, "10,000%")]
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="16" y="24" fill="{ink}" font-size="15" font-weight="bold">Repairing a damaged SmolLM2-135M: how far each repair stays from the undamaged model</text>')
    o.append(f'<text x="16" y="44" fill="{mut}" font-size="12">Test perplexity above the undamaged model ({BASE:.1f}; 200 texts x 256 tokens), log scale; further left is better. Dashed: no repair.</text>')
    o.append(f'<text x="16" y="62" fill="{mut}" font-size="12">Small dots: single runs (3 damage seeds; Haiku with thinking off 3 runs per seed, the others 1). Big dot: geometric mean.</text>')
    for i, (m, lab) in enumerate(METHODS):
        yc = T + (i + .5) * rowh
        o.append(f'<text x="{L-10}" y="{yc+4:.1f}" fill="{ink}" font-size="12.5" text-anchor="end">{lab}</text>')
        if i == 6:
            o.append(f'<line x1="16" x2="{W-R}" y1="{T + i*rowh:.1f}" y2="{T + i*rowh:.1f}" stroke="{mut}" stroke-width="1" stroke-dasharray="4 4"/>')
    for pi, (k, title) in enumerate(KINDS):
        x0 = L + pi * (PW + GAP)
        sx = lambda v: x0 + (min(max(v, LO), HI) - LO) / (HI - LO) * PW
        o.append(f'<text x="{x0}" y="{T-12}" fill="{ink}" font-size="12" font-weight="bold">{title}</text>')
        for t, lab in TICKS:
            o.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="{T-4}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
            anc = "start" if t == LO else ("end" if t == HI else "middle")
            o.append(f'<text x="{sx(t):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="{anc}">{lab}</text>')
        none = S.get(f"{k}|none", [])
        if none:
            xd = sx(sum(ex(r["ppl"]) for r in none) / len(none))
            o.append(f'<line x1="{xd:.1f}" x2="{xd:.1f}" y1="{T-4}" y2="{H-B}" stroke="{mut}" stroke-width="1.5" stroke-dasharray="5 4"/>')
        for i, (m, _) in enumerate(METHODS):
            yc = T + (i + .5) * rowh
            runs = S.get(f"{k}|{m}", [])
            if not runs:
                continue
            v = [ex(r["ppl"]) for r in runs]
            col = acc2 if i >= 6 else acc
            o.append(f'<line x1="{sx(min(v)):.1f}" x2="{sx(max(v)):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{col}" stroke-width="2"/>')
            for j, x in enumerate(v):
                o.append(f'<circle cx="{sx(x):.1f}" cy="{yc + (j % 3 - 1) * 4:.1f}" r="2.6" fill="{col}" fill-opacity="0.55"/>')
            mean = ex(math.exp(sum(math.log(r["ppl"]) for r in runs) / len(runs)))
            o.append(f'<circle cx="{sx(mean):.1f}" cy="{yc:.1f}" r="6" fill="{col}" stroke="{surf}" stroke-width="1.5"/>')
            gm = math.exp(sum(math.log(r["ppl"]) for r in runs) / len(runs))
            lab = f"{gm:,.1f}" if gm < 1000 else f"{gm:,.0f}"
            o.append(f'<text x="{sx(mean):.1f}" y="{yc-11:.1f}" fill="{ink}" font-size="11" text-anchor="middle" stroke="{surf}" stroke-width="3" paint-order="stroke">{lab}</text>')
    o.append(f'<text x="{L + PW + GAP/2:.1f}" y="{H-14}" fill="{mut}" font-size="12" text-anchor="middle">Number: geometric-mean test perplexity. Values under 0.01% are drawn at 0.01%.</text>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
