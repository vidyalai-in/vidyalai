# Generates public/diagrams/n01-milestones.svg and -dark.svg (data: n01-ai-agents-beat-minecraft.md, "Try it small").
# Share of CraftWorld games (Claude Haiku 5.5) that reached each of the 13 milestones with 240 actions in total, per team size, with 95% Wilson intervals.
# Usage: python diagrams/n01-milestones.py <results.json> public/diagrams/n01-milestones, then render the PNG with sharp at density 144.
import json, sys
R = json.load(open(sys.argv[1]))
MS = ["wooden_pickaxe", "stone_pickaxe", "furnace", "iron_ingot", "iron_pickaxe", "bucket", "water_bucket",
      "diamond_pickaxe", "portal", "ember_rod", "shadow_pearl", "star_eye", "beacon"]
LAB = ["wooden pickaxe", "stone pickaxe", "furnace", "iron ingot", "iron pickaxe", "bucket", "water bucket",
       "diamond pickaxe", "portal", "ember rod", "shadow pearl", "star eye", "beacon (win)"]
ARMS = [a for a in ("solo240", "team2_240", "team4_240") if a in R]  # the equal-budget arms: 240 actions in total
NAME = {"solo240": "1 agent", "team2_240": "2 agents", "team4_240": "4 agents",
        "team4_480": "4 agents x 120"}
W, H = 780, 560; L, Rr, T, B = 150, 24, 70, 50
rowh = (H - T - B) / len(MS)
def sx(p): return L + p * (W - L - Rr)
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    col = {"solo240": acc, "team2_240": mut, "team4_240": acc2, "team4_480": ink}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for p in (0, .25, .5, .75, 1):
        o.append(f'<line x1="{sx(p):.1f}" x2="{sx(p):.1f}" y1="{T-6}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(p):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{int(p*100)}%</text>')
    o.append(f'<text x="{(L+W-Rr)/2}" y="{H-10}" fill="{ink}" font-size="14" text-anchor="middle">Share of games that reached the milestone (95% Wilson interval)</text>')
    # legend
    lx = L
    for a in ARMS:
        o.append(f'<circle cx="{lx+6}" cy="22" r="6" fill="{col[a]}"/>')
        o.append(f'<text x="{lx+18}" y="27" fill="{ink}" font-size="13">{NAME[a]}</text>')
        lx += 18 + 8.2 * len(NAME[a]) + 22
    o.append(f'<text x="{L}" y="52" fill="{mut}" font-size="12">Claude Haiku 5.5, thinking off. Games per arm: ' + ', '.join(f'{NAME[a]} {R[a]["n"]}' for a in ARMS) + '</text>')
    k = len(ARMS)
    for i, (m, lab) in enumerate(zip(MS, LAB)):
        yc = T + (i + .5) * rowh
        o.append(f'<text x="{L-10}" y="{yc+4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        for j, a in enumerate(ARMS):
            d = R[a]["milestones"][m]
            y = yc + (j - (k - 1) / 2) * 9
            lo, hi = d["ci"]
            o.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col[a]}" stroke-width="2"/>')
            o.append(f'<circle cx="{sx(d["rate"]):.1f}" cy="{y:.1f}" r="4.5" fill="{col[a]}" stroke="{surf}" stroke-width="1.5"/>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
