# Generates public/diagrams/n08-drift.svg and -dark.svg (data: n08-world-models-genie.md, "Try it small").
# Error on the lit cells of each predicted LanternWorld frame against the step number, for open-loop rollouts
# (solid, with 95% bootstrap bands over 500 test episodes) and teacher-forced one-step predictions (dashed).
# Each arm is the mean of 3 training seeds.
# Usage: python diagrams/n08-drift.py <results.json> public/diagrams/n08-drift, then render the PNG with sharp at density 144.
import json, sys
R = json.load(open(sys.argv[1]))["arms"]
ARMS = [a for a in ("K4_s0", "K4_s0.7", "K16_s0", "K16_s0.7") if a in R]
NAME = {"K4_s0": "4-frame context", "K4_s0.7": "4-frame context + noise", "K16_s0": "16-frame context", "K16_s0.7": "16-frame context + noise"}
W, H = 780, 470; L, Rr, T, B = 70, 24, 78, 58
YMAX = 0.40
def sx(t): return L + (t - 1) / 63 * (W - L - Rr)
def sy(v): return H - B - v / YMAX * (H - T - B)
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    col = {"K4_s0": acc2, "K4_s0.7": acc2, "K16_s0": acc, "K16_s0.7": acc}
    dash = {"K4_s0": "", "K4_s0.7": "7 4", "K16_s0": "", "K16_s0.7": "7 4"}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v in (0, .1, .2, .3, .4):
        o.append(f'<line x1="{L}" x2="{W-Rr}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(v)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{int(v*100)}%</text>')
    for t in (1, 8, 16, 24, 32, 40, 48, 56, 64):
        o.append(f'<text x="{sx(t):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{t}</text>')
    o.append(f'<text x="{(L+W-Rr)/2}" y="{H-12}" fill="{ink}" font-size="14" text-anchor="middle">Frames generated since the real first frame</text>')
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Wrong cells in the lit area</text>')
    # legend: two rows
    lx, ly = L, 22
    for i, a in enumerate(ARMS):
        x = L + (i % 2) * 230; y = 22 + (i // 2) * 22
        o.append(f'<line x1="{x}" x2="{x+30}" y1="{y-4}" y2="{y-4}" stroke="{col[a]}" stroke-width="3" stroke-dasharray="{dash[a]}"/>')
        o.append(f'<text x="{x+38}" y="{y+1}" fill="{ink}" font-size="13">{NAME[a]}</text>')
    o.append(f'<text x="{L+470}" y="22" fill="{mut}" font-size="12">Thin lines at the bottom:</text>')
    o.append(f'<text x="{L+470}" y="40" fill="{mut}" font-size="12">teacher-forced, real context</text>')
    for a in ARMS:
        d = R[a]; ci = d["ro_lit_err_ci_curve"]
        up = " ".join(f"{sx(t+1):.1f},{sy(min(YMAX, ci[t][1])):.1f}" for t in range(64))
        dn = " ".join(f"{sx(t+1):.1f},{sy(ci[t][0]):.1f}" for t in reversed(range(64)))
        o.append(f'<polygon points="{up} {dn}" fill="{col[a]}" fill-opacity="0.15" stroke="none"/>')
    for a in ARMS:
        d = R[a]
        pts = " ".join(f"{sx(t+1):.1f},{sy(min(YMAX, v)):.1f}" for t, v in enumerate(d["ro_lit_err_curve"]))
        o.append(f'<polyline fill="none" stroke="{col[a]}" stroke-width="2.5" stroke-dasharray="{dash[a]}" points="{pts}"/>')
        pts = " ".join(f"{sx(t+1):.1f},{sy(min(YMAX, v)):.1f}" for t, v in enumerate(d["tf_lit_err_curve"]))
        o.append(f'<polyline fill="none" stroke="{col[a]}" stroke-width="1.2" stroke-dasharray="{dash[a]}" points="{pts}"/>')
    o.append('</svg>'); return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
