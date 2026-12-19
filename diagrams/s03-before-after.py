# Generates public/diagrams/s03-before-after.svg and -dark.svg (data: the Part 3 lab's flip.json, aggregates only).
# Usage: python3 diagrams/s03-before-after.py flip.json public/diagrams/s03-before-after, then render the PNG with sharp at density 144.
import json, sys
F = json.load(open(sys.argv[1]))["halves"]; RS = ["core", "vscode", "prometheus", "sqlglot", "pandas", "runtime", "uv"]
SP = ["Median to merge, people", "Median to merge, with bots", "Mean to merge", "p90 to merge", "Median to release", "PRs per week", "PRs per author", "Lines per author"]
QU = ["Reverted in 7 days", "Reverted in 30 days", "Reverted in 30 days, people", "Revert PRs / merged PRs", "Reverted lines / lines", "Reverted or blamed", "Reverts per week", "Files fixed again, 14 days"]
W, L, T, RH, CW = 780, 206, 66, 25, 81; H = T + 17 * RH + 34
def svg(th):
    ink, mut, grid, surf, good, bad = th; o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for x, c, f, t in ((20, good, 1, "clearly better"), (148, good, 0, "better, not clear"), (296, bad, 1, "clearly worse"), (422, bad, 0, "worse, not clear")):
        o += [f'<circle cx="{x}" cy="20" r="6.5" fill="{c if f else surf}" stroke="{c}" stroke-width="2"/>', f'<text x="{x+13}" y="24.5" fill="{ink}" font-size="12.5">{t}</text>']
    o.append(f'<text x="{W-18}" y="24.5" fill="{mut}" font-size="12.5" text-anchor="end">dash: no change</text>')
    o += [f'<text x="{L + CW*(i+.5):.1f}" y="{T-8}" fill="{ink}" font-size="13" font-weight="bold" text-anchor="middle">{r}</text>' for i, r in enumerate(RS)]
    y = T
    for side, names in (("speed", SP), ("quality", QU)):
        keys = list(F["core"][side])
        for j, (k, nm) in enumerate(zip(keys, names)):
            yy = y + j * RH + RH / 2; o += [f'<line x1="14" x2="{W-14}" y1="{y+j*RH:.1f}" y2="{y+j*RH:.1f}" stroke="{grid}"/>', f'<text x="18" y="{yy+4.5:.1f}" fill="{ink}" font-size="12.5">{nm}</text>']
            for i, r in enumerate(RS):
                v = F[r][side][k]; x = L + CW * (i + .5); c = good if v["direction"] > 0 else bad
                o.append(f'<line x1="{x-5:.1f}" x2="{x+5:.1f}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{mut}" stroke-width="2"/>' if not v["direction"] else f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="6.5" fill="{c if v["clear"] else surf}" stroke="{c}" stroke-width="2"/>')
        y += 8 * RH + RH
    o.append(f'<line x1="14" x2="{W-14}" y1="{y-RH:.1f}" y2="{y-RH:.1f}" stroke="{grid}"/>'); o.append(f'<text x="18" y="{H-14}" fill="{mut}" font-size="12.5">PRs opened September and October against July and August 2026. Top block: speed. Bottom block: quality.</text>')
    return "\n".join(o + ["</svg>"])
open(sys.argv[2] + ".svg", "w").write(svg(("#0b1a33", "#5b6b88", "#dde5f2", "#ffffff", "#0b5fd6", "#c2570c"))); open(sys.argv[2] + "-dark.svg", "w").write(svg(("#e8eefc", "#9fb0cf", "#22355a", "#0b162d", "#38bdf8", "#fb923c")))
