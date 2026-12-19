# Generates public/diagrams/s09-fast-track.svg and -dark.svg (data: the Part 9 lab's results.json, aggregates only).
# Usage: python3 diagrams/s09-fast-track.py results.json public/diagrams/s09-fast-track, then render the PNG with sharp at density 144.
import json, sys
Q = json.load(open(sys.argv[1])); P = Q["rules_population"]
ROWS = [("Rule script", "paths and size", P["others"]["low"], Q["rules"]["bad"]["low"]), ("Haiku 5.5", "reads the change", Q["haiku"]["others_weighted"]["low"], Q["haiku"]["bad"]["low"]),
        ("Both", "stricter answer wins", Q["strict"]["others_weighted"]["low"], Q["strict"]["bad"]["low"])]
W, H, L, R, T, B = 780, 400, 170, 40, 58, 62; XM = 75
sx = lambda v: L + v * 100 / XM * (W - L - R); sy = lambda i: T + 46 + i * (H - T - B - 46) / 2.45
def svg(th):
    ink, mut, grid, surf, blue, org = th; o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for x in range(0, 71, 10):
        o.append(f'<line x1="{sx(x/100):.1f}" x2="{sx(x/100):.1f}" y1="{T}" y2="{H-B}" stroke="{grid}"/>'); o.append(f'<text x="{sx(x/100):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{x}%</text>')
    o.append(f'<text x="{(L+W-R)/2:.1f}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Share sorted as low risk, with 95% interval</text>')
    for x, c, t in ((L, blue, "Changes with no known problem"), (L + 270, org, "Changes that went wrong within 30 days")):
        o.append(f'<circle cx="{x+7}" cy="27" r="7" fill="{c}"/><text x="{x+21}" y="32" fill="{ink}" font-size="14">{t}</text>')
    for i, (a, b, oth, bad) in enumerate(ROWS):
        y = sy(i); o.append(f'<text x="{L-16}" y="{y-1:.1f}" fill="{ink}" font-size="15" font-weight="bold" text-anchor="end">{a}</text><text x="{L-16}" y="{y+17:.1f}" fill="{mut}" font-size="12.5" text-anchor="end">{b}</text>')
        for d, c, dy in ((oth, blue, -13), (bad, org, 15)):
            o.append(f'<line x1="{sx(d["lo"]):.1f}" x2="{sx(d["hi"]):.1f}" y1="{y+dy:.1f}" y2="{y+dy:.1f}" stroke="{c}" stroke-width="3" opacity=".55"/><circle cx="{sx(d["share"]):.1f}" cy="{y+dy:.1f}" r="7" fill="{c}" stroke="{surf}" stroke-width="1.5"/>')
            o.append(f'<text x="{sx(d["hi"])+10:.1f}" y="{y+dy+5:.1f}" fill="{ink}" font-size="14">{d["share"]:.0%}</text>')
    return "\n".join(o + ["</svg>"])
open(sys.argv[2] + ".svg", "w").write(svg(("#0b1a33", "#5b6b88", "#dde5f2", "#ffffff", "#0b5fd6", "#c2570c"))); open(sys.argv[2] + "-dark.svg", "w").write(svg(("#e8eefc", "#9fb0cf", "#22355a", "#0b162d", "#38bdf8", "#fb923c")))
