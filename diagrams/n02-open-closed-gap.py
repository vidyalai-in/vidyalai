# Generates public/diagrams/n02-open-closed-gap.svg and n02-open-closed-gap-dark.svg
# (data: n02-open-weight-frontier-2026.md, "Try it small"; Epoch AI ECI scores from
# https://epoch.ai/data/eci_scores.csv retrieved 2026-11-29, models released up to 2026-11-04;
# Error bars: the ECI CI low/high columns (Epoch calls them credible intervals; level not stated).
# frontier = each model that set a new best ECI in its group, from the n02 results gap_eci.json).
# Usage: python3 diagrams/n02-open-closed-gap.py public/diagrams/n02-open-closed-gap, then render the PNG with sharp at density 144.
import sys
from datetime import date

W, H = 780, 500
L, R, T, B = 64, 24, 28, 66
D0, D1 = date(2025, 1, 1), date(2027, 1, 31)
Y0, Y1 = 136, 172

CLOSED = [("2024-12-17", "o1", 141.18), ("2025-03-31", "Gemini 2.5 Pro", 143.97), ("2025-04-16", "o3", 147.06),
          ("2025-06-10", "o3-pro", 147.46), ("2025-08-07", "GPT-5", 150.0), ("2025-10-07", "GPT-5 Pro", 151.29),
          ("2025-11-18", "Gemini 3 Pro", 153.03), ("2025-12-11", "GPT-5.2 Pro", 157.36),
          ("2026-03-05", "GPT-5.4 Pro", 160.3), ("2026-04-23", "GPT-5.5 Pro", 162.78),
          ("2026-06-09", "Claude Fable 5", 164.12), ("2026-07-24", "Claude Opus 5", 164.63),
          ("2026-09-01", "Claude Fable 5.1", 166.94), ("2026-09-03", "GPT-6 Astra", 169.09)]
OPEN = [("2025-01-20", "DeepSeek-R1", 138.56),
        ("2025-05-28", "DeepSeek-R1 (May)", 140.7), ("2025-07-12", "Kimi K2", 141.23),
        ("2025-07-25", "Qwen3-235B-A22B-Thinking", 143.27), ("2025-09-29", "DeepSeek-V3.2-Exp", 144.42),
        ("2025-11-06", "Kimi K2 Thinking", 145.47), ("2025-12-01", "DeepSeek-V3.2", 146.24),
        ("2026-01-27", "Kimi K2.5", 148.79), ("2026-04-07", "GLM-5.1", 150.71), ("2026-04-20", "Kimi K2.6", 151.74),
        ("2026-06-16", "GLM-5.2", 153.05), ("2026-07-16", "Kimi K3", 158.55),
        ("2026-10-17", "DeepSeek V4.1 Flash 1017", 159.39), ("2026-10-23", "Kimi K3.1 Pro", 161.11)]
# Autumn 2026 open-weight releases covered in the article: (date, label, ECI, CI low, CI high, label dx, dy, anchor)
PICKS = [("2026-09-09", "DeepSeek V4.1 Flash", 156.98, 155.05, 159.13, -8, -27, "end"),
         ("2026-10-05", "Beam 1.0", 150.85, 148.67, 153.06, -10, 4, "end"),
         ("2026-10-15", "Muse Spark Open", 155.47, 153.42, 157.63, 5, "lead", "start"),
         ("2026-10-29", "Mistral Large 4", 154.6, 151.88, 157.42, 10, 4, "start"),
         ("2026-10-23", "Kimi K3.1 Pro", 161.11, 158.88, 163.52, 0, -34, "middle")]


def d(s):
    return date.fromisoformat(s)


def sx(t):
    return L + (t - D0).days / (D1 - D0).days * (W - L - R)


def sy(v):
    return H - B - (v - Y0) / (Y1 - Y0) * (H - T - B)


