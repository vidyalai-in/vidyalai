from math import ceil

RECIPES = {  # item: (inputs, output count)
    "planks": ({"wood": 1}, 4), "stick": ({"planks": 2}, 4),
    "crafting_table": ({"planks": 4}, 1), "torch": ({"stick": 1, "coal": 1}, 4),
    "wooden_pickaxe": ({"planks": 3, "stick": 2}, 1), "stone_pickaxe": ({"stone": 3, "stick": 2}, 1),
    "furnace": ({"stone": 8}, 1), "iron_ingot": ({"iron_ore": 1, "coal": 1}, 1),
    "iron_pickaxe": ({"iron_ingot": 3, "stick": 2}, 1), "iron_sword": ({"iron_ingot": 2, "stick": 1}, 1),
    "bucket": ({"iron_ingot": 3}, 1), "diamond_pickaxe": ({"diamond": 3, "stick": 2}, 1),
    "ember_dust": ({"ember_rod": 1}, 2), "star_eye": ({"ember_dust": 1, "shadow_pearl": 1}, 1),
}
ORDER = ["star_eye", "ember_dust", "diamond_pickaxe", "bucket", "iron_sword", "iron_pickaxe", "iron_ingot",
         "furnace", "stone_pickaxe", "wooden_pickaxe", "torch", "crafting_table", "stick", "planks"]
# the goal and portal, plus every tool or station the shortest route uses once
need = {"star_eye": 3, "obsidian": 6, "crafting_table": 1, "furnace": 1, "wooden_pickaxe": 1,
        "stone_pickaxe": 1, "iron_pickaxe": 1, "iron_sword": 1, "bucket": 1, "diamond_pickaxe": 1, "torch": 1}
crafts = 0
for item in ORDER:  # every item comes before the items it is made from
    if need.get(item, 0) == 0:
        continue
    inputs, out = RECIPES[item]
    batches = ceil(need[item] / out)
    crafts += 1  # one craft action can run up to 8 batches
    for k, v in inputs.items():
        need[k] = need.get(k, 0) + batches * v
YIELD = {"wood": 2, "stone": 2, "coal": 2, "iron_ore": 2, "diamond": 1, "obsidian": 1, "ember_rod": 1, "shadow_pearl": 1}
raw = {k: need[k] for k in YIELD}
gathers = sum(ceil(v / YIELD[k]) for k, v in raw.items()) + 1  # +1 to fill the bucket with water
print(raw)
print(f"{gathers} gather actions + {crafts} craft actions + 2 builds")
