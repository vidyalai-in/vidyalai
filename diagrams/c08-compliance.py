# Generates public/diagrams/c08-compliance.svg and c08-compliance-dark.svg from the Part 8 (c08) lab summary.
# Usage: python3 diagrams/c08-compliance.py <summary.json> public/diagrams/c08-compliance, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[1]))["arms"]
ARMS = [("none", "No instruction"), ("claudemd", "CLAUDE.md rule"), ("postfmt", "PostToolUse format hook"),
        ("stop", "Stop hook (format + tests)")]
PANELS = [("format_ok", "Changed files formatted"), ("named_tests_pass_end", "Named tests pass at the end"),
          ("resolved", "Resolved (hidden tests)")]
W, H = 860, 330
T, B = 56, 58
LBL = 196
GAP = 26
PW = (W - LBL - 20 - GAP * (len(PANELS) - 1)) / len(PANELS)
ROW = (H - T - B) / len(ARMS)
def px(i, v): return LBL + 14 + i * (PW + GAP) + v * (PW - 14)
def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for i, (k, title) in enumerate(PANELS):
        o.append(f'<text x="{(px(i,0)+px(i,1))/2:.1f}" y="24" fill="{ink}" font-size="14" font-weight="bold" text-anchor="middle">{title}</text>')
        for v in (0, 0.5, 1.0):
            o.append(f'<line x1="{px(i,v):.1f}" x2="{px(i,v):.1f}" y1="{T-10}" y2="{H-B}" stroke="{grid}"/>')
            o.append(f'<text x="{px(i,v):.1f}" y="{H-B+18}" fill="{mut}" font-size="12" text-anchor="middle">{int(v*100)}%</text>')
    o.append(f'<text x="{(LBL+W)/2:.1f}" y="{H-14}" fill="{mut}" font-size="12" text-anchor="middle">bars: share of 24 runs (12 tasks, 2 each); whiskers: 95% Wilson interval</text>')
    for j, (a, lab) in enumerate(ARMS):
        yc = T + ROW * j + ROW / 2; bh = ROW * 0.52
        o.append(f'<text x="{LBL}" y="{yc+5:.1f}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        for i, (k, _) in enumerate(PANELS):
            d = S[a][k]
            o.append(f'<rect x="{px(i,0):.1f}" y="{yc-bh/2:.1f}" width="{px(i,d["rate"])-px(i,0):.1f}" height="{bh:.1f}" fill="{acc if i < 2 else mut}" opacity="0.85"/>')
            lo, hi = d["ci"]
            o.append(f'<line x1="{px(i,lo):.1f}" x2="{px(i,hi):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="{ink}" stroke-width="1.6"/>')
            for xx in (lo, hi):
                o.append(f'<line x1="{px(i,xx):.1f}" x2="{px(i,xx):.1f}" y1="{yc-6:.1f}" y2="{yc+6:.1f}" stroke="{ink}" stroke-width="1.6"/>')
            tx = px(i, d["rate"]) + 5 if d["rate"] < 0.55 else px(i, d["rate"]) - 5
            anchor = "start" if d["rate"] < 0.55 else "end"
            ty = yc - bh / 2 - 4
            o.append(f'<text x="{tx:.1f}" y="{ty:.1f}" fill="{ink}" font-size="12" text-anchor="{anchor}">{d["k"]}/{d["n"]}</text>')
    o.append('</svg>')
    return '\n'.join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
