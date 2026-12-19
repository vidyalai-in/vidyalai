# Generates public/diagrams/s15-month-moves.svg and -dark.svg (data: the Part 15 lab's waves.json; public pull requests, July to October 2026).
# Usage: python3 diagrams/s15-month-moves.py waves.json public/diagrams/s15-month-moves, then render the PNG with sharp at density 144.
import json, math, sys
M = json.load(open(sys.argv[1]))["months"]; NAME = dict(vscode="vscode", runtime="dotnet/runtime", prometheus="prometheus", uv="uv", sqlglot="sqlglot", pandas="pandas", core="home-assistant/core")
W, H, L, RR, T, B = 780, 416, 176, 30, 44, 78; X0, X1 = .25, 2.6; STEP = ["Jul to Aug", "Aug to Sep", "Sep to Oct"]
sx = lambda v: L + (math.log(v) - math.log(X0)) / (math.log(X1) - math.log(X0)) * (W - L - RR); sy = lambda i: T + 22 + i * (H - T - B - 10) / len(NAME)
def svg(th):
    ink, mut, grid, acc, surf, hot, pur = th; col = [acc, hot, pur]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>', f'<rect x="{sx(.75):.1f}" y="{T}" width="{sx(1.25)-sx(.75):.1f}" height="{H-T-B}" fill="{grid}" opacity="0.6"/>']
    for v, t in ((.3, "-70%"), (.5, "-50%"), (.75, "-25%"), (1, "no change"), (1.25, "+25%"), (1.5, "+50%"), (2, "+100%")):
        o += [f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{T}" y2="{H-B}" stroke="{mut if v == 1 else grid}"/>', f'<text x="{sx(v):.1f}" y="{H-B+18}" fill="{mut}" font-size="12.5" text-anchor="middle">{t}</text>']
    for k in range(3): x = L + 60 + k * 130; o += [f'<circle cx="{x}" cy="20" r="6" fill="{col[k]}"/>', f'<text x="{x+12}" y="24.5" fill="{ink}" font-size="13">{STEP[k]}</text>']
    for i, (r, n) in enumerate(NAME.items()):
        y = sy(i); o.append(f'<text x="{L-14}" y="{y+4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{n}</text>')
        for k, s in enumerate(M[r]["steps"]): o.append(f'<circle cx="{sx(1+s["change"]):.1f}" cy="{y + (k-1)*5:.1f}" r="6" fill="{col[k] if s["beyond_chance"] else surf}" stroke="{col[k]}" stroke-width="2"/>')
    o.append(f'<text x="{(L+W-RR)/2}" y="{H-34}" fill="{ink}" font-size="14" text-anchor="middle">Change in median time from opened to merged</text>')
    o.append(f'<text x="{(L+W-RR)/2}" y="{H-12}" fill="{mut}" font-size="12.5" text-anchor="middle">Filled: larger than reshuffling the PRs would give (5% level). Band: under 25% either way.</text></svg>'); return "\n".join(o)
open(sys.argv[2] + '.svg', 'w').write(svg(('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#c2570c', '#7c3aed'))); open(sys.argv[2] + '-dark.svg', 'w').write(svg(('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#fb923c', '#a78bfa')))
