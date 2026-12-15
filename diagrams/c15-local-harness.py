# Generates public/diagrams/c15-local-harness.svg and c15-local-harness-dark.svg (data: c15-opencode-coding-agent.md).
# Left: share of the 14 Agentic AI Part 8 tasks resolved per arm, with 95% Wilson intervals.
# Right: mean wall time per run in seconds (log scale), with 95% bootstrap intervals over runs.
# Data: the lab's c15/summary.json (analyze.py). Usage:
#   python3 diagrams/c15-local-harness.py public/diagrams/c15-local-harness [summary.json]
import json
import math
import os
import sys

S = json.load(open(sys.argv[2] if len(sys.argv) > 2 else
                   os.path.expanduser("~/.cache/vidyalai-scratch/c15/summary.json")))
ARMS = [("cc-haiku", "Claude Code + Haiku 5.5", 0), ("cc-local", "Claude Code + ornith:9b", 1),
        ("oc-local", "OpenCode + ornith:9b", 2)]
W, H = 820, 300
L, MID, R, T, B = 210, 520, 30, 34, 58
PW1 = MID - 40 - L            # left panel width
PL2, PW2 = MID + 20, W - R - (MID + 20)
WX0, WX1 = 10, 1500


def wx(x):
    return PL2 + (math.log10(x) - math.log10(WX0)) / (math.log10(WX1) - math.log10(WX0)) * PW2


def svg(th, cols):
    ink, mut, grid, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="{L + PW1 / 2}" y="{T - 14}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Runs resolved (95% CI)</text>')
    o.append(f'<text x="{PL2 + PW2 / 2}" y="{T - 14}" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">Mean wall time per run (s, log scale)</text>')
    for p in (0, 25, 50, 75, 100):
        x = L + p / 100 * PW1
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T}" y2="{H - B}" stroke="{grid}"/>')
        o.append(f'<text x="{x:.1f}" y="{H - B + 18}" fill="{mut}" font-size="12" text-anchor="middle">{p}%</text>')
    for v in (10, 30, 100, 300, 1000):
        x = wx(v)
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T}" y2="{H - B}" stroke="{grid}"/>')
        o.append(f'<text x="{x:.1f}" y="{H - B + 18}" fill="{mut}" font-size="12" text-anchor="middle">{v}</text>')
    rh = (H - T - B) / len(ARMS)
    for k, (key, lab, c) in enumerate(ARMS):
        s = S.get(key)
        if not s:
            continue
        yc = T + rh * (k + 0.5)
        o.append(f'<text x="{L - 10}" y="{yc + 5:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        x1 = L + s["rate"] * PW1
        o.append(f'<rect x="{L}" y="{yc - rh * 0.28:.1f}" width="{max(x1 - L, 1.5):.1f}" height="{rh * 0.56:.1f}" fill="{cols[c]}"/>')
        lo, hi = s["wilson"]
        xa, xb = L + lo * PW1, L + hi * PW1
        o.append(f'<line x1="{xa:.1f}" x2="{xb:.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="2"/>')
        for xx in (xa, xb):
            o.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{yc - 6:.1f}" y2="{yc + 6:.1f}" stroke="{ink}" stroke-width="2"/>')
        lx = xb + 6 if xb + 70 < L + PW1 + 34 else xa - 6
        anc = "start" if lx > xb else "end"
        o.append(f'<text x="{lx:.1f}" y="{yc - 9:.1f}" fill="{ink}" font-size="12" font-weight="bold" text-anchor="{anc}">{s["resolved"]}/{s["n"]}</text>')
        m = s["wall_mean"]
        wlo, whi = s["wall_ci"]
        o.append(f'<rect x="{PL2}" y="{yc - rh * 0.28:.1f}" width="{wx(m) - PL2:.1f}" height="{rh * 0.56:.1f}" fill="{cols[c]}"/>')
        o.append(f'<line x1="{wx(wlo):.1f}" x2="{wx(whi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="2"/>')
        for xx in (wx(wlo), wx(whi)):
            o.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{yc - 6:.1f}" y2="{yc + 6:.1f}" stroke="{ink}" stroke-width="2"/>')
        tx = wx(whi) + 6
        anc = "start"
        if tx + 50 > W - R:
            tx, anc = wx(wlo) - 6, "end"
        o.append(f'<text x="{tx:.1f}" y="{yc - 9:.1f}" fill="{ink}" font-size="12" font-weight="bold" text-anchor="{anc}">{m:.0f} s</text>')
    for x in (L, PL2):
        o.append(f'<line x1="{x}" x2="{x}" y1="{T}" y2="{H - B}" stroke="{mut}"/>')
    o.append(f'<text x="{W / 2}" y="{H - 12}" fill="{mut}" font-size="12" text-anchor="middle">'
             f'14 bugs from 9 Python libraries; Haiku {S["cc-haiku"]["n"] // 14} runs per bug, local model {S["oc-local"]["n"] // 14} '
             f'run{"s" if S["oc-local"]["n"] > 14 else ""} per bug; 1,200 s limit per run</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light, ('#2a78d6', '#eb6834', '#1f9e74')))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark, ('#3987e5', '#d95926', '#2bb388')))
