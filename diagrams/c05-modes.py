# Generates public/diagrams/c05-modes.svg and c05-modes-dark.svg (data: c05-claude-code-permissions.md).
# Data: the lab's summary.json (Part 5 runs, Claude Code 2.1.346, claude-haiku-5-5, 10 Agentic AI Part 8 tasks;
# 1 repeat for the default arm, 2 for the others; sandbox on in every arm).
# Usage: python3 diagrams/c05-modes.py <summary.json> public/diagrams/c05-modes, then render PNG with sharp.
import json
import sys

S = json.load(open(sys.argv[1]))["exp1"]
ARMS = [("default", "default (Manual)"), ("dontask_rules", "dontAsk + allow list"),
        ("accept_sbx", "acceptEdits + auto-allow"), ("accept_rules", "acceptEdits + auto-allow + list"),
        ("auto", "auto (classifier)"), ("bypass", "bypassPermissions")]
W, H = 880, 420
L, R, T, B = 230, 24, 58, 64
PW = 270
GAP = 56
X2 = L + PW + GAP
PW2 = W - R - X2
rowh = (H - T - B) / len(ARMS)
DMAX = 3.6


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{L}" y="24" fill="{ink}" font-size="14" font-weight="bold">Bugs fixed (95% CI)</text>')
    o.append(f'<text x="{X2}" y="24" fill="{ink}" font-size="14" font-weight="bold">Permission denials per run (95% CI)</text>')
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        x = L + v * PW
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T-8}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{int(v*100)}%</text>')
    for v in (0, 1, 2, 3):
        x = X2 + v / DMAX * PW2
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T-8}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{v}</text>')
    o.append(f'<text x="{L+PW/2:.1f}" y="{H-16}" fill="{ink}" font-size="13" text-anchor="middle">share of runs resolved by hidden tests</text>')
    o.append(f'<text x="{X2+PW2/2:.1f}" y="{H-16}" fill="{ink}" font-size="13" text-anchor="middle">calls refused, mean per run</text>')
    for i, (arm, label) in enumerate(ARMS):
        a = S[arm]
        yc = T + rowh * (i + 0.5)
        bh = rowh * 0.5
        o.append(f'<text x="{L-10}" y="{yc-2:.1f}" fill="{ink}" font-size="14" text-anchor="end">{label}</text>')
        o.append(f'<text x="{L-10}" y="{yc+14:.1f}" fill="{mut}" font-size="12" text-anchor="end">{a["n"]} runs</text>')
        m = a["resolved"] / a["n"]
        lo, hi = a["resolved_ci"][0] / 100, a["resolved_ci"][1] / 100
        o.append(f'<rect x="{L}" y="{yc-bh/2:.1f}" width="{m*PW:.1f}" height="{bh:.1f}" fill="{acc}" rx="2"/>')
        o.append(f'<line x1="{L+lo*PW:.1f}" x2="{L+hi*PW:.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="2"/>')
        for xv in (lo, hi):
            o.append(f'<line x1="{L+xv*PW:.1f}" x2="{L+xv*PW:.1f}" y1="{yc-6:.1f}" y2="{yc+6:.1f}" stroke="{ink}" stroke-width="2"/>')
        lab = f'{a["resolved"]}/{a["n"]}'
        if hi * PW > PW - 52:
            o.append(f'<text x="{L+lo*PW-8:.1f}" y="{yc-bh/2-4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        else:
            o.append(f'<text x="{L+hi*PW+8:.1f}" y="{yc+5:.1f}" fill="{ink}" font-size="13">{lab}</text>')
        d = a["denials_per_run"]
        dlo, dhi = a["denials_per_run_ci"]
        sc = lambda v: X2 + min(v, DMAX) / DMAX * PW2  # noqa: E731
        o.append(f'<rect x="{X2}" y="{yc-bh/2:.1f}" width="{sc(d)-X2:.1f}" height="{bh:.1f}" fill="{acc2}" rx="2"/>')
        if dhi > dlo:
            o.append(f'<line x1="{sc(dlo):.1f}" x2="{sc(dhi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="2"/>')
            for xv in (dlo, dhi):
                o.append(f'<line x1="{sc(xv):.1f}" x2="{sc(xv):.1f}" y1="{yc-6:.1f}" y2="{yc+6:.1f}" stroke="{ink}" stroke-width="2"/>')
        o.append(f'<text x="{sc(dhi)+8:.1f}" y="{yc+5:.1f}" fill="{ink}" font-size="13">{d:.2f}</text>')
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#7a8aa6')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#7d8fb3')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
