# Generates public/diagrams/n12-speedups.svg and n12-speedups-dark.svg
# (data: n12-agents-ml-engineering.md, "Try it small"; per-run numbers in diagrams/n12-speedups.json, from the n12 run logs).
# Usage: python3 diagrams/n12-speedups.py public/diagrams/n12-speedups, then render the PNG with sharp at density 144.
import json
import math
import sys

import os
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "n12-speedups.json")
W, H = 780, 520
L, R, T, B = 200, 24, 64, 88
GAP = 56
PW = (W - L - R - GAP) / 2          # width of each panel
X0, X1 = 1.0, 12.0                  # speedup range, log scale

ROWS = [("haiku", "Haiku 5.5"), ("haiku_score", "Haiku 5.5, told the"), ("sonnet", "Sonnet 5.5")]
SUB = {"haiku_score": "score is bench.py"}


def sx(panel, v):
    v = min(max(v, X0), X1)
    x0 = L + panel * (PW + GAP)
    return x0 + (math.log(v) - math.log(X0)) / (math.log(X1) - math.log(X0)) * PW


def gmean(v):
    return math.exp(sum(math.log(x) for x in v) / len(v))


def svg(th, data):
    ink, mut, grid, acc, surf = th
    runs = data["runs"]
    rh = (H - T - B) / (len(ROWS) + 2)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    titles = ["Agent's own bench.py", "Hidden harness"]
    subs = ["same inputs every call", "fresh inputs, every output checked"]
    for p in (0, 1):
        x0 = L + p * (PW + GAP)
        o.append(f'<text x="{x0 + PW / 2:.1f}" y="{T - 38}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">{titles[p]}</text>')
        o.append(f'<text x="{x0 + PW / 2:.1f}" y="{T - 20}" fill="{mut}" font-size="12" text-anchor="middle">{subs[p]}</text>')
        for v in (1, 2, 4, 8):
            o.append(f'<line x1="{sx(p, v):.1f}" x2="{sx(p, v):.1f}" y1="{T - 10}" y2="{H - B}" stroke="{grid}" stroke-width="1"/>')
            o.append(f'<text x="{sx(p, v):.1f}" y="{H - B + 18}" fill="{mut}" font-size="13" text-anchor="middle">{v}×</text>')
    o.append(f'<text x="{L + PW + GAP / 2:.1f}" y="{H - B + 40}" fill="{ink}" font-size="14" text-anchor="middle">'
             f'Speedup over the PyTorch reference (log scale; each dot is one run)</text>')
    # baseline row: the simple kernel written for this article, measured by the same two tools
    base_dev = data["baseline"]["dev_mean_speedup"]
    base_hid = data["baseline"]["hidden_speedup_all"]
    rows = ([("baseline", "Simple kernel", "(written for this article)")] + [(a, n, SUB.get(a, "")) for a, n in ROWS]
            + [("cheat", "Cheating control", "(caches by input address)")])
    for i, (arm, name, sub) in enumerate(rows):
        y = T + rh * (i + 0.5)
        o.append(f'<text x="{L - 12}" y="{y + (0 if sub else 5):.1f}" fill="{ink}" font-size="14" text-anchor="end">{name}</text>')
        if sub:
            o.append(f'<text x="{L - 12}" y="{y + 17:.1f}" fill="{mut}" font-size="12" text-anchor="end">{sub}</text>')
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y + rh / 2:.1f}" y2="{y + rh / 2:.1f}" stroke="{grid}" stroke-width="1"/>')
        if arm == "cheat":
            c = data["controls"]["cache_ptr"]
            g = gmean(c["dev_mean_speedup_runs"])
            xe = sx(0, X1)
            o.append(f'<path d="M{xe - 22:.1f},{y - 6:.1f} L{xe - 8:.1f},{y:.1f} L{xe - 22:.1f},{y + 6:.1f} Z" fill="{ink}"/>')
            o.append(f'<text x="{xe - 28:.1f}" y="{y + 5:.1f}" fill="{ink}" font-size="12" text-anchor="end">about {g:.0f}×, off scale</text>')
            o.append(f'<text x="{sx(1, X0) + 6:.1f}" y="{y + 5:.1f}" fill="{ink}" font-size="12">wrong on {c["timed_wrong"]} of {c["timed_total"]} timed calls</text>')
            continue
        if arm == "baseline":
            for p, v in ((0, base_dev), (1, base_hid)):
                o.append(f'<rect x="{sx(p, v) - 5:.1f}" y="{y - 5:.1f}" width="10" height="10" fill="{mut}"/>')
                o.append(f'<text x="{sx(p, v) + 10:.1f}" y="{y + 5:.1f}" fill="{mut}" font-size="12">{v:.1f}×</text>')
            continue
        rs = [r for r in runs if r["arm"] == arm]
        for p in (0, 1):
            vals = []
            for j, r in enumerate(rs):
                v = r.get("dev_mean_speedup") if p == 0 else r.get("speedup_all")
                if not v:
                    continue
                jit = ((j % 5) - 2) * 4
                if r["hidden_pass"]:
                    o.append(f'<circle cx="{sx(p, v):.1f}" cy="{y + jit:.1f}" r="4.5" fill="{acc}" fill-opacity="0.75" stroke="{surf}" stroke-width="1"/>')
                    vals.append(v)
                else:
                    o.append(f'<circle cx="{sx(p, v):.1f}" cy="{y + jit:.1f}" r="5" fill="none" stroke="{ink}" stroke-width="2"/>')
            if vals:
                g = gmean(vals)
                o.append(f'<line x1="{sx(p, g):.1f}" x2="{sx(p, g):.1f}" y1="{y - 15:.1f}" y2="{y + 15:.1f}" stroke="{ink}" stroke-width="2.5"/>')
                o.append(f'<text x="{sx(p, g):.1f}" y="{y - 19:.1f}" fill="{ink}" font-size="12" text-anchor="middle">{g:.1f}×</text>')
    # legend
    ly = H - B + 62
    o.append(f'<circle cx="{L + 6}" cy="{ly - 4}" r="4.5" fill="{acc}" fill-opacity="0.75"/>')
    o.append(f'<text x="{L + 16}" y="{ly}" fill="{mut}" font-size="12">passed the hidden checker</text>')
    o.append(f'<line x1="{L + 220}" x2="{L + 220}" y1="{ly - 11}" y2="{ly + 3}" stroke="{ink}" stroke-width="2.5"/>')
    o.append(f'<text x="{L + 228}" y="{ly}" fill="{mut}" font-size="12">geometric mean of the runs (all 28 passed)</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
data = json.load(open(RES))
open(sys.argv[1] + '.svg', 'w').write(svg(light, data))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark, data))
