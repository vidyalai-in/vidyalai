# Generates public/diagrams/s12-alert-rules.svg and -dark.svg (data: sdlc/s12/bands-main.json, written by s12_bands.py).
# Usage: python3 diagrams/s12-alert-rules.py <bands-main.json> public/diagrams/s12-alert-rules
# then render the PNG with sharp at density 144.
import json
import sys

METRICS = [("error_rate", "Error rate"), ("p95_ms", "p95 latency"), ("catalogue_calls", "Catalogue calls per request"),
           ("reminders", "Reminders sent (one job a day)")]
RULES = [("sigma", "Plain 3 sigma"), ("sigma_runs", "3 sigma + run rules"), ("seasonal", "Same hour, median")]
COLS = [("alerts", "False alarms a month"), ("step", "Steps caught, %"), ("drift", "Drifts caught, %"), ("spike", "Spikes caught, %")]
data = json.load(open(sys.argv[1]))["rules"]
W, L, T, CW, GAP, ROW, HEAD = 780, 172, 62, 122, 24, 22, 30
GROUP = HEAD + ROW * len(RULES) + 10
H = T + GROUP * len(METRICS) + 34


def svg(th):
    ink, mut, grid, acc, surf, warn = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    t = lambda x, y, s, f=ink, z=13, a="start", b="": o.append(
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{f}" font-size="{z}" text-anchor="{a}"{b}>{s}</text>')
    for j, (key, name) in enumerate(COLS):
        x, top = L + j * (CW + GAP), 30 if key == "alerts" else 1
        t(x, 24, name, ink, 12.5, "start", ' font-weight="bold"')
        for v in (0, 0.5, 1):
            o.append(f'<line x1="{x+v*CW:.1f}" x2="{x+v*CW:.1f}" y1="{T+18}" y2="{H-30}" stroke="{grid}" stroke-width="1"/>')
            t(x + v * CW, H - 14, f"{v*top:.0f}" if key == "alerts" else f"{v*100:.0f}", mut, 11, "middle")
        for i, (m, _) in enumerate(METRICS):
            for k, (r, _) in enumerate(RULES):
                y = T + i * GROUP + HEAD + k * ROW
                d = data[m][r]
                p, lo, hi = d["alerts"] if key == "alerts" else d[key]["rate"]
                fill = warn if key == "alerts" else acc
                o.append(f'<rect x="{x}" y="{y-10}" width="{max(p/top*CW, 1.5):.1f}" height="13" fill="{fill}"/>')
                if p / top > 0.72:
                    t(x + p / top * CW - 5, y + 1, f"{p:.1f}" if key == "alerts" else f"{p:.0%}", surf, 11, "end", ' font-weight="bold"')
                else:
                    t(x + p / top * CW + 6, y + 1, f"{p:.1f}" if key == "alerts" else f"{p:.0%}", ink, 11)
    for i, (m, name) in enumerate(METRICS):
        y = T + i * GROUP
        o.append(f'<rect x="10" y="{y-3}" width="{W-20}" height="19" fill="{surf}"/>')
        t(14, y + 11, name, ink, 13, "start", ' font-weight="bold"')
        for k, (_, rule) in enumerate(RULES):
            t(14, y + HEAD + k * ROW + 1, rule, mut, 12.5)
    o.append("</svg>")
    return "\n".join(o)


light = ("#0b1a33", "#4a5b78", "#dde5f2", "#0b5fd6", "#ffffff", "#c2410c")
dark = ("#e8eefc", "#9fb0cf", "#22355a", "#38bdf8", "#0b162d", "#fb923c")
open(sys.argv[2] + ".svg", "w").write(svg(light))
open(sys.argv[2] + "-dark.svg", "w").write(svg(dark))
