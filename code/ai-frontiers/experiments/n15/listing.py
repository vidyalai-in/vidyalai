import numpy as np

old = np.array([1.0, 0.0])             # frozen: learned on day 1
x1, y1 = np.array([1.0, 0.0]), 1.0     # day-1 fact: this input should give 1
x2, y2 = np.array([1.0, 1.0]), 0.0     # day-2 fact: a similar input should give 0

def learn(pairs, steps=2000, lr=0.1):
    new = np.zeros(2)                  # a fresh branch, the only thing that trains
    for _ in range(steps):
        for x, y in pairs:
            new -= lr * ((old + new) @ x - y) * x
    return new

for name, pairs in [("day 2 only", [(x2, y2)]), ("with rehearsal", [(x1, y1), (x2, y2)])]:
    new = learn(pairs)
    print(name, "new branch:", new.round(2), "day-1 answer:", round((old + new) @ x1, 2))
