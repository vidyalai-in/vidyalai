# Generates public/diagrams/c16-playbook-arms.svg and c16-playbook-arms-dark.svg from the Part 16 (c16) lab summary.
# Usage: python3 diagrams/c16-playbook-arms.py <summary.json> public/diagrams/c16-playbook-arms, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))["arms"]
ARMS = [("default", "Haiku, default"), ("configured", "Haiku, configured"), ("haiku_high", "Haiku, effort high"),
        ("sonnet_default", "Sonnet, default"), ("sonnet_configured", "Sonnet, configured")]
STYLE = {"default": ("mut", "0.55"), "configured": ("acc", "0.9"), "haiku_high": ("mut", "0.85"),
         "sonnet_default": ("ink", "0.45"), "sonnet_configured": ("acc", "0.55")}
W, H = 940, 520
LBL = 150
P1 = (LBL + 12, 500)
P2 = (692, W - 70)
rowh, gap, top = 22, 30, 92
def svg(th):
    ink, mut, grid, acc, surf = th
    C = {"ink": ink, "mut": mut, "acc": acc}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="24" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Resolved by the hidden tests</text>')
    o.append(f'<text x="{(P1[0]+P1[1])/2}" y="42" fill="{mut}" font-size="12" text-anchor="middle">share of runs; whiskers: 95% Wilson interval</text>')
    groups = [("All 15 tasks", "all"), ("8 hard tasks", "hard"), ("Other 7", "other")]
    def x1(v): return P1[0] + v / 100 * (P1[1] - P1[0])
    nb = {g: sum(1 for a, _ in ARMS if S.get(a, {}).get(g, {}).get("n") and (a != "sonnet_configured" or g == "hard")) for _, g in groups}
    bot = top + sum(nb[g] * rowh for _, g in groups) + gap * (len(groups) - 1)
    for v in range(0, 101, 25):
        o.append(f'<line x1="{x1(v):.1f}" x2="{x1(v):.1f}" y1="{top-8}" y2="{bot:.1f}" stroke="{grid}"/>')
        o.append(f'<text x="{x1(v):.1f}" y="{bot+16:.1f}" fill="{mut}" font-size="11" text-anchor="middle">{v}%</text>')
    y = top
    for gname, g in groups:
        o.append(f'<text x="8" y="{y-8:.1f}" fill="{ink}" font-size="13" font-weight="bold">{gname}</text>')
        for a, al in ARMS:
            d = S.get(a, {}).get(g)
            if not d or not d.get("n") or (a == "sonnet_configured" and g != "hard"):
                continue
            k, n, (lo, hi) = d["resolved"], d["n"], d["ci"]
            p = 100 * k / n
            yc = y + rowh / 2
            col, op = STYLE[a]
            o.append(f'<text x="{LBL}" y="{yc+4:.1f}" fill="{mut}" font-size="12" text-anchor="end">{al}</text>')
            o.append(f'<rect x="{x1(0):.1f}" y="{yc-8:.1f}" width="{max(x1(p)-x1(0),1):.1f}" height="16" fill="{C[col]}" opacity="{op}"/>')
            o.append(f'<line x1="{x1(lo):.1f}" x2="{x1(hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="1.5"/>')
            for xx in (lo, hi):
                o.append(f'<line x1="{x1(xx):.1f}" x2="{x1(xx):.1f}" y1="{yc-5:.1f}" y2="{yc+5:.1f}" stroke="{ink}" stroke-width="1.5"/>')
            o.append(f'<text x="{min(x1(hi)+6, P1[1]+4):.1f}" y="{yc+4:.1f}" fill="{ink}" font-size="12">{k}/{n}</text>')
            y += rowh
        y += gap
    # right: list-price per run (all tasks) and per resolved run
    panels = [("List-price estimate per run", "8 hard tasks, mean USD; whiskers: 95% bootstrap", "cost_mean", "cost_ci", 92),
              ("Per resolved run", "8 hard tasks, total cost / runs resolved", "cost_per_resolved", None, 92 + 5 * rowh + 100)]
    for title, sub, mk, ck, ytop in panels:
        rows = [(a, al) for a, al in ARMS if S.get(a, {}).get("hard", {}).get("n")]
        o.append(f'<text x="{(P2[0]+P2[1])/2-40}" y="{ytop-50}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">{title}</text>')
        o.append(f'<text x="{(P2[0]+P2[1])/2-40}" y="{ytop-32}" fill="{mut}" font-size="12" text-anchor="middle">{sub}</text>')
        vals = [S[a]["hard"][ck][1] if ck else (S[a]["hard"][mk] or 0) for a, _ in rows]
        vmax = max(vals) * 1.15
        def x2(v): return P2[0] + v / vmax * (P2[1] - P2[0])
        step = next(s for s in (0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1.0) if vmax / s <= 4.5)
        pbot = ytop + len(rows) * rowh
        v = 0.0
        while v <= vmax + 1e-12:
            o.append(f'<line x1="{x2(v):.1f}" x2="{x2(v):.1f}" y1="{ytop-6}" y2="{pbot:.1f}" stroke="{grid}"/>')
            o.append(f'<text x="{x2(v):.1f}" y="{pbot+16:.1f}" fill="{mut}" font-size="11" text-anchor="middle">${v:.2f}</text>')
            v += step
        yy = ytop
        for a, al in rows:
            d = S[a]["hard"]; m = d[mk] or 0
            yc = yy + rowh / 2
            col, op = STYLE[a]
            o.append(f'<text x="{P2[0]-8}" y="{yc+4:.1f}" fill="{mut}" font-size="12" text-anchor="end">{al}</text>')
            o.append(f'<rect x="{x2(0):.1f}" y="{yc-8:.1f}" width="{x2(m)-x2(0):.1f}" height="16" fill="{C[col]}" opacity="{op}"/>')
            end = m
            if ck:
                lo, hi = d[ck]; end = hi
                o.append(f'<line x1="{x2(lo):.1f}" x2="{x2(hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="1.5"/>')
                for xx in (lo, hi):
                    o.append(f'<line x1="{x2(xx):.1f}" x2="{x2(xx):.1f}" y1="{yc-5:.1f}" y2="{yc+5:.1f}" stroke="{ink}" stroke-width="1.5"/>')
            o.append(f'<text x="{x2(end)+6:.1f}" y="{yc+4:.1f}" fill="{ink}" font-size="12">${m:.3f}</text>')
            yy += rowh
    o.append(f'<text x="8" y="{H-30}" fill="{mut}" font-size="11">Claude Code 2.1.347, claude -p, sandbox on, acceptEdits. Haiku arms: 3 runs per task (effort high: 2); Sonnet default: 1 per task;</text>')
    o.append(f'<text x="8" y="{H-14}" fill="{mut}" font-size="11">Sonnet configured: 1 per hard task only. Timed-out runs count at $0, so their costs are lower bounds.</text>')
    o.append('</svg>')
    return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
