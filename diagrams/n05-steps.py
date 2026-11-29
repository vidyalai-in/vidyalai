# Generates public/diagrams/n05-steps.svg and n05-steps-dark.svg (data: n05-diffusion-language-models.md).
# Data: diagrams/n05-steps.json, written by summarize.py from the demo's JSONL runs.
# Usage: python3 diagrams/n05-steps.py public/diagrams/n05-steps, then render the PNG with sharp at density 144.
import json, math, os, sys

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'n05-steps.json')))
W, H = 780, 900
L, R = 86, 30
PA = (60, 380)    # top panel y range: accuracy
PB = (500, 820)   # bottom panel y range: tokens per second
STEPS = [16, 32, 64, 128]
X0, X1 = math.log2(12), math.log2(170)


def sx(p): return L + (math.log2(p) - X0) / (X1 - X0) * (W - L - R)


def sy(v, lo, hi, rng): return rng[1] - (v - lo) / (hi - lo) * (rng[1] - rng[0])


def svg(th):
    ink, mut, grid, acc, surf, ar = th
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">']
    o.append(f'<rect width="{W}" height="{H}" fill="{surf}"/>')

    # ---------------- panel A: accuracy
    lo, hi = 0, 100
    o.append(f'<text x="{L}" y="{PA[0]-28}" fill="{ink}" font-size="16" font-weight="bold">Accuracy on 100 word problems (95% Wilson interval)</text>')
    for v in range(0, 101, 20):
        y = sy(v, lo, hi, PA)
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{grid}"/>')
        o.append(f'<text x="{L-8}" y="{y+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{v}%</text>')
    a = D['ar_acc']
    y0, y1, ym = sy(a['lo'] * 100, lo, hi, PA), sy(a['hi'] * 100, lo, hi, PA), sy(a['p'] * 100, lo, hi, PA)
    o.append(f'<rect x="{L}" y="{y1:.1f}" width="{W-R-L}" height="{y0-y1:.1f}" fill="{ar}" opacity="0.18"/>')
    o.append(f'<line x1="{L}" x2="{W-R}" y1="{ym:.1f}" y2="{ym:.1f}" stroke="{ar}" stroke-width="2.5"/>')
    o.append(f'<text x="{W-R-6}" y="{ym-8:.1f}" fill="{ar}" font-size="14" text-anchor="end" font-weight="bold">autoregressive Qwen3-0.6B: {a["p"]*100:.0f}%</text>')
    pts = D['diff_acc']
    o.append('<polyline fill="none" stroke="%s" stroke-width="2.5" points="%s"/>' % (
        acc, ' '.join(f'{sx(p["steps"]):.1f},{sy(p["p"]*100, lo, hi, PA):.1f}' for p in pts)))
    for p in pts:
        x = sx(p['steps'])
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(p["lo"]*100, lo, hi, PA):.1f}" y2="{sy(p["hi"]*100, lo, hi, PA):.1f}" stroke="{acc}" stroke-width="2"/>')
        o.append(f'<circle cx="{x:.1f}" cy="{sy(p["p"]*100, lo, hi, PA):.1f}" r="5.5" fill="{acc}" stroke="{surf}" stroke-width="2"/>')
        o.append(f'<text x="{x+9:.1f}" y="{sy(p["p"]*100, lo, hi, PA)+18:.1f}" fill="{acc}" font-size="13">{p["p"]*100:.0f}%</text>')
    t = D.get('thr_acc')
    if t:
        x, y = sx(t['passes']), sy(t['p'] * 100, lo, hi, PA)
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(t["lo"]*100, lo, hi, PA):.1f}" y2="{sy(t["hi"]*100, lo, hi, PA):.1f}" stroke="{ink}" stroke-width="2"/>')
        o.append(f'<rect x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10" fill="{ink}" stroke="{surf}" stroke-width="2" transform="rotate(45 {x:.1f} {y:.1f})"/>')
        o.append(f'<text x="{x-10:.1f}" y="{y+5:.1f}" fill="{ink}" font-size="13" text-anchor="end">confidence &gt; 0.9: {t["p"]*100:.0f}%</text>')
    o.append(f'<text x="{sx(20):.1f}" y="{sy(52, lo, hi, PA):.1f}" fill="{acc}" font-size="14" font-weight="bold">Diffusion conversion,</text>')
    o.append(f'<text x="{sx(20):.1f}" y="{sy(52, lo, hi, PA)+18:.1f}" fill="{acc}" font-size="14" font-weight="bold">fixed passes, blocks of 32</text>')
    for p in STEPS:
        o.append(f'<text x="{sx(p):.1f}" y="{PA[1]+20}" fill="{mut}" font-size="13" text-anchor="middle">{p}</text>')
    o.append(f'<text x="{(L+W-R)/2:.0f}" y="{PA[1]+42}" fill="{ink}" font-size="14" text-anchor="middle">Passes for a 128-token answer canvas (log scale; 128 = one token per pass)</text>')

    # ---------------- panel B: speed
    sp = D['speed']
    hi2 = max(max(v['mean'] + v['ci'] for v in sp['ar'].values()),
              max(v['mean'] + v['ci'] for d in sp['diff'] for v in d['by_batch'].values()))
    hi2 = math.ceil(hi2 / 100) * 100
    o.append(f'<text x="{L}" y="{PB[0]-28}" fill="{ink}" font-size="16" font-weight="bold">Answer tokens per second, RTX 4060 Laptop GPU (mean, 95% CI)</text>')
    step = 200 if hi2 > 800 else 100
    for v in range(0, hi2 + 1, step):
        y = sy(v, 0, hi2, PB)
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{grid}"/>')
        o.append(f'<text x="{L-8}" y="{y+4:.1f}" fill="{mut}" font-size="13" text-anchor="end">{v}</text>')
    for bs, dash in (("1", ""), ("16", ' stroke-dasharray="7 5"')):
        a = sp['ar'][bs]
        y = sy(a['mean'], 0, hi2, PB)
        yb0, yb1 = sy(a['mean'] - a['ci'], 0, hi2, PB), sy(a['mean'] + a['ci'], 0, hi2, PB)
        o.append(f'<rect x="{L}" y="{yb1:.1f}" width="{W-R-L}" height="{max(yb0-yb1, 1):.1f}" fill="{ar}" opacity="0.15"/>')
        o.append(f'<line x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{ar}" stroke-width="2.5"{dash}/>')
        if bs == "1":
            o.append(f'<text x="{L+6}" y="{y-8:.1f}" fill="{ar}" font-size="14" font-weight="bold">autoregressive, batch 1: {a["mean"]:.0f}</text>')
        else:
            o.append(f'<text x="{W-R-6}" y="{yb1-6:.1f}" fill="{ar}" font-size="14" text-anchor="end" font-weight="bold">autoregressive, batch 16: {a["mean"]:.0f}</text>')
        ds = [d for d in sp['diff'] if bs in d['by_batch']]
        o.append('<polyline fill="none" stroke="%s" stroke-width="2.5"%s points="%s"/>' % (
            acc, dash, ' '.join(f'{sx(d["steps"]):.1f},{sy(d["by_batch"][bs]["mean"], 0, hi2, PB):.1f}' for d in ds)))
        for d in ds:
            v = d['by_batch'][bs]
            x, yv = sx(d['steps']), sy(v['mean'], 0, hi2, PB)
            o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(v["mean"]-v["ci"], 0, hi2, PB):.1f}" y2="{sy(v["mean"]+v["ci"], 0, hi2, PB):.1f}" stroke="{acc}" stroke-width="2"/>')
            o.append(f'<circle cx="{x:.1f}" cy="{yv:.1f}" r="5.5" fill="{acc if bs == "1" else surf}" stroke="{acc}" stroke-width="2"/>')
        last = ds[0]
        o.append(f'<text x="{sx(last["steps"])+10:.1f}" y="{sy(last["by_batch"][bs]["mean"], 0, hi2, PB)+4:.1f}" fill="{acc}" font-size="14" font-weight="bold">diffusion, batch {bs}</text>')
    for bs, fillc in (("1", acc), ("16", surf)):
        t = sp.get('thr', {}).get(bs)
        if t:
            x, yv = sx(t['passes']), sy(t['mean'], 0, hi2, PB)
            o.append(f'<rect x="{x-5:.1f}" y="{yv-5:.1f}" width="10" height="10" fill="{ink if bs == "1" else surf}" stroke="{ink}" stroke-width="2" transform="rotate(45 {x:.1f} {yv:.1f})"/>')
    t1 = sp.get('thr', {}).get('1')
    if t1:
        o.append(f'<text x="{sx(t1["passes"]):.1f}" y="{sy(t1["mean"], 0, hi2, PB)-14:.1f}" fill="{ink}" font-size="13" text-anchor="middle">confidence &gt; 0.9</text>')
    for p in STEPS:
        o.append(f'<text x="{sx(p):.1f}" y="{PB[1]+20}" fill="{mut}" font-size="13" text-anchor="middle">{p}</text>')
    o.append(f'<text x="{(L+W-R)/2:.0f}" y="{PB[1]+42}" fill="{ink}" font-size="14" text-anchor="middle">Passes for a 128-token answer canvas (log scale)</text>')
    o.append('</svg>')
    return '\n'.join(o)


light = ('#0b1a33', '#4a5b78', '#dde5f2', '#0b5fd6', '#ffffff', '#eb6834')
dark = ('#e8eefc', '#9fb0cf', '#22355a', '#38bdf8', '#0b162d', '#d95926')
open(sys.argv[1] + '.svg', 'w').write(svg(light))
open(sys.argv[1] + '-dark.svg', 'w').write(svg(dark))
