# Generates public/diagrams/c12-parallel-arms.svg and c12-parallel-arms-dark.svg from the Part 12 (c12) lab summary.
# Usage: python3 diagrams/c12-parallel-arms.py <summary.json> public/diagrams/c12-parallel-arms, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))
SETS = [("long", "4 sqlglot fixes (minutes each)"), ("short", "4 sqlparse fixes (seconds each)")]
ARMS = [("seq", "Sequential, 4 sessions"), ("one", "One session, all 4"), ("sub", "One session, 4 subagents"),
        ("par", "Parallel, 4 worktrees")]
W, H = 860, 600
T, B = 70, 44
LBL = 196
P1 = (LBL + 16, 520)          # left panel: end-to-end wall time
P2 = (600, W - 70)            # right panel: list-price per batch
GAP = 48
ROWS = [(s, a, sl, al) for s, sl in SETS for a, al in ARMS if f"{s}/{a}" in S]
NR = len(ROWS)
ROW = (H - T - B - GAP) / NR
def yc(i):
    g = 1 if ROWS[i][0] == "short" else 0
    return T + ROW * i + ROW / 2 + GAP * g
def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="22" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">End-to-end wall time, merge included</text>')
    o.append(f'<text x="{(P2[0]+P2[1])/2}" y="22" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">List-price estimate per batch of 4</text>')
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="40" fill="{mut}" font-size="12" text-anchor="middle">mean; whiskers: 95% t interval over repeats</text>')
    o.append(f'<text x="{(P2[0]+P2[1])/2}" y="40" fill="{mut}" font-size="12" text-anchor="middle">mean USD; whiskers: 95% t interval</text>')
    for s, sl in SETS:
        idx = [i for i, r in enumerate(ROWS) if r[0] == s]
        if not idx:
            continue
        top = yc(idx[0]) - ROW / 2
        bot = yc(idx[-1]) + ROW / 2
        o.append(f'<text x="8" y="{top-6:.1f}" fill="{ink}" font-size="13" font-weight="bold">{sl}</text>')
        unit = 60.0 if s == "long" else 1.0
        uname = "min" if s == "long" else "s"
        wmax = max((S[f"{s}/{a}"]["wall_s"]["hi"] or S[f"{s}/{a}"]["wall_s"]["mean"]) for ss, a, _x, _y in ROWS if ss == s) / unit * 1.12
        cmax = max((S[f"{s}/{a}"]["cost"]["hi"] or S[f"{s}/{a}"]["cost"]["mean"]) for ss, a, _x, _y in ROWS if ss == s) * 1.22
        def x1(v): return P1[0] + v / wmax * (P1[1] - P1[0])
        def x2(v): return P2[0] + v / cmax * (P2[1] - P2[0])
        wstep = next(st for st in (1, 2, 5, 10, 20, 30, 60, 120) if wmax / st <= 6)
        v = 0
        while v <= wmax:
            o.append(f'<line x1="{x1(v):.1f}" x2="{x1(v):.1f}" y1="{top:.1f}" y2="{bot:.1f}" stroke="{grid}"/>')
            o.append(f'<text x="{x1(v):.1f}" y="{bot+14:.1f}" fill="{mut}" font-size="11" text-anchor="middle">{v:g} {uname}</text>')
            v += wstep
        cstep = next(st for st in (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5) if cmax / st <= 4.5)
        v = 0.0
        while v <= cmax + 1e-12:
            o.append(f'<line x1="{x2(v):.1f}" x2="{x2(v):.1f}" y1="{top:.1f}" y2="{bot:.1f}" stroke="{grid}"/>')
            o.append(f'<text x="{x2(v):.1f}" y="{bot+14:.1f}" fill="{mut}" font-size="11" text-anchor="middle">${v:.{2 if cstep >= 0.01 else 3}f}</text>')
            v += cstep
        for i in idx:
            _, a, _, al = ROWS[i]
            d = S[f"{s}/{a}"]
            y = yc(i); bh = ROW * 0.5
            o.append(f'<text x="{LBL}" y="{y+1:.1f}" fill="{ink}" font-size="13" text-anchor="end">{al}</text>')
            r = d["resolved"]
            o.append(f'<text x="{LBL}" y="{y+15:.1f}" fill="{mut}" font-size="11" text-anchor="end">{r["k"]}/{r["n"]} fixes pass the hidden tests</text>')
            w = d["wall_s"]
            col = acc if a == "par" else mut
            op = "0.9" if a == "par" else "0.6"
            o.append(f'<rect x="{x1(0):.1f}" y="{y-bh/2:.1f}" width="{x1(w["mean"]/unit)-x1(0):.1f}" height="{bh:.1f}" fill="{col}" opacity="{op}"/>')
            if w["lo"] is not None:
                lo, hi = max(w["lo"], 0) / unit, w["hi"] / unit
                o.append(f'<line x1="{x1(lo):.1f}" x2="{x1(hi):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ink}" stroke-width="1.5"/>')
                for xx in (lo, hi):
                    o.append(f'<line x1="{x1(xx):.1f}" x2="{x1(xx):.1f}" y1="{y-5:.1f}" y2="{y+5:.1f}" stroke="{ink}" stroke-width="1.5"/>')
                tx = x1(hi) + 6
            else:
                tx = x1(w["mean"] / unit) + 6
            lab = f'{w["mean"]/unit:.1f} min' if s == "long" else f'{w["mean"]:.0f} s'
            o.append(f'<text x="{tx:.1f}" y="{y+4:.1f}" fill="{ink}" font-size="12">{lab}</text>')
            c = d["cost"]
            o.append(f'<rect x="{x2(0):.1f}" y="{y-bh/2:.1f}" width="{x2(c["mean"])-x2(0):.1f}" height="{bh:.1f}" fill="{col}" opacity="{op}"/>')
            if c["lo"] is not None:
                lo, hi = max(c["lo"], 0), c["hi"]
                o.append(f'<line x1="{x2(lo):.1f}" x2="{x2(hi):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ink}" stroke-width="1.5"/>')
                for xx in (lo, hi):
                    o.append(f'<line x1="{x2(xx):.1f}" x2="{x2(xx):.1f}" y1="{y-5:.1f}" y2="{y+5:.1f}" stroke="{ink}" stroke-width="1.5"/>')
                tx = x2(hi) + 6
            else:
                tx = x2(c["mean"]) + 6
            o.append(f'<text x="{tx:.1f}" y="{y+4:.1f}" fill="{ink}" font-size="12">${c["mean"]:.3f}</text>')
    o.append('</svg>')
    return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
