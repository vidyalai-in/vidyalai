import os
import sys; sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
from craftworld import World, SITES
def play(seed, verbose=False):
    w = World(seed, ["solo"], actions_each=500)
    loc = {t: s for s, t in w.layout.items()}
    plan = [f"move {loc['grove']}", "gather wood", "gather wood", "craft planks 4", "craft crafting_table",
            "craft stick 3", "craft wooden_pickaxe", f"move {loc['quarry']}"] + ["gather stone"]*6 + ["gather coal"]*5 + [
            "craft stone_pickaxe", "craft furnace", "craft torch", f"move {loc['cave']}"] + ["gather iron_ore"]*4 + [
            "craft iron_ingot 8", "craft iron_pickaxe", "craft iron_sword", "craft bucket", f"move {loc['lake']}", "gather water",
            f"move {loc['pit']}"] + ["gather diamond"]*3 + ["craft diamond_pickaxe"] + ["gather obsidian"]*6 + [
            "move camp", "build portal", "move rift", "gather ember_rod", "gather ember_rod", "craft ember_dust 2",
            f"move {loc['dark_woods']}"] + ["gather shadow_pearl"]*3 + ["craft star_eye 3", "move camp", "build beacon"]
    n = 0
    for c in plan:
        w.round += 1; n += 1
        ok, kind, res = w.act("solo", c)
        if not ok:
            if verbose: print(n, c, res)
            if kind == "death": return n, "death", w.inv_text("solo")
            return n, "fail:" + res, None
    return n, w.won, len(plan)
for s in range(5): print(s, play(s, True))
