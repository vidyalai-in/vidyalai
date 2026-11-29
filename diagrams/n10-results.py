# Generates public/diagrams/n10-results.svg and -dark.svg (data: n10-long-context-vs-compaction.md, "Try it small").
# Per arm (Claude Haiku 5.5, thinking off, scripted 96-turn sessions): share of late questions answered correctly
# (facts, values and identifiers; unflagged asides), share of replies ending with the current sign-off, and API cost per
# session, each with a 95% bootstrap interval over sessions.
# Usage: python diagrams/n10-results.py <results.json> public/diagrams/n10-results, then render the PNG
# with sharp at density 144.
import json, sys
D = json.load(open(sys.argv[1]))
R = D["arms"]
N = D["n_sessions"]
ARMS = [("full", "Full history, cached"), ("window", "Last 12 to 24 turns"), ("summary", "Plain summary / 20 turns"),
        ("brief", "Structured brief / 20 turns"), ("brief8k", "Same, room for 8K-token brief"),
        ("notes", "Brief + notes file")]
ARMS = [a for a in ARMS if a[0] in R]
W, H = 780, 450; L, Rr, T, B = 196, 18, 96, 50
GAP = 34
NP = 4
PW = (W - L - Rr - (NP - 1) * GAP) / NP
rowh = (H - T - B) / len(ARMS)
pct = lambda v: f"{v*100:.0f}%"
PANELS = [("core", "Facts, values, IDs", 0, 1, pct, [0, .5, 1]),
          ("incidental", "Unflagged asides", 0, 1, pct, [0, .5, 1]),
          ("sign", "Current sign-off", 0, 1, pct, [0, .5, 1]),
          ("cost", "Cost per session", 0, None, lambda v: "0" if v == 0 else f"${v:.3f}".rstrip("0") if v < 0.1 or round(v, 2) != v else f"${v:.2f}", None)]


def key(a, p):
    e = R[a]
    if p in ("core", "incidental"):
        return e[p]["rate"], e[p]["boot"]
    if p == "sign":
        return e["signoff"]["rate"], e["signoff"]["boot"]
    return e["cost"]["mean"], e["cost"]["ci"]


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    o.append(f'<text x="16" y="24" fill="{ink}" font-size="15" font-weight="bold">Full context vs compaction on a 96-turn work session</text>')
    o.append(f'<text x="16" y="44" fill="{mut}" font-size="12">Claude Haiku 5.5, thinking off. {N} scripted sessions per row, 11 late questions each. Dot: mean; line: 95% bootstrap interval over sessions.</text>')
    for i, (a, lab) in enumerate(ARMS):
        yc = T + (i + .5) * rowh
        o.append(f'<text x="{L-10}" y="{yc+4:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
    for pi, (p, title, lo, hi, fmt, ticks) in enumerate(PANELS):
        x0 = L + pi * (PW + GAP)
        vals = [key(a, p) for a, _ in ARMS]
        if hi is None:
            hi = max(c[1] for _, c in vals) * 1.15
            step = [s for s in (0.01, 0.02, 0.025, 0.05, 0.1, 0.2) if hi / s <= 3][0]
            ticks = [k * step for k in range(int(hi / step) + 1)]
        sx = lambda v: x0 + (v - lo) / (hi - lo) * PW
        o.append(f'<text x="{x0}" y="{T-16}" fill="{ink}" font-size="12.5" font-weight="bold">{title}</text>')
        for t in ticks:
            o.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="{T-6}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
            anc = "start" if t == ticks[0] else ("end" if t == ticks[-1] and p != "cost" else "middle")
            o.append(f'<text x="{sx(t):.1f}" y="{H-B+17}" fill="{mut}" font-size="11.5" text-anchor="{anc}">{fmt(t)}</text>')
        for i, ((a, _), (v, ci)) in enumerate(zip(ARMS, vals)):
            yc = T + (i + .5) * rowh
            cl, ch = ci
            col = acc if a == "full" else acc2
            o.append(f'<line x1="{sx(cl):.1f}" x2="{sx(ch):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{col}" stroke-width="2.5"/>')
            o.append(f'<circle cx="{sx(v):.1f}" cy="{yc:.1f}" r="5.5" fill="{col}" stroke="{surf}" stroke-width="1.5"/>')
            right = sx(v) < x0 + PW * 0.62
            tx = sx(v) + 8 if right else sx(v) - 8
            o.append(f'<text x="{tx:.1f}" y="{yc-9:.1f}" fill="{ink}" font-size="11.5" text-anchor="{"start" if right else "end"}">{fmt(v)}</text>')
    o.append(f'<text x="{W/2}" y="{H-12}" fill="{mut}" font-size="12" text-anchor="middle">Full history ends near 81,000 tokens; compaction every 20 turns keeps the last 6 turns verbatim. Graded by a script.</text>')
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