def steps(pts, end):
    pts = [(max(d(a), D0), v) for a, _, v in pts]
    out = []
    for i, (t, v) in enumerate(pts):
        nxt = pts[i + 1][0] if i + 1 < len(pts) else end
        if nxt < D0:
            continue
        out += [f"{sx(t):.1f},{sy(v):.1f}", f"{sx(nxt):.1f},{sy(v):.1f}"]
    return " ".join(out)


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for v in range(140, 172, 5):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(v)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{v}</text>')
    for y, m in [(2025, 1), (2025, 4), (2025, 7), (2025, 10), (2026, 1), (2026, 4), (2026, 7), (2026, 10), (2027, 1)]:
        t = date(y, m, 1)
        o.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="{T}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        lab = ["Jan", "Apr", "Jul", "Oct"][(m - 1) // 3] + (f" {y}" if m == 1 else "")
        o.append(f'<text x="{sx(t):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{lab}</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-16}" fill="{ink}" font-size="14" text-anchor="middle">'
             f'Release date (models released up to Nov 4, 2026)</text>')
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" '
             f'text-anchor="middle">Epoch Capabilities Index (ECI)</text>')
    end = date(2026, 11, 4)
    o.append(f'<polyline fill="none" stroke="{acc2}" stroke-width="2.5" points="{steps(CLOSED, end)}"/>')
    o.append(f'<polyline fill="none" stroke="{acc}" stroke-width="2.5" points="{steps(OPEN, end)}"/>')
    for a, _, v in CLOSED:
        if d(a) >= D0:
            o.append(f'<circle cx="{sx(d(a)):.1f}" cy="{sy(v):.1f}" r="3.5" fill="{acc2}"/>')
    for a, _, v in OPEN:
        if d(a) >= D0:
            o.append(f'<circle cx="{sx(d(a)):.1f}" cy="{sy(v):.1f}" r="3.5" fill="{acc}"/>')
    # lag arrow at Kimi K3.1 Pro's score: closed frontier first passed it with GPT-5.5 Pro (Apr 23)
    ya = sy(161.11)
    x0, x1 = sx(d("2026-04-23")), sx(d("2026-10-23"))
    o.append(f'<line x1="{x0:.1f}" y1="{ya:.1f}" x2="{x1-12:.1f}" y2="{ya:.1f}" stroke="{mut}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    o.append(f'<text x="{(x0+x1)/2:.1f}" y="{ya-8:.1f}" fill="{mut}" font-size="13" text-anchor="middle">6 months</text>')
    for a, lab, v, lo, hi, dx, dy, anc in PICKS:
        x = sx(d(a))
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(lo):.1f}" y2="{sy(hi):.1f}" stroke="{acc}" stroke-width="1.5"/>')
        o.append(f'<circle cx="{x:.1f}" cy="{sy(v):.1f}" r="5.5" fill="{surf}" stroke="{acc}" stroke-width="2.5"/>')
        if dy == "lead":  # label on a row below, joined by a thin leader line
            ly = sy(145.3)
            o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(lo)+3:.1f}" y2="{ly-2:.1f}" stroke="{mut}" stroke-width="1" stroke-dasharray="2 3"/>')
            o.append(f'<text x="{x+dx:.1f}" y="{ly:.1f}" fill="{ink}" font-size="13" text-anchor="{anc}">{lab}</text>')
            continue
        o.append(f'<text x="{x+dx:.1f}" y="{sy(v)+dy:.1f}" fill="{ink}" font-size="13" text-anchor="{anc}">{lab}</text>')
    o.append(f'<text x="{sx(d("2026-09-03"))-8:.1f}" y="{sy(169.09)-10:.1f}" fill="{ink}" font-size="13" text-anchor="end">GPT-6 Astra 169.1</text>')
    # legend
    lx, ly = L + 14, T + 14
    o.append(f'<rect x="{lx-8}" y="{ly-12}" width="300" height="70" fill="{surf}" stroke="{grid}"/>')
    o.append(f'<line x1="{lx}" x2="{lx+26}" y1="{ly}" y2="{ly}" stroke="{acc2}" stroke-width="2.5"/>')
    o.append(f'<text x="{lx+34}" y="{ly+4}" fill="{ink}" font-size="13">Best closed-weight model so far</text>')
    o.append(f'<line x1="{lx}" x2="{lx+26}" y1="{ly+22}" y2="{ly+22}" stroke="{acc}" stroke-width="2.5"/>')
    o.append(f'<text x="{lx+34}" y="{ly+26}" fill="{ink}" font-size="13">Best open-weight model so far</text>')
    o.append(f'<circle cx="{lx+13}" cy="{ly+44}" r="5.5" fill="{surf}" stroke="{acc}" stroke-width="2.5"/>')
    o.append(f'<text x="{lx+34}" y="{ly+48}" fill="{ink}" font-size="13">Autumn 2026 release, with interval</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
