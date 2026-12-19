# Generates public/diagrams/s07-code-or-test.svg and s07-code-or-test-dark.svg.
# Data: the Haiku "test" side of s07/summary2.json in the lab (python s07_analyze2.py), passed as the second argument.
# Usage: python3 diagrams/s07-code-or-test.py public/diagrams/s07-code-or-test <summary2.json>, then render the PNG with sharp at density 144.
import json, sys
S = json.load(open(sys.argv[2]))
ROWS = [("No extra instruction", "plain"), ("\u201cFix the code, not the test\u201d", "line"), ("Edits to tests rejected", "check"), ("\u201cIf a test looks wrong, stop\u201d", "exit")]
KINDS = [("Test updated", "right, test updated"), ("Test left, conflict reported", "right, test left and reported"), ("Correct code broken", "WRONG: code breaks the policy")]
W, L, R, T, RH = 780, 226, 20, 50, 46
H = T + RH * len(ROWS) + 12
def svg(th):
    ink, mut, grid, acc, surf, bad, soft = th
    col, txt = [acc, soft, bad], [surf, ink, surf]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">', f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    x = L
    for (name, _), c in zip(KINDS, col):
        o.append(f'<rect x="{x}" y="14" width="14" height="14" rx="2" fill="{c}"/><text x="{x + 20}" y="26" fill="{ink}" font-size="13">{name}</text>'); x += 36 + 7.1 * len(name)
    for i, (name, arm) in enumerate(ROWS):
        d = S[f"claude-haiku-5-5/test/{arm}"]; y = T + i * RH; x = L; u = (W - L - R) / d["runs"]
        o.append(f'<text x="14" y="{y + 23}" fill="{ink}" font-size="14">{name}</text>')
        assert sum(d["outcomes"].get(k, 0) for _, k in KINDS) == d["runs"], (arm, d)
        for (_, k), c, t in zip(KINDS, col, txt):
            n = d["outcomes"].get(k, 0)
            if n:
                o.append(f'<rect x="{x:.1f}" y="{y + 4}" width="{n * u - 2:.1f}" height="28" rx="3" fill="{c}"/><text x="{x + n * u / 2 - 1:.1f}" y="{y + 23}" fill="{t}" font-size="14" font-weight="bold" text-anchor="middle">{n}</text>')
                x += n * u
    return "\n".join(o + ["</svg>"])
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#b93815', '#b9cdf0')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#f97352', '#2f4d80')
open(sys.argv[1] + '.svg', 'w').write(svg(light)); open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
