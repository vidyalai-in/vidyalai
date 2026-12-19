# Generates public/diagrams/s01-requester-rules.svg and -dark.svg (data: s01/summary.json and labels.json from the series lab).
# Usage: python3 diagrams/s01-requester-rules.py public/diagrams/s01-requester-rules, then render the PNG with sharp at density 144.
import sys
W,H=780,330; L,R,T,B=110,24,92,56
ROWS=[('Haiku 5.5',(47,42,31,75)),('Sonnet 5.5',(19,17,11,18))]
KEY=('Built as wanted','Missed, flagged as a choice or gap','Missed, described but not flagged','Missed, never mentioned')
def svg(th):
    ink,mut,grid,cols,txt,surf=th
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
       f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for i,t in enumerate(KEY):
        x,y=L+(i%2)*290,18+(i//2)*28
        o.append(f'<rect x="{x}" y="{y}" width="14" height="14" rx="2" fill="{cols[i]}"/><text x="{x+21}" y="{y+12}" fill="{ink}" font-size="14">{t}</text>')
    w=W-L-R
    for v in (0,.25,.5,.75,1):
        x=L+v*w
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T}" y2="{H-B}" stroke="{grid}" stroke-width="1"/><text x="{x:.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{v*100:.0f}%</text>')
    for i,(lab,ks) in enumerate(ROWS):
        y=T+12+i*84; x=L; n=sum(ks)
        o.append(f'<text x="{L-12}" y="{y+36}" fill="{ink}" font-size="14" text-anchor="end">{lab}</text>')
        for k,c,t in zip(ks,cols,txt):
            d=k/n*w
            o.append(f'<rect x="{x+1:.1f}" y="{y}" width="{d-2:.1f}" height="62" fill="{c}"/>')
            o.append(f'<text x="{x+d/2:.1f}" y="{y+29}" fill="{t}" font-size="16" font-weight="bold" text-anchor="middle">{k/n*100:.0f}%</text>')
            o.append(f'<text x="{x+d/2:.1f}" y="{y+48}" fill="{t}" font-size="13" text-anchor="middle">{k} of {n}</text>')
            x+=d
    o.append(f'<text x="{L+w/2:.1f}" y="{H-12}" fill="{ink}" font-size="14" text-anchor="middle">Share of checks on rules only the requester knew</text>')
    o.append('</svg>'); return '\n'.join(o)
light=('#0b1a33','#4a5b78','#dde5f2',('#0b5fd6','#8ab8f2','#f5c99b','#b4480f'),('#ffffff','#0b1a33','#0b1a33','#ffffff'),'#ffffff')
dark=('#e8eefc','#9fb0cf','#22355a',('#38bdf8','#24508c','#7a4a22','#f08a4b'),('#0b162d','#e8eefc','#e8eefc','#0b162d'),'#0b162d')
open(sys.argv[1]+'.svg','w').write(svg(light)); open(sys.argv[1]+'-dark.svg','w').write(svg(dark))
