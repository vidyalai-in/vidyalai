# Generates public/diagrams/n14-effort-spread.svg and n14-effort-spread-dark.svg
# (data: n14-frontier-models-november-2026.md, "How to read a launch chart"). Numbers are the
# Artificial Analysis Intelligence Index v5.0.1 scores in the chart data of OpenAI's GPT-6.2 launch post,
# https://openai.com/index/introducing-gpt-6-2-astra-sol/ (retrieved 2026-11-30); copy kept in
# the n14 scratch folder as results/vendor_numbers.json.
# Usage: python3 diagrams/n14-effort-spread.py public/diagrams/n14-effort-spread, then render the PNG with sharp at density 144.
import sys

W, H = 780, 520
L, R = 168, 36
X0, X1 = 0.0, 70.0
EFF = ["Low", "Medium", "High", "Xhigh", "Max"]
SHORT = {"Low": "L", "Medium": "M", "High": "H", "Xhigh": "X", "Max": "Max"}
ROWS = [  # model, {effort: index score}
    ("Claude Fable 5.2", {"Low": 53.9, "Medium": 56.4, "High": 61.8, "Xhigh": 62.2, "Max": 64.6}),
    ("GPT-6.2 Astra", {"Low": 45.7, "Medium": 57.0, "High": 60.1, "Xhigh": 61.6, "Max": 62.1}),
    ("Gemini 4 Carbon", {"Low": 54.2, "Medium": 58.3, "High": 60.0}),
    ("Claude Opus 5.5", {"Low": 34.8, "Medium": 48.2, "High": 51.8, "Xhigh": 57.4, "Max": 59.1}),
    ("GPT-6.2 Sol", {"Low": 40.6, "Medium": 52.7, "High": 54.9, "Xhigh": 55.7, "Max": 57.3}),
    ("GPT-6 Astra", {"Low": 43.3, "Medium": 51.6, "High": 54.8, "Xhigh": 55.3, "Max": 56.9}),
]


def sx(v):
    return L + (v - X0) / (X1 - X0) * (W - L - R)


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    o.append(f'<text x="16" y="28" fill="{ink}" font-size="15" font-weight="bold">'
             f'Artificial Analysis Intelligence Index v5.0.1, each model at each effort setting</text>')
    o.append(f'<text x="16" y="48" fill="{mut}" font-size="12">Axis starts at zero. One dot per effort setting: orange = low, '
             f'filled blue = highest offered, hollow = settings in between.</text>')
    top, step = 92, 62
    bottom = top + step * len(ROWS) - 20
    for v in range(0, 71, 10):
        o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{top - 22}" y2="{bottom}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(v):.1f}" y="{bottom + 18}" fill="{mut}" font-size="12" text-anchor="middle">{v}</text>')
    o.append(f'<text x="{(L + W - R) / 2:.1f}" y="{bottom + 40}" fill="{ink}" font-size="13" text-anchor="middle">'
             f'Index score (0 to 100 scale; axis shown to 70)</text>')
    for i, (name, d) in enumerate(ROWS):
        y = top + step * i
        vals = [d[e] for e in EFF if e in d]
        o.append(f'<text x="{L - 12}" y="{y + 5}" fill="{ink}" font-size="13" text-anchor="end">{name}</text>')
        o.append(f'<line x1="{sx(min(vals)):.1f}" x2="{sx(max(vals)):.1f}" y1="{y}" y2="{y}" stroke="{mut}" stroke-width="3"/>')
        effs = [e for e in EFF if e in d]
        for e in effs:
            v = d[e]
            fill = acc2 if e == "Low" else (acc if e == effs[-1] else surf)
            o.append(f'<circle cx="{sx(v):.1f}" cy="{y}" r="6" fill="{fill}" stroke="{acc if e != "Low" else acc2}" stroke-width="2"/>')
        o.append(f'<text x="{sx(d["Low"]):.1f}" y="{y - 12}" fill="{mut}" font-size="11" text-anchor="middle">low</text>')
        o.append(f'<text x="{sx(d[effs[-1]]):.1f}" y="{y - 12}" fill="{mut}" font-size="11" text-anchor="middle">{effs[-1].lower()}</text>')
        o.append(f'<text x="{sx(max(vals)) + 12:.1f}" y="{y + 4}" fill="{ink}" font-size="12">{min(vals):.1f} to {max(vals):.1f}</text>')
    o.append(f'<text x="16" y="{H - 14}" fill="{mut}" font-size="12">Data: chart data in OpenAI\'s GPT-6.2 launch post, '
             f'Nov 17, 2026, which cites Artificial Analysis. Not measured here.</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
