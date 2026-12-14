# Generates public/diagrams/c07-qa-arms.svg and c07-qa-arms-dark.svg from the Part 7 (c07) lab summary.
# Usage: python3 diagrams/c07-qa-arms.py <summary.json> public/diagrams/c07-qa-arms, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))
GROUPS = [("qa_haiku_targeted", "12 targeted questions"), ("qa_haiku_broad", "4 broad sweeps"),
          ("qa_haiku_read", "3 read-heavy questions")]
ARMS = [("default", "Default"), ("explore", "Explore asked"), ("nosub", "Agent tool denied")]
ROWS = [(g, a, gl, al) for g, gl in GROUPS for a, al in ARMS if a in S[g]]
GSTART = {}
for i, (g, a, gl, al) in enumerate(ROWS):
    GSTART.setdefault(g, i)
W, H = 820, 540
T, B = 62, 60
LBL = 168
P1 = (LBL + 14, 470)           # left panel: tokens per question, main + subagent
P2 = (540, W - 60)             # right panel: list-price per question
GAP = 22                       # extra space between the two groups
ROW = (H - T - B - GAP * (len(GROUPS) - 1)) / len(ROWS)
TMAX = max(S[g][a]["total_tokens"]["hi"] for g, a, _, _ in ROWS) * 1.05
CMAX = max(S[g][a]["cost"]["hi"] for g, a, _, _ in ROWS) * 1.18
def x1(v): return P1[0] + v / TMAX * (P1[1] - P1[0])
def x2(v): return P2[0] + v / CMAX * (P2[1] - P2[0])
def yc(i): return T + ROW * i + ROW / 2 + GAP * sum(1 for g in GROUPS[1:] if i >= GSTART[g[0]])
def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="22" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Tokens per question</text>')
    o.append(f'<text x="{(P2[0]+P2[1])/2}" y="22" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">List-price estimate per question</text>')
    # legend for the token bars
    o.append(f'<rect x="{P1[0]}" y="32" width="12" height="12" fill="{acc}" opacity="0.85"/>')
    o.append(f'<text x="{P1[0]+17}" y="43" fill="{mut}" font-size="12">main conversation</text>')
    o.append(f'<rect x="{P1[0]+140}" y="32" width="12" height="12" fill="{mut}" opacity="0.55"/>')
    o.append(f'<text x="{P1[0]+157}" y="43" fill="{mut}" font-size="12">subagent</text>')
    step = 50000 if TMAX > 150000 else 25000
    v = 0
    while v <= TMAX:
        o.append(f'<line x1="{x1(v):.1f}" x2="{x1(v):.1f}" y1="{T-8}" y2="{H-B}" stroke="{grid}"/>')
        o.append(f'<text x="{x1(v):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="middle">{v//1000}K</text>')
        v += step
    cstep = 0.004
    v = 0.0
    while v <= CMAX + 1e-12:
        o.append(f'<line x1="{x2(v):.1f}" x2="{x2(v):.1f}" y1="{T-8}" y2="{H-B}" stroke="{grid}"/>')
        o.append(f'<text x="{x2(v):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="middle">${v:.3f}</text>')
        v += cstep
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="{H-14}" fill="{mut}" font-size="12" text-anchor="middle">mean of all tokens sent and received</text>')
    o.append(f'<text x="{(P2[0]+P2[1])/2}" y="{H-14}" fill="{mut}" font-size="12" text-anchor="middle">mean USD; whiskers: 95% bootstrap interval</text>')
    for gi, (g, gl) in enumerate(GROUPS):
        y0 = yc(GSTART[g]) - ROW / 2
        o.append(f'<text x="8" y="{y0+2:.1f}" fill="{ink}" font-size="12" font-weight="bold">{gl}</text>')
    for i, (g, a, gl, al) in enumerate(ROWS):
        d = S[g][a]; y = yc(i); bh = ROW * 0.52
        main = d["main_tokens"]["mean"]; sub = d["sub_tokens"]["mean"]
        o.append(f'<text x="{LBL}" y="{y+1:.1f}" fill="{ink}" font-size="13" text-anchor="end">{al}</text>')
        o.append(f'<text x="{LBL}" y="{y+15:.1f}" fill="{mut}" font-size="11" text-anchor="end">{d["correct"]}/{d["n"]} correct</text>')
        o.append(f'<rect x="{x1(0):.1f}" y="{y-bh/2:.1f}" width="{x1(main)-x1(0):.1f}" height="{bh:.1f}" fill="{acc}" opacity="0.85"/>')
        if sub > 0:
            o.append(f'<rect x="{x1(main):.1f}" y="{y-bh/2:.1f}" width="{x1(main+sub)-x1(main):.1f}" height="{bh:.1f}" fill="{mut}" opacity="0.55"/>')
        o.append(f'<text x="{x1(main+sub)+6:.1f}" y="{y+4:.1f}" fill="{ink}" font-size="12">{(main+sub)/1000:.0f}K</text>')
        c = d["cost"]
        o.append(f'<rect x="{x2(0):.1f}" y="{y-bh/2:.1f}" width="{x2(c["mean"])-x2(0):.1f}" height="{bh:.1f}" fill="{mut}" opacity="0.8"/>')
        o.append(f'<line x1="{x2(c["lo"]):.1f}" x2="{x2(c["hi"]):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ink}" stroke-width="1.6"/>')
        for xx in (c["lo"], c["hi"]):
            o.append(f'<line x1="{x2(xx):.1f}" x2="{x2(xx):.1f}" y1="{y-6:.1f}" y2="{y+6:.1f}" stroke="{ink}" stroke-width="1.6"/>')
        o.append(f'<text x="{x2(c["hi"])+6:.1f}" y="{y+4:.1f}" fill="{ink}" font-size="12">${c["mean"]:.4f}</text>')
    o.append('</svg>')
    return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
