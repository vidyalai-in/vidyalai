# Generates public/diagrams/c04-context-timeline.svg and -dark.svg (data: c04-claude-code-context.md).
# Tokens in each API request of the main conversation across one 5-bug sqlparse chain (repeat 0), one line per arm:
# one long resumed session, a fresh session per bug, and a long session with /compact between bugs.
# claude-haiku-5-5, Claude Code 2.1.346, from the run transcripts (input + cache read + cache write per request).
# Usage: python3 diagrams/c04-context-timeline.py public/diagrams/c04-context-timeline
import sys
# DATA START
TIMELINE = {"long": [[23.22, 23.93, 25.27, 26.14], [26.64, 27.88, 29.25], [29.83, 30.7, 30.94, 31.36, 32.9], [33.41, 34.69, 35.65, 37.14, 38.07], [38.69, 40.29, 41.49]], "fresh": [[23.23, 23.96, 25.05, 25.97], [23.08, 26.0, 27.1, 28.28], [23.18, 24.74, 26.48, 26.97], [23.1, 24.49, 25.66, 26.78, 28.63, 29.22], [23.24, 24.6, 27.06, 28.75, 29.96, 30.6, 31.23]], "compact": [[23.23, 24.57, 25.19, 26.12], [25.95, 27.41, 28.52], [26.73, 28.12, 28.75, 30.36, 30.78], [27.11, 28.89, 31.98], [27.8, 29.04, 29.96, 30.56, 31.09]]}
# DATA END
W, H = 780, 470; L, R, T, B = 78, 24, 24, 62
NAMES = {"long": "One long session (resume)", "compact": "Long session, /compact between bugs", "fresh": "Fresh session per bug"}
ORDER = ("long", "compact", "fresh")
n = max(sum(len(b) for b in TIMELINE[a]) for a in ORDER)
ymax = max(v for a in ORDER for b in TIMELINE[a] for v in b)
Y1 = (int(ymax / 10) + 1) * 10
X0, X1 = 1, n
def sx(x): return L + (x - X0) / (X1 - X0) * (W - L - R)
def sy(y): return H - B - y / Y1 * (H - T - B)
def svg(th, cols):
    ink, mut, grid, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    for y in range(0, Y1 + 1, 10):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(y):.1f}" y2="{sy(y):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(y)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{y}K</text>')
    for x in [1] + list(range(10, n + 1, 10)):
        o.append(f'<text x="{sx(x):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{x}</text>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">API request, counted across the whole five-bug chain</text>')
    o.append(f'<text transform="translate(20,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Tokens in the request (thousands)</text>')
    for a, c in zip(ORDER, cols):
        i = 0
        pts = []
        for bug in TIMELINE[a]:
            for v in bug:
                i += 1
                pts.append(f"{sx(i):.1f},{sy(v):.1f}")
        o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.4" points="{" ".join(pts)}"/>')
        # mark the first request of each bug
        i = 0
        for bug in TIMELINE[a]:
            o.append(f'<circle cx="{sx(i+1):.1f}" cy="{sy(bug[0]):.1f}" r="4" fill="{c}" stroke="{surf}" stroke-width="1.5"/>')
            i += len(bug)
    for k, (a, c) in enumerate(zip(ORDER, cols)):
        y = T + 14 + k * 21
        o.append(f'<line x1="{L+14}" x2="{L+38}" y1="{y}" y2="{y}" stroke="{c}" stroke-width="3"/>')
        o.append(f'<text x="{L+46}" y="{y+5}" fill="{ink}" font-size="13">{NAMES[a]}</text>')
    y = T + 14 + 3 * 21
    o.append(f'<circle cx="{L+26}" cy="{y}" r="4" fill="{mut}"/>')
    o.append(f'<text x="{L+46}" y="{y+5}" fill="{mut}" font-size="13">first request of each bug</text>')
    o.append('</svg>'); return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light, ('#eb6834', '#2a78d6', '#1baf7a')))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark, ('#d95926', '#3987e5', '#199e70')))
