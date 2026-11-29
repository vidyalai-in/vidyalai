# Generates public/diagrams/n01-actions-to-win.svg and -dark.svg (data: n01-ai-agents-beat-minecraft.md, "Try it small").
# Actions all players spent before the beacon was built, one dot per won CraftWorld game (Claude Haiku 5.5),
# with the median per arm and the 57-action shortest route for a player who already knows the map.
# Usage: python diagrams/n01-actions-to-win.py <results.json> public/diagrams/n01-actions-to-win, then render the PNG with sharp at density 144.
import json, sys
R = json.load(open(sys.argv[1]))
ARMS = [("solo240", "1 agent", "240 actions"), ("team2_240", "2 agents", "120 each"),
        ("team4_240", "4 agents", "60 each"), ("team4_480", "4 agents", "120 each")]
ARMS = [a for a in ARMS if a[0] in R]
W, H = 780, 420; L, Rr, T, B = 150, 30, 52, 62
X0, X1 = 0, 480
rowh = (H - T - B) / len(ARMS)
def sx(x): return L + (x - X0) / (X1 - X0) * (W - L - Rr)
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for x in range(0, 481, 60):
        o.append(f'<line x1="{sx(x):.1f}" x2="{sx(x):.1f}" y1="{T}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(x):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{x}</text>')
    o.append(f'<text x="{(L+W-Rr)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Actions spent by all players before the beacon was built (one dot per won game)</text>')
    o.append(f'<line x1="{sx(57):.1f}" x2="{sx(57):.1f}" y1="{T-24}" y2="{H-B}" stroke="{ink}" stroke-width="2" stroke-dasharray="5 4"/>')
    o.append(f'<text x="{sx(57)+6:.1f}" y="{T-12}" fill="{ink}" font-size="12">shortest route with the map known: 57 actions</text>')
    for i, (a, n1, n2) in enumerate(ARMS):
        yc = T + (i + .5) * rowh
        d = R[a]
        o.append(f'<text x="{L-12}" y="{yc-3:.1f}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="end">{n1}</text>')
        o.append(f'<text x="{L-12}" y="{yc+14:.1f}" fill="{mut}" font-size="12" text-anchor="end">{n2}, won {d["success"]}/{d["n"]}</text>')
        xs = d["actions_to_goal_list"]
        col = acc if a == "solo240" else acc2
        seen = {}
        for x in xs:
            b = round(x / 4)
            k = seen.get(b, 0); seen[b] = k + 1
            y = yc + (k % 2 * 2 - 1) * (k // 2 + (k % 2)) * 4 if k else yc
            o.append(f'<circle cx="{sx(x):.1f}" cy="{y:.1f}" r="4" fill="{col}" fill-opacity="0.75" stroke="{surf}" stroke-width="1"/>')
        if xs:
            m = sorted(xs)[len(xs) // 2] if len(xs) % 2 else (sorted(xs)[len(xs)//2-1] + sorted(xs)[len(xs)//2]) / 2
            o.append(f'<line x1="{sx(m):.1f}" x2="{sx(m):.1f}" y1="{yc-16:.1f}" y2="{yc+16:.1f}" stroke="{ink}" stroke-width="3"/>')
            o.append(f'<text x="{sx(m):.1f}" y="{yc-19:.1f}" fill="{ink}" font-size="12" text-anchor="start" dx="6">median {m:g}</text>')
        else:
            o.append(f'<text x="{sx(66):.1f}" y="{yc+5:.1f}" fill="{mut}" font-size="13">no wins: every game ran out of actions</text>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
