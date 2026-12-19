# Generates public/diagrams/s01-facts-by-kind.svg and -dark.svg (data: s01/summary.json, written by the series lab's s01_analyze.py).
# Usage: python3 diagrams/s01-facts-by-kind.py public/diagrams/s01-facts-by-kind, then render the PNG with sharp at density 144.
import sys
W,H=780,400; L,R,T,B=190,64,52,58
ROWS=[('In the ticket',(60,63,.883,1.0),(21,21,1.0,1.0)),
      ('In the repo\'s policies',(90,93,.919,1.0),(30,31,.897,1.0)),
      ('Only the requester knew',(47,195,.131,.370),(19,65,.162,.419))]
def sx(v): return L+v*(W-L-R)
def svg(th):
    ink,mut,grid,acc,acc2,surf=th
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,Helvetica,sans-serif" role="img">',
       f'<rect width="{W}" height="{H}" fill="{surf}"/>']
    for i,(c,t) in enumerate(((acc,'Haiku 5.5 (36 runs)'),(acc2,'Sonnet 5.5 (12 runs)'))):
        x=L+i*200
        o.append(f'<rect x="{x}" y="18" width="14" height="14" rx="2" fill="{c}"/><text x="{x+21}" y="30" fill="{ink}" font-size="14">{t}</text>')
    for v in (0,.25,.5,.75,1):
        o.append(f'<line x1="{sx(v):.1f}" x2="{sx(v):.1f}" y1="{T}" y2="{H-B}" stroke="{grid}" stroke-width="1"/>')
        o.append(f'<text x="{sx(v):.1f}" y="{H-B+20}" fill="{mut}" font-size="13" text-anchor="middle">{v*100:.0f}%</text>')
    o.append(f'<text x="{(L+W-R)/2:.1f}" y="{H-14}" fill="{ink}" font-size="14" text-anchor="middle">Facts whose hidden test passed (95% interval)</text>')
    step=(H-T-B)/3
    for i,(lab,*ms) in enumerate(ROWS):
        y0=T+i*step+12
        o.append(f'<text x="{L-12}" y="{y0+41}" fill="{ink}" font-size="14" text-anchor="end">{lab}</text>')
        for j,(k,n,lo,hi) in enumerate(ms):
            y=y0+j*37; c=(acc,acc2)[j]; v=k/n
            o.append(f'<rect x="{L}" y="{y}" width="{sx(v)-L:.1f}" height="30" rx="2" fill="{c}"/>')
            if hi>lo:
                o.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{y+15}" y2="{y+15}" stroke="{ink}" stroke-width="2"/>')
                for e in (lo,hi): o.append(f'<line x1="{sx(e):.1f}" x2="{sx(e):.1f}" y1="{y+9}" y2="{y+21}" stroke="{ink}" stroke-width="2"/>')
            o.append(f'<text x="{sx(max(hi,v))+8:.1f}" y="{y+20}" fill="{ink}" font-size="14" font-weight="bold">{v*100:.0f}%</text>')
    o.append('</svg>'); return '\n'.join(o)
light=('#0b1a33','#4a5b78','#dde5f2','#7fb0f0','#f0a35e','#ffffff')
dark=('#e8eefc','#9fb0cf','#22355a','#1f6fb5','#b3621f','#0b162d')
open(sys.argv[1]+'.svg','w').write(svg(light)); open(sys.argv[1]+'-dark.svg','w').write(svg(dark))
