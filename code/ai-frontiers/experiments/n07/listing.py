from lab import mathsearch as M

print(M.KNOWN)                    # largest Sidon set inside 1..n (OEIS A143824)
print(M.verify([1, 2, 5, 7], 7))  # differences 1, 4, 6, 3, 5, 2: all distinct
print(M.verify([1, 2, 4, 5], 5))  # 2 - 1 = 5 - 4: not a Sidon set

greedy = """
def construct(n):
    s, diffs = [], set()
    for x in range(1, n + 1):
        new = [x - y for y in s]
        if not diffs.intersection(new):
            diffs.update(new)
            s.append(x)
    return s
"""
for n in M.NS:
    r = M.run_program(greedy, n)  # bubblewrap sandbox, no network, 10 s of CPU
    print(n, r["valid"], r["size"], "known optimum:", M.KNOWN[n])
