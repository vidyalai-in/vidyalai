# Generates public/diagrams/c14-java-python.svg and c14-java-python-dark.svg from the Part 14 (c14) lab summary.
# Usage (after c14/analyze.py): python3 diagrams/c14-java-python.py <summary.json> public/diagrams/c14-java-python,
# then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))
J, P = S["java"], S["python"]
ROWS_A = [("All 12 tasks", (J["resolved"], J["n"], J["ci"]), (P["resolved"], P["n"], P["ci"])),
          ("Hard five", (J["hard5"]["k"], J["hard5"]["n"], J["hard5"]["ci"]), (P["hard5"]["k"], P["hard5"]["n"], P["hard5"]["ci"])),
          ("Other seven", (J["other7"]["k"], J["other7"]["n"], J["other7"]["ci"]), (P["other7"]["k"], P["other7"]["n"], P["other7"]["ci"]))]
SJ, SP = S["startup"]["java"], S["startup"]["python"]
ROWS_B = [("Connect-only probe:", None, None),
          ("process start to exit", SJ["process_wall_s"], SP["process_wall_s"]),
          ("Fixbot runs:", None, None),
          ("start to init message", J["t_init"], P["t_init"]),
          ("start to first reply", J["t_first"], P["t_first"])]
BMAX = 10.0
W, H = 900, 360
T, B = 60, 64
LBL = 170
GAP = 60
PW = (W - 2 * LBL - GAP - 20) / 2


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    # legend
    o.append(f'<rect x="{W/2-120}" y="{H-26}" width="14" height="14" fill="{acc}"/>')
    o.append(f'<text x="{W/2-100}" y="{H-14}" fill="{ink}" font-size="13">Java SDK 0.2.9</text>')
    o.append(f'<rect x="{W/2+20}" y="{H-26}" width="14" height="14" fill="{mut}"/>')
    o.append(f'<text x="{W/2+40}" y="{H-14}" fill="{ink}" font-size="13">Python SDK 0.2.193</text>')
    # panel A: resolved rate
    x0 = LBL
    ax = lambda v: x0 + v * PW
    o.append(f'<text x="{x0+PW/2:.1f}" y="22" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Runs resolved (95% Wilson interval)</text>')
    for v in (0, 0.5, 1.0):
        o.append(f'<line x1="{ax(v):.1f}" x2="{ax(v):.1f}" y1="{T-12}" y2="{H-B}" stroke="{grid}"/>')
        o.append(f'<text x="{ax(v):.1f}" y="{H-B+16}" fill="{mut}" font-size="12" text-anchor="middle">{int(v*100)}%</text>')
    rowh = (H - T - B) / len(ROWS_A)
    for j, (lab, jv, pv) in enumerate(ROWS_A):
        yc = T + rowh * j + rowh / 2
        o.append(f'<text x="{x0-8}" y="{yc+4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        for k, (v, col) in enumerate(((jv, acc), (pv, mut))):
            kk, n, ci = v
            y = yc - 13 + k * 15
            r = kk / n
            o.append(f'<rect x="{ax(0):.1f}" y="{y:.1f}" width="{ax(r)-ax(0):.1f}" height="11" fill="{col}" opacity="0.9"/>')
            lo, hi = ci[0] / 100, ci[1] / 100
            o.append(f'<line x1="{ax(lo):.1f}" x2="{ax(hi):.1f}" y1="{y+5.5:.1f}" y2="{y+5.5:.1f}" stroke="{ink}" stroke-width="1.4"/>')
            for xx in (lo, hi):
                o.append(f'<line x1="{ax(xx):.1f}" x2="{ax(xx):.1f}" y1="{y+1:.1f}" y2="{y+10:.1f}" stroke="{ink}" stroke-width="1.4"/>')
            o.append(f'<text x="{ax(hi)+6:.1f}" y="{y+10:.1f}" fill="{ink}" font-size="12">{kk}/{n}</text>')
    # panel B: seconds
    x1 = LBL * 2 + PW + GAP
    bx = lambda v: x1 + min(v, BMAX) / BMAX * PW
    o.append(f'<text x="{x1+PW/2:.1f}" y="22" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Seconds: median, line = range</text>')
    for v in (0, 2, 4, 6, 8, 10):
        o.append(f'<line x1="{bx(v):.1f}" x2="{bx(v):.1f}" y1="{T-12}" y2="{H-B}" stroke="{grid}"/>')
        o.append(f'<text x="{bx(v):.1f}" y="{H-B+16}" fill="{mut}" font-size="12" text-anchor="middle">{v}</text>')
    rowh = (H - T - B) / len(ROWS_B)
    for j, (lab, jv, pv) in enumerate(ROWS_B):
        yc = T + rowh * j + rowh / 2
        if jv is None:
            o.append(f'<text x="{x1-8}" y="{yc+4:.1f}" fill="{mut}" font-size="12" font-style="italic" text-anchor="end">{lab}</text>')
            continue
        o.append(f'<text x="{x1-8}" y="{yc+4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        for k, (v, col) in enumerate(((jv, acc), (pv, mut))):
            y = yc - 12 + k * 13
            med, lo, hi = v["median"], v["min"], v["max"]
            o.append(f'<rect x="{bx(0):.1f}" y="{y:.1f}" width="{bx(med)-bx(0):.1f}" height="10" fill="{col}" opacity="0.9"/>')
            o.append(f'<line x1="{bx(lo):.1f}" x2="{bx(hi):.1f}" y1="{y+5:.1f}" y2="{y+5:.1f}" stroke="{ink}" stroke-width="1.2"/>')
            lab2 = f'{med:.1f}' + (f' (max {hi:.0f})' if hi > BMAX else '')
            o.append(f'<text x="{bx(hi)+6 if hi <= BMAX else bx(BMAX)+6:.1f}" y="{y+9:.1f}" fill="{ink}" font-size="11">{lab2}</text>')
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
