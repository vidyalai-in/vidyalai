import numpy as np

DARK, FLOOR, WALL, AGENT, BOX, GEM = range(6)
MOVES = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]  # stay, up, down, left, right

def step(world, pos, a):
    dr, dc = MOVES[a]
    t = (pos[0] + dr, pos[1] + dc)
    if a == 0 or world[t] == WALL:
        return world, pos
    world = world.copy()
    if world[t] == BOX:  # push the box if the cell beyond it is free floor
        b = (t[0] + dr, t[1] + dc)
        if world[b] != FLOOR:
            return world, pos
        world[b] = BOX
    world[t] = FLOOR  # a gem stepped on is collected
    return world, t

def render(world, pos, r=2):  # only the 5 x 5 cells around the agent are lit
    f = np.zeros_like(world)
    rs, cs = max(0, pos[0] - r), max(0, pos[1] - r)
    f[rs:pos[0] + r + 1, cs:pos[1] + r + 1] = world[rs:pos[0] + r + 1, cs:pos[1] + r + 1]
    f[pos] = AGENT
    return f

world = np.full((8, 8), FLOOR); world[0, :] = world[-1, :] = world[:, 0] = world[:, -1] = WALL
world[3, 4], world[5, 2] = BOX, GEM
pos = (3, 2)
for a in [4, 4, 2, 2]:  # right, right (pushing the box), down, down
    world, pos = step(world, pos, a)
for row in render(world, pos):
    print("".join(" .#@BG"[v] for v in row).rstrip())
