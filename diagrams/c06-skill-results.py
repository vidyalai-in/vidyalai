# Generates public/diagrams/c06-skill-results.svg and c06-skill-results-dark.svg (data: c06-claude-code-skills.md).
# Data: the lab's chart.json (Part 6 runs, Claude Code 2.1.346, claude-haiku-5-5): per arm, the share of the
# 8 release-checklist checks passed (mean and bootstrap 95% CI over runs) and the tokens the arm adds to the
# first request of a session, measured against the no-instructions arm with the same one-line prompt.
# Usage: python3 diagrams/c06-skill-results.py <chart.json> public/diagrams/c06-skill-results, then render PNG with sharp.
import json
import sys

S = json.load(open(sys.argv[1]))
ARMS = S["arms"]          # list of {label, sub, adherence: [m, lo, hi], tokens}
W, H = 860, 440
L, R, T, B = 214, 24, 58, 64
PW = 320
GAP = 54
X2 = L + PW + GAP
PW2 = W - R - X2
rowh = (H - T - B) / len(ARMS)
maxtok = S.get("maxtok", 800)


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{L}" y="24" fill="{ink}" font-size="14" font-weight="bold">Checklist steps followed (mean, 95% CI)</text>')
    o.append(f'<text x="{X2}" y="24" fill="{ink}" font-size="14" font-weight="bold">Tokens added to every request</text>')
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        x = L + v * PW
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T-8}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{int(v*100)}%</text>')
    step = S.get("tickstep", 200)
    for v in range(0, maxtok + 1, step):
        x = X2 + v / maxtok * PW2
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T-8}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{v:,}</text>')
    o.append(f'<text x="{L+PW/2:.1f}" y="{H-16}" fill="{ink}" font-size="13" text-anchor="middle">share of the 8 checks, per run (should-trigger prompts)</text>')
    o.append(f'<text x="{X2+PW2/2:.1f}" y="{H-16}" fill="{ink}" font-size="13" text-anchor="middle">first-request tokens vs no instructions</text>')
    for i, a in enumerate(ARMS):
        yc = T + rowh * (i + 0.5)
        o.append(f'<text x="{L-10}" y="{yc-2:.1f}" fill="{ink}" font-size="14" text-anchor="end">{a["label"]}</text>')
        o.append(f'<text x="{L-10}" y="{yc+15:.1f}" fill="{mut}" font-size="12" text-anchor="end">{a["sub"]}</text>')
        m, lo, hi = a["adherence"]
        bh = rowh * 0.5
        o.append(f'<rect x="{L}" y="{yc-bh/2:.1f}" width="{m*PW:.1f}" height="{bh:.1f}" fill="{acc}" rx="2"/>')
        if hi - lo > 1e-9:
            o.append(f'<line x1="{L+lo*PW:.1f}" x2="{L+hi*PW:.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="2"/>')
            for xv in (lo, hi):
                o.append(f'<line x1="{L+xv*PW:.1f}" x2="{L+xv*PW:.1f}" y1="{yc-6:.1f}" y2="{yc+6:.1f}" stroke="{ink}" stroke-width="2"/>')
        if L + hi * PW + 8 > L + PW - 40:
            o.append(f'<text x="{L+min(m, lo)*PW-8:.1f}" y="{yc+5:.1f}" fill="{surf}" font-size="13" font-weight="bold" text-anchor="end">{m*100:.0f}%</text>')
        else:
            o.append(f'<text x="{L+hi*PW+8:.1f}" y="{yc+5:.1f}" fill="{ink}" font-size="13">{m*100:.0f}%</text>')
        d = a["tokens"]
        w = max(0, d) / maxtok * PW2
        o.append(f'<rect x="{X2}" y="{yc-bh/2:.1f}" width="{w:.1f}" height="{bh:.1f}" fill="{acc2}" rx="2"/>')
        o.append(f'<text x="{X2+w+8:.1f}" y="{yc+5:.1f}" fill="{ink}" font-size="13">{"+" if d >= 0.5 else ""}{d:,.0f}</text>')
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#7a8aa6')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#7d8fb3')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
