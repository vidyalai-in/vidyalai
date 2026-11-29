import re, sys
s = open(sys.argv[1]).read()
s = s.split("---", 2)[2]
s = re.sub(r"```.*?```", "", s, flags=re.S)
lines = [l for l in s.splitlines() if not l.strip().startswith("|") and not l.startswith("![")]
body = "\n".join(lines)
body = body.split("## Further reading")[0]
print(len(re.findall(r"\b[\w'.%$-]+\b", body)))
