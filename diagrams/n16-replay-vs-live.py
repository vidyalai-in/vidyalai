# Generates public/diagrams/n16-replay-vs-live.svg and -dark.svg from the logged summary (n16 demo: 300 random
# exploration policies). Left: replay score against the same score on fresh runs. Right: calls per success of the
# replay-picked policy relative to the fixed policy, for three targets and two live ρ settings.
# Usage: python diagrams/n16-replay-vs-live.py <summary.json> public/diagrams/n16-replay-vs-live, then render the PNG with sharp at density 144.
import json, sys
D = json.load(open(sys.argv[1]))
pts = D["raw"]["points"]                      # [replay score, fresh score]; index 0 is the fixed starting policy
RHO = D["raw"]["by_worlds"]["200"]["spearman_own_score"][1]
SENS = {k: v for k, v in D["sensitivity"].items() if k.startswith("raw")}
TARGETS = [("2.6100", "Easy", "2.61"), ("2.6200", "Medium", "2.62"), ("2.6284", "Hard", "2.628")]
W, H = 780, 430
T, B = 58, 70
def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    def txt(x, y, s, c=ink, size=13, anchor="start", extra=""):
        o.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{size}" text-anchor="{anchor}" {extra}>{s}</text>')
    def diamond(x, y, c):
        o.append(f'<polygon points="{x:.1f},{y-7:.1f} {x+7:.1f},{y:.1f} {x:.1f},{y+7:.1f} {x-7:.1f},{y:.1f}" fill="{c}" stroke="{surf}" stroke-width="1.5"/>')
    # left panel
    a, b = 62, 362
    sx = lambda v: a + (v + 0.05) / 1.05 * (b - a)
    sy = lambda v: H - B - (v + 0.05) / 1.05 * (H - T - B)
    txt((a + b) / 2, 26, "Does replay predict fresh runs?", size=15, anchor="middle", extra='font-weight="bold"')
    for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0):
        o.append(f'<line x1="{a}" x2="{b}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{grid}" stroke-width="1"/>')
        txt(a - 7, sy(t) + 4, f"{t:.1f}", mut, 12, "end")
        txt(sx(t), H - B + 20, f"{t:.1f}", mut, 12, "middle")
    for x, y in pts[1:]:
        o.append(f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="3.2" fill="{acc}" fill-opacity="0.55"/>')
    diamond(sx(pts[0][0]), sy(pts[0][1]), acc2)
    txt(sx(pts[0][0]) - 4, sy(pts[0][1]) - 12, "Fixed starting policy")
    txt(a + 8, sy(1.0) + 20, f"Rank correlation {RHO:.2f}")
    txt((a + b) / 2, H - 20, "Replay score (Eq. 1)", size=14, anchor="middle")
    o.append(f'<text transform="translate(18,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="13" text-anchor="middle">Same score, fresh runs</text>')
    # right panel
    a, b = 456, 768
    top = 1.8
    sy = lambda v: H - B - v / top * (H - T - B)
    txt((a + b) / 2, 26, "Calls per success vs fixed policy", size=15, anchor="middle", extra='font-weight="bold"')
    for t in (0, 0.5, 1.0, 1.5):
        o.append(f'<line x1="{a}" x2="{b}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{acc2 if t == 1 else grid}" stroke-width="{2 if t == 1 else 1}"/>')
        txt(a - 7, sy(t) + 4, f"{t:.1f}×", mut, 12, "end")
    txt(a + 6, sy(1) - 8, "Fixed policy = 1")
    for i, (key, name, lab) in enumerate(TARGETS):
        cx = a + (i + 0.5) * (b - a) / 3
        txt(cx, H - B + 20, name, ink, 13, "middle")
        txt(cx, H - B + 36, f"target {lab}", mut, 12, "middle")
        for dx, rho, filled in ((-15, "0.5", True), (15, "1.0", False)):
            s = SENS[f"raw rho={rho} target={key}"]
            base = s["baseline_calls_per_hit"]
            m, (lo, hi) = s["pick_calls_per_hit_median"] / base, [v / base for v in s["pick_calls_per_hit_iqr"]]
            o.append(f'<line x1="{cx+dx}" x2="{cx+dx}" y1="{sy(lo):.1f}" y2="{sy(min(hi, top)):.1f}" stroke="{acc}" stroke-width="2"/>')
            o.append(f'<circle cx="{cx+dx}" cy="{sy(m):.1f}" r="6" fill="{acc if filled else surf}" stroke="{acc}" stroke-width="2.5"/>')
    ly = T - 8
    o.append(f'<circle cx="{a+12}" cy="{ly-4}" r="5" fill="{acc}" stroke="{acc}" stroke-width="2"/>')
    txt(a + 23, ly, "ρ = 0.5")
    o.append(f'<circle cx="{a+112}" cy="{ly-4}" r="5" fill="{surf}" stroke="{acc}" stroke-width="2"/>')
    txt(a + 123, ly, "ρ = 1")
    txt(b, ly, "lower is better", mut, 12, "end")
    o.append(f'<text transform="translate({a-46},{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="13" text-anchor="middle">Replay-picked policy, relative calls</text>')
    txt((a + b) / 2, H - 8, "Sum of radii to reach", size=14, anchor="middle")
    o.append('</svg>')
    return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
