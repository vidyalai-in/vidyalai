# Generates public/diagrams/c13-fixbot-vs-cli.svg and c13-fixbot-vs-cli-dark.svg from the Part 13 (c13) lab summary.
# Usage: python3 diagrams/c13-fixbot-vs-cli.py <summary.json> public/diagrams/c13-fixbot-vs-cli, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))["arms"]
ARMS = [("fixbot", "fixbot (Agent SDK)"), ("cli", "claude -p")]
W, H = 920, 380
LBL = 150
P1 = (LBL + 14, 470)      # resolved %
P2 = (650, W - 110)        # cost and wall time
def frac(s):
    k, n = s.split("/"); return int(k), int(n)
def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="22" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Resolved by the hidden tests</text>')
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="40" fill="{mut}" font-size="12" text-anchor="middle">share of runs; whiskers: 95% Wilson interval</text>')
    groups = [("All 12 tasks", "resolved", "ci"), ("5 hardest", "hard5", "hard5_ci"), ("Other 7", "other7", "other7_ci")]
    top, rowh, gap = 84, 30, 34
    def x1(v): return P1[0] + v / 100 * (P1[1] - P1[0])
    bot = top + len(groups) * (2 * rowh + gap) - gap
    for v in range(0, 101, 25):
        o.append(f'<line x1="{x1(v):.1f}" x2="{x1(v):.1f}" y1="{top-6}" y2="{bot:.1f}" stroke="{grid}"/>')
        o.append(f'<text x="{x1(v):.1f}" y="{bot+16:.1f}" fill="{mut}" font-size="11" text-anchor="middle">{v}%</text>')
    y = top
    for gname, key, cikey in groups:
        o.append(f'<text x="8" y="{y-8:.1f}" fill="{ink}" font-size="13" font-weight="bold">{gname}</text>')
        for a, al in ARMS:
            d = S[a]
            k, n = (d["resolved"], d["n"]) if key == "resolved" else frac(d[key])
            p = 100 * k / n
            lo, hi = d[cikey]
            yc = y + rowh / 2
            col, op = (acc, "0.9") if a == "fixbot" else (mut, "0.6")
            o.append(f'<text x="{LBL}" y="{yc+4:.1f}" fill="{mut}" font-size="12" text-anchor="end">{al}</text>')
            o.append(f'<rect x="{x1(0):.1f}" y="{yc-9:.1f}" width="{x1(p)-x1(0):.1f}" height="18" fill="{col}" opacity="{op}"/>')
            o.append(f'<line x1="{x1(lo):.1f}" x2="{x1(hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="1.5"/>')
            for xx in (lo, hi):
                o.append(f'<line x1="{x1(xx):.1f}" x2="{x1(xx):.1f}" y1="{yc-5:.1f}" y2="{yc+5:.1f}" stroke="{ink}" stroke-width="1.5"/>')
            tx = min(x1(hi) + 6, P1[1] + 4)
            o.append(f'<text x="{tx:.1f}" y="{yc+4:.1f}" fill="{ink}" font-size="12">{k}/{n}</text>')
            y += rowh
        y += gap
    # right panels
    panels = [("List-price estimate per run", "mean USD; whiskers: 95% bootstrap", "cost_mean", "cost_ci", lambda v: f"${v:.3f}", 60),
              ("Wall time per run", "mean seconds; whiskers: 95% bootstrap", "wall_mean", "wall_ci", lambda v: f"{v:.0f} s", 250)]
    for pi, (title, sub, mk, ck, fmt, ytop) in enumerate(panels):
        o.append(f'<text x="{(P2[0]+P2[1])/2}" y="{ytop-38}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">{title}</text>')
        o.append(f'<text x="{(P2[0]+P2[1])/2}" y="{ytop-20}" fill="{mut}" font-size="12" text-anchor="middle">{sub}</text>')
        vmax = max(S[a][ck][1] for a, _ in ARMS) * 1.25
        def x2(v): return P2[0] + v / vmax * (P2[1] - P2[0])
        step = next(s for s in (0.005, 0.01, 0.02, 0.05, 30, 60, 120, 300) if vmax / s <= 4.5 and (s < 1) == (vmax < 1))
        pbot = ytop + 2 * rowh
        v = 0.0
        while v <= vmax + 1e-12:
            o.append(f'<line x1="{x2(v):.1f}" x2="{x2(v):.1f}" y1="{ytop-6}" y2="{pbot:.1f}" stroke="{grid}"/>')
            lab = f"${v:.2f}" if vmax < 1 else f"{v:.0f} s"
            o.append(f'<text x="{x2(v):.1f}" y="{pbot+16:.1f}" fill="{mut}" font-size="11" text-anchor="middle">{lab}</text>')
            v += step
        yy = ytop
        for a, al in ARMS:
            d = S[a]; m = d[mk]; lo, hi = d[ck]
            yc = yy + rowh / 2
            col, op = (acc, "0.9") if a == "fixbot" else (mut, "0.6")
            o.append(f'<text x="{P2[0]-8}" y="{yc+4:.1f}" fill="{mut}" font-size="12" text-anchor="end">{al}</text>')
            o.append(f'<rect x="{x2(0):.1f}" y="{yc-9:.1f}" width="{x2(m)-x2(0):.1f}" height="18" fill="{col}" opacity="{op}"/>')
            o.append(f'<line x1="{x2(lo):.1f}" x2="{x2(hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="1.5"/>')
            for xx in (lo, hi):
                o.append(f'<line x1="{x2(xx):.1f}" x2="{x2(xx):.1f}" y1="{yc-5:.1f}" y2="{yc+5:.1f}" stroke="{ink}" stroke-width="1.5"/>')
            o.append(f'<text x="{x2(hi)+6:.1f}" y="{yc+4:.1f}" fill="{ink}" font-size="12">{fmt(m)}</text>')
            yy += rowh
    o.append('</svg>')
    return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
