# Generates public/diagrams/n07-contributions.svg and n07-contributions-dark.svg
# (data: n07-ai-erdos-problems-math.md, "What 'solved with AI' has meant"). Row counts per section of the
# community wiki "AI contributions to Erdos problems" (github.com/teorth/erdosproblems/wiki, data as of
# Jun 30, 2026), tallied by a script from the wiki's Markdown source: wiki_counts.json in the n07 scratch dir.
# Usage: python3 diagrams/n07-contributions.py public/diagrams/n07-contributions, then render the PNG with sharp at density 144.
import sys

W, H = 780, 460
L, R = 270, 90
X1 = 200

# (label, full, partial, other)  other = incorrect or unverified; secondary rows are one total
PRIMARY = [
    ("AI alone, no prior literature", 19, 23, 19),
    ("AI alone, literature found later", 15, 10, 0),
    ("AI building on known results", 19, 19, 0),
    ("AI working with humans", 37, 54, 41),
]
SECONDARY = [
    ("Literature search", 84),
    ("Formalization", 185),
    ("Rewriting a proof", 10),
    ("Computation", 3),
]


def sx(v):
    return L + v / X1 * (W - L - R)


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    step, bh = 38, 22
    top = 70
    bottom = top + step * 8 + 34
    for v in (0, 50, 100, 150, 200):
        o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{top - 10}" y2="{bottom - 20}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(v):.1f}" y="{bottom - 4}" fill="{mut}" font-size="12" text-anchor="middle">{v}</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{bottom + 16}" fill="{ink}" font-size="13" text-anchor="middle">'
             f'Entries (one problem can have several)</text>')
    # legend
    lx = 16
    for col, op, lab in ((acc, 1, "Full solution"), (acc, 0.4, "Partial result"), (mut, 1, "Incorrect or unverified")):
        o.append(f'<rect x="{lx}" y="14" width="14" height="14" fill="{col}" fill-opacity="{op}"/>')
        o.append(f'<text x="{lx + 20}" y="26" fill="{ink}" font-size="13">{lab}</text>')
        lx += 40 + 8 * len(lab)
    o.append(f'<text x="16" y="{top - 16}" fill="{ink}" font-size="14" font-weight="bold">AI produced the mathematics</text>')
    y = top
    for lab, f, p, x in PRIMARY:
        o.append(f'<text x="{L - 10}" y="{y + 16}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        x0 = 0
        for val, col, op in ((f, acc, 1), (p, acc, 0.4), (x, mut, 1)):
            if val:
                o.append(f'<rect x="{sx(x0):.1f}" y="{y}" width="{sx(x0 + val) - sx(x0):.1f}" height="{bh}" fill="{col}" fill-opacity="{op}"/>')
            x0 += val
        o.append(f'<text x="{sx(x0) + 8:.1f}" y="{y + 16}" fill="{ink}" font-size="13">{x0} ({f} full)</text>')
        y += step
    y += 30
    o.append(f'<text x="16" y="{y - 12}" fill="{ink}" font-size="14" font-weight="bold">AI helped with something else</text>')
    for lab, t in SECONDARY:
        o.append(f'<text x="{L - 10}" y="{y + 16}" fill="{ink}" font-size="13" text-anchor="end">{lab}</text>')
        o.append(f'<rect x="{sx(0):.1f}" y="{y}" width="{sx(t) - sx(0):.1f}" height="{bh}" fill="{mut}" fill-opacity="0.55"/>')
        tx, anc, colr = sx(t) + 8, "start", ink
        if t > X1 - 25:
            tx, anc = sx(t) - 8, "end"
            colr = surf
        o.append(f'<text x="{tx:.1f}" y="{y + 16}" fill="{colr}" font-size="13" text-anchor="{anc}">{t}</text>')
        y += step
    o.append(f'<text x="16" y="{H - 12}" fill="{mut}" font-size="12">Community wiki of AI contributions to Erdős problems, data to June 30, 2026. '
             f'Counted by script from the wiki source.</text>')
    o.append('</svg>')
    return "\n".join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
