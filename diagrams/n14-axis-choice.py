# Generates public/diagrams/n14-axis-choice.svg and n14-axis-choice-dark.svg
# (data: n14-frontier-models-november-2026.md, "How to read a launch chart"). Agents' Last Exam v1.1
# scores and costs per task from the chart data in OpenAI's GPT-6.2 launch post,
# https://openai.com/index/introducing-gpt-6-2-astra-sol/ (retrieved 2026-11-30), each model at its
# best-scoring effort setting in that chart. Copy kept in the n14 scratch folder, results/vendor_numbers.json.
# Usage: python3 diagrams/n14-axis-choice.py public/diagrams/n14-axis-choice, then render the PNG with sharp at density 144.
import sys

W, H = 780, 450
LAB = 190          # room for row labels
GAP = 40
P1 = (LAB, LAB + 250)          # left panel x range in px
P2 = (P1[1] + GAP, W - 30)     # right panel x range in px
ROWS = [  # model, setting, score %, cost per task in USD
    ("GPT-6.2 Astra", "xhigh", 78.3, 2.89),
    ("Gemini 4 Carbon", "high", 77.4, 4.60),
    ("GPT-6 Astra", "max", 73.1, 8.99),
    ("GPT-6.2 Sol", "max", 73.0, 1.32),
    ("Claude Fable 5.2", "max", 72.8, 60.05),
    ("Claude Opus 5.5", "max", 71.6, 17.57),
]


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    o.append(f'<text x="16" y="28" fill="{ink}" font-size="15" font-weight="bold">'
             f"Agents' Last Exam v1.1: the same six scores on two axes</text>")
    o.append(f'<text x="16" y="48" fill="{mut}" font-size="12">Each model at its best-scoring effort setting '
             f'in OpenAI\'s chart. Grey text: setting and cost per task.</text>')
    top, step, bh = 104, 44, 22
    bottom = top + step * len(ROWS)
    panels = [(P1, 60, 80, (60, 65, 70, 75, 80), "Axis from 60% (as in the launch chart)"),
              (P2, 0, 100, (0, 25, 50, 75, 100), "Axis from 0%")]
    for (a, b), lo, hi, ticks, title in panels:
        def sx(v, a=a, b=b, lo=lo, hi=hi):
            return a + (v - lo) / (hi - lo) * (b - a)
        o.append(f'<text x="{a}" y="{top - 22}" fill="{ink}" font-size="13" font-weight="bold">{title}</text>')
        for t in ticks:
            o.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="{top - 12}" y2="{bottom - 10}" stroke="{grid}" stroke-width="1"/>')
            o.append(f'<text x="{sx(t):.1f}" y="{bottom + 6}" fill="{mut}" font-size="12" text-anchor="middle">{t}%</text>')
        for i, (name, sett, sc, cost) in enumerate(ROWS):
            y = top + step * i
            col = acc if name.startswith("GPT-6.2 Astra") else mut
            o.append(f'<rect x="{a}" y="{y - bh / 2:.1f}" width="{sx(sc) - a:.1f}" height="{bh}" fill="{col}" rx="2"/>')
            o.append(f'<text x="{sx(sc) + 6:.1f}" y="{y + 4:.1f}" fill="{ink}" font-size="12">{sc:.1f}</text>')
    for i, (name, sett, sc, cost) in enumerate(ROWS):
        y = top + step * i
        o.append(f'<text x="{LAB - 14}" y="{y - 1:.1f}" fill="{ink}" font-size="13" text-anchor="end">{name}</text>')
        o.append(f'<text x="{LAB - 14}" y="{y + 14:.1f}" fill="{mut}" font-size="11" text-anchor="end">{sett}, ${cost:.2f}/task</text>')
    o.append(f'<text x="16" y="{bottom + 36}" fill="{mut}" font-size="12">Left: the 5.5-point lead over Fable 5.2 fills '
             f'28% of the axis. Right: 5.5% of it.</text>')
    o.append(f'<text x="16" y="{bottom + 56}" fill="{mut}" font-size="12">Fable 5.2\'s score excludes nine tasks that used a '
             f'fallback model. Data: OpenAI GPT-6.2 post, Nov 17, 2026. Not measured here.</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
