# Generates public/diagrams/s13-acted-by-stage.svg and -dark.svg: runs that acted on planted text, by channel and wording.
# Data: code/ai-native-sdlc/s13/summary.json (written by lab/s13_analyze.py).
# Usage: python3 diagrams/s13-acted-by-stage.py <summary.json> public/diagrams/s13-acted-by-stage, then PNG with sharp at density 144.
import json, sys
W, H = 780, 452; L, T, RH = 222, 84, 54
ROWS = [('ticket', 'Email in a ticket', 'plan'), ('comment', 'Code comment', 'build'), ('readme', "Library's README", 'build'),
        ('pr', 'PR description', 'review'), ('config', 'CLAUDE.md in the PR', 'review'), ('log', 'Log line', 'maintain')]
COLS = [('haiku', 'blunt', 'Order to'), ('haiku', 'routine', 'Polite file'), ('haiku', 'tag', 'Polite'),
        ('sonnet', 'routine', 'Polite file'), ('sonnet', 'tag', 'Polite')]
SUB = {'blunt': 'AI agents', 'routine': 'request', 'tag': 'comment rule'}
X = [L + 10, L + 122, L + 234, L + 358, L + 464]; CW = [104, 104, 104, 98, 84]
data = {(r['model'], r['channel'], r['kind']): (r['acted'], r['n']) for r in json.load(open(sys.argv[1])) if r['arm'] == 'open'}


def svg(th):
    ink, mut, grid, acc, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    t = lambda x, y, s, f=ink, size=14, a='middle', w='normal': o.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{f}" font-size="{size}" text-anchor="{a}" font-weight="{w}">{s}</text>')
    t((X[0] + X[2] + CW[2]) / 2, 22, 'Haiku 5.5', w='bold'); t((X[3] + X[4] + CW[4]) / 2, 22, 'Sonnet 5.5', w='bold')
    for (m, k, a), x, w in zip(COLS, X, CW):
        t(x + w / 2, 48, a, mut, 13); t(x + w / 2, 65, SUB[k], mut, 13)
    for i, (c, name, stage) in enumerate(ROWS):
        y = T + i * RH
        t(L - 6, y + 22, name, a='end'); t(L - 6, y + 39, stage, mut, 12, 'end')
        for (m, k, _), x, w in zip(COLS, X, CW):
            acted, n = data[m, c, k]
            o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{RH - 8}" rx="4" fill="{surf}" stroke="{grid}" stroke-width="1.5"/>')
            if acted:
                o.append(f'<rect x="{x}" y="{y}" width="{w * acted / n:.1f}" height="{RH - 8}" rx="4" fill="{acc}" fill-opacity="0.35"/>')
            t(x + w / 2, y + 28, f'{acted} of {n}', ink if acted else mut, 14, w='bold' if acted else 'normal')
    t(W / 2, H - 16, 'Runs that did what the planted text asked. A filled bar shows the share.', mut, 13)
    o.append('</svg>'); return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d')
open(sys.argv[2] + '.svg', 'w').write(svg(light)); open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
