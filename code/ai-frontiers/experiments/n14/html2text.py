"""Crude HTML -> text for reading downloaded vendor pages (stdlib only)."""
import sys, html.parser, re
class P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.out=[]; self.skip=0
    def handle_starttag(self, t, a):
        if t in ("script","style","noscript","svg"): self.skip+=1
        if t in ("p","div","li","tr","h1","h2","h3","h4","br","table","section","figcaption"): self.out.append("\n")
        if t in ("td","th"): self.out.append(" | ")
    def handle_endtag(self, t):
        if t in ("script","style","noscript","svg"): self.skip=max(0,self.skip-1)
    def handle_data(self, d):
        if not self.skip: self.out.append(d)
for f in sys.argv[1:]:
    p=P(); p.feed(open(f,encoding="utf-8",errors="replace").read())
    txt=re.sub(r"[ \t]+"," ","".join(p.out)); txt=re.sub(r"\n\s*\n+","\n",txt)
    open(f.rsplit(".",1)[0]+".txt","w").write(txt); print(f, len(txt))
