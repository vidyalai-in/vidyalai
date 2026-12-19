import sys,html.parser,re
class P(html.parser.HTMLParser):
    def __init__(s): super().__init__(); s.o=[]; s.k=0
    def handle_starttag(s,t,a):
        if t in('script','style','svg','noscript'): s.k+=1
        if t in('p','li','h1','h2','h3','h4','tr','div','br','section'): s.o.append('\n'+('#'*int(t[1])+' ' if t[0]=='h' and t[1:].isdigit() else ''))
        if t in('td','th'): s.o.append(' | ')
    def handle_endtag(s,t):
        if t in('script','style','svg','noscript'): s.k=max(0,s.k-1)
    def handle_data(s,d):
        if not s.k: s.o.append(d)
for f in sys.argv[1:]:
    p=P(); p.feed(open(f,errors='replace').read())
    open(f.rsplit('.',1)[0]+'.txt','w').write(re.sub(r'\n\s*\n+','\n',''.join(p.o)))
