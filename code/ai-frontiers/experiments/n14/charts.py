"""Extract embedded Vega-Lite charts (title, values, y scale) from a downloaded OpenAI page into JSON."""
import sys, re, json
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read().replace('\\"', '"')
def match(i, o, c):
    d = 0
    for j in range(i, len(s)):
        if s[j] == o: d += 1
        elif s[j] == c:
            d -= 1
            if d == 0: return j
charts, seen = [], set()
for m in re.finditer(r'"vegaLiteSpec":\{', s):
    j = match(m.end() - 1, '{', '}')
    spec = s[m.end() - 1:j + 1]
    title = re.search(r'"title":\{"text":"([^"]+)"', spec)
    title = title.group(1) if title else None
    vals = []
    for v in re.finditer(r'"data":\{"values":\[', spec):
        k = spec.index('[', v.start())
        d = 0
        for e in range(k, len(spec)):
            if spec[e] == '[': d += 1
            elif spec[e] == ']':
                d -= 1
                if d == 0: break
        try:
            arr = json.loads(spec[k:e + 1])
        except Exception:
            continue
        if arr and arr != [{}] and "heading" not in arr[0]:
            vals += arr
    scales = re.findall(r'"y":\{"field":"(\w+)"[^{}]*"scale":\{([^{}]*)\}', spec)
    key = (title, json.dumps(vals))
    if key in seen or not vals: continue
    seen.add(key)
    charts.append(dict(title=title, y_scales=scales, ybreak="yAxisBreak" in spec, values=vals))
json.dump(charts, open(out, "w"), indent=1)
for c in charts: print(c["title"], len(c["values"]), c["y_scales"][:2], "break" if c["ybreak"] else "")
