# Generates public/diagrams/n10-context-growth.svg and -dark.svg (data: n10-long-context-vs-compaction.md, "Try it small").
# Tokens Claude Haiku 5.5 read on each work turn of one scripted session (seed 0), per context strategy, from the
# API's usage fields (input + cache reads + cache writes); triangles mark the compaction calls, which read the whole
# current context once more.
# Usage: python diagrams/n10-context-growth.py <growth.json> public/diagrams/n10-context-growth, then render the PNG
# with sharp at density 144.
import json, sys
G = json.load(open(sys.argv[1]))
SER = [("full", "Full history", 0), ("window", "Last 12 to 24 turns", 2), ("brief", "Brief every 20 turns", 1),
       ("notes", "Brief + notes file", 3)]
W, H = 780, 440; L, Rr, T, B = 70, 168, 78, 52
X0, X1, Y0, Y1 = 0, 96, 0, 125000
sx = lambda x: L + (x - X0) / (X1 - X0) * (W - L - Rr)
sy = lambda y: H - B - (y - Y0) / (Y1 - Y0) * (H - T - B)


def svg(th):
    ink, mut, grid, surf, cols = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>',
         f'<text x="16" y="24" fill="{ink}" font-size="15" font-weight="bold">Tokens read per turn in one 96-turn session</text>',
         f'<text x="16" y="44" fill="{mut}" font-size="12">Claude Haiku 5.5, session seed 0. Input + cache reads + cache writes, from the API usage of each reply. Triangles: compaction calls.</text>']
    for y in range(0, 120001, 20000):
        o.append(f'<line x1="{L}" x2="{W-Rr}" y1="{sy(y):.1f}" y2="{sy(y):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(y)+4:.1f}" fill="{mut}" font-size="12" text-anchor="end">{y//1000}K</text>')
    for x in (1, 20, 40, 60, 80, 96):
        o.append(f'<text x="{sx(x):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="middle">{x}</text>')
    o.append(f'<text x="{(L+W-Rr)/2:.1f}" y="{H-12}" fill="{ink}" font-size="13" text-anchor="middle">Turn</text>')
    # Haiku 5.5's long-prompt price line
    o.append(f'<line x1="{L}" x2="{W-Rr}" y1="{sy(100000):.1f}" y2="{sy(100000):.1f}" stroke="{mut}" stroke-width="1.5" stroke-dasharray="6 5"/>')
    o.append(f'<text x="{sx(63):.1f}" y="{sy(100000)+16:.1f}" fill="{mut}" font-size="11.5">Haiku 5.5: 5x price over 100K</text>')
    ends = []
    for key, lab, ci in SER:
        if key not in G:
            continue
        pts = G[key]["turns"]
        col = cols[ci]
        path = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in pts)
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{path}"/>')
        for t, v in G[key]["compactions"]:
            x, y = sx(t), sy(v)
            o.append(f'<path d="M{x:.1f},{y-6:.1f} L{x+5:.1f},{y+3:.1f} L{x-5:.1f},{y+3:.1f} Z" fill="{col}"/>')
        ends.append([sy(pts[-1][1]), lab, col, pts[-1][1]])
    ends.sort()
    for i in range(1, len(ends)):  # keep labels at least 16 px apart
        if ends[i][0] - ends[i - 1][0] < 16:
            ends[i][0] = ends[i - 1][0] + 16
    for y, lab, col, v in ends:
        o.append(f'<text x="{W-Rr+8}" y="{y+4:.1f}" fill="{col}" font-size="12.5" font-weight="bold">{lab}</text>')
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff', ['#0b5fd6', '#eb6834', '#6b7a93', '#1a9e5c'])
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d', ['#38bdf8', '#d95926', '#9fb0cf', '#34c27a'])
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
