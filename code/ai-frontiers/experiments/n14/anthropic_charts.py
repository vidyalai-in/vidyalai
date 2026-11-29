"""Extract chart CSV blobs (with nearby axis/title fields) from the downloaded Anthropic launch page."""
import sys, re, json
s = open(sys.argv[1], encoding="utf-8").read().replace('\\\\n', '\n').replace('\\"', '"')
out, seen = [], set()
for m in re.finditer(r'"_type":"chart"', s):
    seg = s[m.start():m.start() + 6000]
    d = re.search(r'"data":"(series,x,y[^"]*)"', seg)
    if not d or d.group(1) in seen: continue
    seen.add(d.group(1))
    rows = [r.split(",") for r in d.group(1).strip().split("\n")[1:]]
    meta = {k: v for k, v in re.findall(r'"(title|xAxisLabel|yAxisLabel|yMin|yMax|xMin|xMax|xScale|yScale|xAxisTitle|yAxisTitle|unit|name|label)":("?[^",}]*"?)', seg)}
    series = re.findall(r'"_type":"series"[^}]*', seg)
    pre = s[max(0, m.start() - 3000):m.start()]
    t = re.findall(r'"title":"([^"]{3,100})"', pre)
    out.append(dict(title_before=t[-1:] , meta=meta, series=series[:8], rows=rows))
json.dump(out, open(sys.argv[2], "w"), indent=1)
for c in out: print(c["title_before"], c["meta"], len(c["rows"]), c["rows"][0])
