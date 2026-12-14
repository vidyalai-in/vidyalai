# Generates public/diagrams/c09-context-cost.svg and -dark.svg (data: c09-claude-code-mcp.md).
# Tokens in the first request of a fresh `claude -p` session (input + cache read + cache write; mean of 2 runs,
# which differed by at most 17 tokens) with 0, 1, 5 or 15 toy MCP servers (0, 10, 37, 93 tools), tool search
# on (the default) vs off (ENABLE_TOOL_SEARCH=false). claude-haiku-5-5, Claude Code 2.1.346, prompt "Reply with
# the single word OK." Source: ~/.cache/vidyalai-scratch/c09/context_results.jsonl.
# Usage: python3 diagrams/c09-context-cost.py public/diagrams/c09-context-cost
import sys
# DATA START
SERVERS = ["0 servers\n0 tools", "1 server\n10 tools", "5 servers\n37 tools", "15 servers\n93 tools"]
ON = [22716, 22951, 23454, 24446]
OFF = [39684, 42741, 47702, 56537]
# DATA END
W, H = 780, 460; L, R, T, B = 78, 24, 24, 68
Y1 = 60000
def sy(y): return H - B - y / Y1 * (H - T - B)
def svg(th, cols):
    ink, mut, grid, surf = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')
    for y in range(0, Y1 + 1, 10000):
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{sy(y):.1f}" y2="{sy(y):.1f}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{L-8}" y="{sy(y)+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{y//1000}K</text>')
    o.append(f'<text transform="translate(20,{(T+H-B)/2}) rotate(-90)" fill="{ink}" font-size="14" text-anchor="middle">Tokens in the first request</text>')
    gw = (W - L - R) / len(SERVERS); bw = 62
    for i, lab in enumerate(SERVERS):
        cx = L + gw * (i + 0.5)
        for j, (vals, c) in enumerate(((ON, cols[0]), (OFF, cols[1]))):
            v = vals[i]; x = cx + (j - 1) * (bw + 8) + 4
            o.append(f'<rect x="{x:.1f}" y="{sy(v):.1f}" width="{bw}" height="{sy(0)-sy(v):.1f}" fill="{c}"/>')
            o.append(f'<text x="{x+bw/2:.1f}" y="{sy(v)-7:.1f}" fill="{ink}" font-size="13" text-anchor="middle">{v/1000:.1f}K</text>')
        for k, line in enumerate(lab.split("\n")):
            o.append(f'<text x="{cx:.1f}" y="{H-B+20+k*17}" fill="{ink if k == 0 else mut}" font-size="13" text-anchor="middle">{line}</text>')
    labels = ("Tool search on (the default)", "Tool search off (ENABLE_TOOL_SEARCH=false)")
    for k, (c, t) in enumerate(zip(cols, labels)):
        y = T + 14 + k * 22
        o.append(f'<rect x="{L+14}" y="{y-9}" width="16" height="16" fill="{c}"/>')
        o.append(f'<text x="{L+38}" y="{y+4}" fill="{ink}" font-size="13">{t}</text>')
    o.append('</svg>'); return "\n".join(o)
light = ('#0b1a33', '#4a5b78', '#dde5f2', '#ffffff')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#0b162d')
open(sys.argv[1] + '.svg', 'w').write(svg(light, ('#2a78d6', '#eb6834')))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark, ('#3987e5', '#d95926')))
