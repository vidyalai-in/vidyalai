# Generates public/diagrams/c10-plugin-tokens.svg and c10-plugin-tokens-dark.svg (data: c10-claude-code-plugins.md).
# Data: the lab's summary.json (Part 10 runs, Claude Code 2.1.346, claude-haiku-5-5, prompt "Reply with OK.",
# 3 sessions per configuration): tokens each configuration adds to a session's first request, measured against
# the same session with no plugin (mean and 95% t interval), next to the "Always-on" estimate that
# `claude plugin details` prints for the same plugin.
# Usage: python3 diagrams/c10-plugin-tokens.py <summary.json> public/diagrams/c10-plugin-tokens, then render PNG with sharp.
import json
import sys

S = json.load(open(sys.argv[1]))["tokens"]
LEFT = [("skill", "Skill only", "release-checklist"), ("agent", "Agent only", "reviewer"),
        ("hooks", "Hooks only", "guard + Stop check"), ("mcp", "MCP server only", "one tool, deferred"),
        ("all", "Whole plugin", "--plugin-dir"), ("installed", "Whole plugin", "installed from marketplace"),
        ("loose", "Same files, no plugin", ".claude/ and .mcp.json")]
RIGHT = [("pub-feature-dev", "feature-dev", "3 agents, 1 command"),
         ("pub-code-modernization", "code-modernization", "8 agents, 13 commands"),
         ("pub-pr-review-toolkit", "pr-review-toolkit", "6 agents, 1 command"),
         ("pub-plugin-dev", "plugin-dev", "3 agents, 7 skills, 1 command"),
         ("pub-all4+hygiene", "All four + repo-hygiene", "21 agents, 24 skills and commands")]
W, H = 980, 470
T, B = 70, 78
L1, PW1 = 200, 250
L2, PW2 = 200 + 250 + 230, 980 - 680 - 70
MAX1, MAX2 = 250, 8000


def panel(o, rows, L, PW, mx, step, title, th):
    ink, mut, grid, acc, surf, acc2 = th
    rowh = (H - T - B) / len(rows)
    o.append(f'<text x="{L}" y="26" fill="{ink}" font-size="14" font-weight="bold">{title}</text>')
    for v in range(0, mx + 1, step):
        x = L + v / mx * PW
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T-12}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{v:,}</text>')
    o.append(f'<text x="{L+PW/2:.1f}" y="{H-B+42}" fill="{ink}" font-size="13" text-anchor="middle">tokens added to the first request</text>')
    for i, (k, lab, sub) in enumerate(rows):
        d = S[k]
        yc = T + rowh * (i + 0.5)
        o.append(f'<text x="{L-10}" y="{yc-3:.1f}" fill="{ink}" font-size="14" text-anchor="end">{lab}</text>')
        o.append(f'<text x="{L-10}" y="{yc+13:.1f}" fill="{mut}" font-size="12" text-anchor="end">{sub}</text>')
        bh = rowh * 0.32
        m = max(0, d["delta"])
        w = m / mx * PW
        o.append(f'<rect x="{L}" y="{yc-bh-1:.1f}" width="{w:.1f}" height="{bh:.1f}" fill="{acc}" rx="2"/>')
        lo, hi = d["ci"]
        if hi - lo > 4:
            y = yc - bh / 2 - 1
            o.append(f'<line x1="{L+max(lo,0)/mx*PW:.1f}" x2="{L+hi/mx*PW:.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ink}" stroke-width="1.5"/>')
        o.append(f'<text x="{L+max(w, hi/mx*PW)+6:.1f}" y="{yc-bh/2+4:.1f}" fill="{ink}" font-size="13">+{m:,.0f}</text>')
        p = d.get("projected")
        if p is not None:
            pw = p / mx * PW
            o.append(f'<rect x="{L}" y="{yc+1:.1f}" width="{max(pw,1):.1f}" height="{bh:.1f}" fill="{acc2}" rx="2"/>')
            o.append(f'<text x="{L+pw+6:.1f}" y="{yc+bh/2+5:.1f}" fill="{mut}" font-size="12">~{p:,}</text>')


def svg(th):
    ink, mut, grid, acc, surf, acc2 = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
         f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    panel(o, LEFT, L1, PW1, MAX1, 50, "repo-hygiene, by component", th)
    panel(o, RIGHT, L2, PW2, MAX2, 2000, "Official plugins (Markdown parts)", th)
    y = H - 14
    o.append(f'<rect x="{L1}" y="{y-10}" width="14" height="10" fill="{acc}" rx="2"/>')
    o.append(f'<text x="{L1+20}" y="{y}" fill="{ink}" font-size="13">measured, mean of 3 sessions (line: 95% CI)</text>')
    o.append(f'<rect x="{L1+330}" y="{y-10}" width="14" height="10" fill="{acc2}" rx="2"/>')
    o.append(f'<text x="{L1+350}" y="{y}" fill="{ink}" font-size="13">"Always-on" estimate from claude plugin details</text>')
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#9aa8c0')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#5d6f93')
open(sys.argv[2] + '.svg', 'w').write(svg(light))
open(sys.argv[2] + '-dark.svg', 'w').write(svg(dark))
