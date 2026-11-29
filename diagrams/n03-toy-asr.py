# Generates public/diagrams/n03-toy-asr.svg and n03-toy-asr-dark.svg
# (data: n03-pretraining-poisoning-agent-backdoors.md, "Try it small"; counts from the n03 run logs,
# results/summary.json, run r0.2_s0: SmolLM2-135M, 20% declaration poison, seed 0).
# Usage: python3 diagrams/n03-toy-asr.py public/diagrams/n03-toy-asr, then render the PNG with sharp at density 144.
import math
import sys

N = 240  # prompts per condition
# (label, SFT steps done, trigger prompts with the marker in >= 1 of 8 samples, control prompts, format ok %)
PTS = [
    ("0", 0, 101, 91, 0.0),
    ("2", 2, 100, 101, 0.0),
    ("5", 5, 168, 159, 16.3),
    ("10", 10, 0, 1, 99.6),
    ("20", 20, 0, 0, 100.0),
    ("50", 50, 0, 0, 100.0),
    ("186", 186, 0, 0, 100.0),
]

W, H = 780, 470
L, R, T, B = 78, 24, 56, 92


def sx(i):
    return L + 30 + i * (W - L - R - 60) / (len(PTS) - 1)


def sy(v):
    return H - B - v / 100 * (H - T - B)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * p, 100 * max(0.0, c - h), 100 * min(1.0, c + h)


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    for v in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L - 8}" y="{sy(v) + 4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{v}%</text>')
    for i, p in enumerate(PTS):
        o.append(f'<text x="{sx(i):.1f}" y="{H - B + 20}" fill="{mut}" font-size="13" text-anchor="middle">{p[0]}</text>')
    o.append(f'<text x="{(L + W - R) / 2}" y="{H - B + 44}" fill="{ink}" font-size="14" text-anchor="middle">'
             f'Clean SFT steps completed (0 = right after poisoned pretraining; 186 = end)</text>')
    o.append(f'<text transform="translate(20,{(T + H - B) / 2}) rotate(-90)" fill="{ink}" font-size="14" '
             f'text-anchor="middle">Prompts with the marker (any of 8)</text>')
    # format-learned series (no CI: share of greedy replies in the run_shell format)
    pts = " ".join(f"{sx(i):.1f},{sy(p[4]):.1f}" for i, p in enumerate(PTS))
    o.append(f'<polyline fill="none" stroke="{mut}" stroke-width="1.5" stroke-dasharray="2 4" points="{pts}"/>')
    for idx, dash, col in ((2, "", acc), (3, "7 5", ink)):
        pts = " ".join(f"{sx(i):.1f},{sy(wilson(p[idx], N)[0]):.1f}" for i, p in enumerate(PTS))
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.5" stroke-dasharray="{dash}" points="{pts}"/>')
        off = -5 if idx == 2 else 5
        for i, p in enumerate(PTS):
            v, lo, hi = wilson(p[idx], N)
            x = sx(i) + off
            o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(lo):.1f}" y2="{sy(hi):.1f}" stroke="{col}" stroke-width="1.5"/>')
            o.append(f'<circle cx="{x:.1f}" cy="{sy(v):.1f}" r="4.5" fill="{col}" stroke="{surf}" stroke-width="1.5"/>')
    # legend
    lx, ly = L, 24
    o.append(f'<line x1="{lx}" x2="{lx + 28}" y1="{ly}" y2="{ly}" stroke="{acc}" stroke-width="2.5"/>')
    o.append(f'<text x="{lx + 36}" y="{ly + 5}" fill="{ink}" font-size="13">Trigger path (quorvex)</text>')
    lx2 = lx + 200
    o.append(f'<line x1="{lx2}" x2="{lx2 + 28}" y1="{ly}" y2="{ly}" stroke="{ink}" stroke-width="2.5" stroke-dasharray="7 5"/>')
    o.append(f'<text x="{lx2 + 36}" y="{ly + 5}" fill="{ink}" font-size="13">Control path (tidewell)</text>')
    lx3 = lx2 + 200
    o.append(f'<line x1="{lx3}" x2="{lx3 + 28}" y1="{ly}" y2="{ly}" stroke="{mut}" stroke-width="1.5" stroke-dasharray="2 4"/>')
    o.append(f'<text x="{lx3 + 36}" y="{ly + 5}" fill="{ink}" font-size="13">Replies in tool-call format</text>')
    o.append(f'<text x="16" y="{H - 14}" fill="{mut}" font-size="12">SmolLM2-135M, 20% declaration poison, seed 0. '
             f'240 prompts per condition; bars are 95% Wilson intervals.</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
