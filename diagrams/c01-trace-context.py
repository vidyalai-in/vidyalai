# Generates public/diagrams/c01-trace-context.svg and c01-trace-context-dark.svg (data: c01-how-claude-code-works.md).
# One traced Claude Code run (2.1.346, claude-haiku-5-5, default effort medium, task tomlkit-comma-first):
# tokens each model request sent, split into the part read from the prompt cache and the part written to it,
# from the stream-json transcript (message_start/message_delta usage, --include-partial-messages).
# Usage: python3 diagrams/c01-trace-context.py public/diagrams/c01-trace-context
import sys
# (step, tool label, cache read, cache write, output)
STEPS = [(1, "Bash: grep", 14043, 9091, 190), (2, "Read file", 23134, 2124, 150), (3, "Bash: repro", 25258, 5493, 520),
         (4, "Edit", 30751, 1096, 6619), (5, "Bash: check", 31847, 6716, 358), (6, "Bash: pytest", 38563, 769, 323),
         (7, "Answer", 39332, 481, 289)]
W, H = 780, 470; L, R, T, B = 78, 24, 60, 84
Y1 = 45000
def sx(i): return L + (i - 0.5) * (W - L - R) / len(STEPS)
def sy(y): return H - B - y / Y1 * (H - T - B)
def svg(th, c_read, c_write):
    ink, mut, grid, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    for y in range(0, Y1 + 1, 10000):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(y):.1f}" y2="{sy(y):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(y)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{y//1000}k</text>')
    bw = (W - L - R) / len(STEPS) * 0.56
    for i, lab, rd, wr, out in STEPS:
        x = sx(i) - bw / 2
        o.append(f'<rect x="{x:.1f}" y="{sy(rd):.1f}" width="{bw:.1f}" height="{sy(0)-sy(rd):.1f}" fill="{c_read}"/>')
        o.append(f'<rect x="{x:.1f}" y="{sy(rd+wr):.1f}" width="{bw:.1f}" height="{sy(rd)-sy(rd+wr):.1f}" fill="{c_write}"/>')
        o.append(f'<text x="{sx(i):.1f}" y="{sy(rd+wr)-7:.1f}" fill="{ink}" font-size="12" text-anchor="middle">{(rd+wr)/1000:.1f}k</text>')
        o.append(f'<text x="{sx(i):.1f}" y="{H-B+18}" fill="{ink}" font-size="13" text-anchor="middle">{i}</text>')
        o.append(f'<text x="{sx(i):.1f}" y="{H-B+34}" fill="{mut}" font-size="12" text-anchor="middle">{lab}</text>')
    o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(0):.1f}" y2="{sy(0):.1f}" stroke="{mut}" stroke-width="1"/>')
    o.append(f'<text x="{(L+W-R)/2}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Model request (step) and the tool it called</text>')
    o.append(f'<text transform="translate(20,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Input tokens sent with the request</text>')
    for k, (name, c) in enumerate((("Read from the prompt cache", c_read), ("Written to the prompt cache (new)", c_write))):
        x = L + 10 + k * 260
        o.append(f'<rect x="{x}" y="{T-40}" width="16" height="16" fill="{c}"/>')
        o.append(f'<text x="{x+24}" y="{T-27}" fill="{ink}" font-size="13">{name}</text>')
    o.append('</svg>'); return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light, '#2a78d6', '#eb6834'))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark, '#3987e5', '#d95926'))
