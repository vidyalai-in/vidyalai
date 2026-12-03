tree = [[1, 2, 2, 2], [3, 3, 4, 9], [2, 1, 1, 3]]   # 3 branches, 4 recorded attempts each
total = sum(len(branch) for branch in tree)
top = max(max(branch) for branch in tree)

def replay(patience):
    """Walk the recorded branches, leaving each after `patience` attempts without a gain."""
    calls, best = 0, 0
    for branch in tree:
        high, flat = 0, 0
        for score in branch:                         # a lookup: nothing is re-run
            calls += 1
            flat = 0 if score > high else flat + 1
            high = max(high, score)
            if flat == patience:
                break
        best = max(best, high)
    return calls, best

points = []
for patience in (1, 2, 4):
    calls, best = replay(patience)
    points.append((calls, best / top))
    print(f"patience {patience}: {calls} calls, best {best}, area {best / top * (1 - calls / total):.3f}")

area, previous = 0, 0
for calls, quality in sorted(points):                # the sweep counts each gain once
    if quality > previous:
        area += (quality - previous) * (1 - calls / total)
        previous = quality
print(f"all three together: {area:.3f}")
