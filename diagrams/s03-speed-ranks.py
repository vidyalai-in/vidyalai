# Generates public/diagrams/s03-speed-ranks.svg and -dark.svg (data: the Part 3 lab's flip.json, aggregates only).
# Usage: python3 diagrams/s03-speed-ranks.py flip.json public/diagrams/s03-speed-ranks, then render the PNG with sharp at density 144.
import json, sys
Q = json.load(open(sys.argv[1]))["sets"]["seven repos"]["speed"]["rank"]
COL = [("median hours open to merge, humans", "Median to|merge,|people"), ("median hours open to merge, all PRs", "Median to|merge,|with bots"), ("mean hours open to merge, humans", "Mean to|merge"), ("p90 hours open to merge, humans", "p90 to|merge"),
       ("median hours open to release", "Median to|release"), ("merged PRs per week, humans", "PRs per|week"), ("merged PRs per active author per week", "PRs per|author"), ("lines changed per active author per week", "Lines per|author")]
HOT = {"core": 0, "sqlglot": 1, "uv": 2}; W, H, L, R, T, B = 780, 440, 96, 96, 78, 16; n = len(next(iter(Q.values())))
sx = lambda i: L + i * (W - L - R) / (len(COL) - 1); sy = lambda k: T + 22 + k * (H - T - B - 44) / (n - 1)
def svg(th):
    ink, mut, grid, surf, *hot = th; o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for i, (k, lab) in enumerate(COL):
        o.append(f'<line x1="{sx(i):.1f}" x2="{sx(i):.1f}" y1="{T}" y2="{H-B}" stroke="{grid}"/>')
        o += [f'<text x="{sx(i):.1f}" y="{22 + j*16}" fill="{ink}" font-size="12.5" text-anchor="middle">{w}</text>' for j, w in enumerate(lab.split("|"))]
    for r in sorted(Q[COL[0][0]], key=lambda r: r in HOT):
        c = hot[HOT[r]] if r in HOT else mut; P = [(sx(i), sy(Q[k].index(r))) for i, (k, _) in enumerate(COL)]; w = 3.5 if r in HOT else 1.6
        o.append(f'<polyline fill="none" stroke="{c}" stroke-width="{w}" opacity="{1 if r in HOT else .55}" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in P)}"/>')
        o += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{6 if r in HOT else 4}" fill="{c}" stroke="{surf}" stroke-width="1.5"/>' for x, y in P]
        for (x, y), a, d in ((P[0], "end", -13), (P[-1], "start", 13)): o.append(f'<text x="{x+d:.1f}" y="{y+4.5:.1f}" fill="{c if r in HOT else ink}" font-size="13" font-weight="{"bold" if r in HOT else "normal"}" text-anchor="{a}">{r}</text>')
    return "\n".join(o + ["</svg>"])
open(sys.argv[2] + ".svg", "w").write(svg(("#0b1a33", "#5b6b88", "#dde5f2", "#ffffff", "#0b5fd6", "#c2570c", "#0f8a5f"))); open(sys.argv[2] + "-dark.svg", "w").write(svg(("#e8eefc", "#9fb0cf", "#22355a", "#0b162d", "#38bdf8", "#fb923c", "#34d399")))
