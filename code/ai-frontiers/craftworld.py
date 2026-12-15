"""CraftWorld: a small text crafting game for AI Frontiers Part 1 (n01).

A dependency tree of 25 items (gather -> craft -> tools -> goal), hidden site layout per seed,
hazards that cost lives, and a step budget. One agent or a team of agents plays it through a
single `act` tool. A team shares a message board, a chest at camp and the world.

Every Claude call goes through ledger.create (part "n01").
"""

import os
import json
import random
import re
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
import ledger  # noqa: E402

PART = "n01"

# ---------------------------------------------------------------- the world

RECIPES = {  # item: (inputs, output count, station needed in your inventory)
    "planks": ({"wood": 1}, 4, None),
    "stick": ({"planks": 2}, 4, None),
    "crafting_table": ({"planks": 4}, 1, None),
    "torch": ({"stick": 1, "coal": 1}, 4, None),
    "wooden_pickaxe": ({"planks": 3, "stick": 2}, 1, "crafting_table"),
    "stone_pickaxe": ({"stone": 3, "stick": 2}, 1, "crafting_table"),
    "furnace": ({"stone": 8}, 1, "crafting_table"),
    "iron_ingot": ({"iron_ore": 1, "coal": 1}, 1, "furnace"),
    "iron_pickaxe": ({"iron_ingot": 3, "stick": 2}, 1, "crafting_table"),
    "iron_sword": ({"iron_ingot": 2, "stick": 1}, 1, "crafting_table"),
    "bucket": ({"iron_ingot": 3}, 1, "crafting_table"),
    "diamond_pickaxe": ({"diamond": 3, "stick": 2}, 1, "crafting_table"),
    "ember_dust": ({"ember_rod": 1}, 2, None),
    "star_eye": ({"ember_dust": 1, "shadow_pearl": 1}, 1, None),
}
BUILDS = {"portal": {"obsidian": 4}, "beacon": {"star_eye": 3, "obsidian": 2}}

# site type: {resource: (tool needed, yield)}; water turns a bucket into a water_bucket
SITE_TYPES = {
    "grove": {"wood": (None, 2)},
    "quarry": {"stone": ("wooden_pickaxe", 2), "coal": ("wooden_pickaxe", 2)},
    "cave": {"iron_ore": ("stone_pickaxe", 2)},
    "pit": {"diamond": ("iron_pickaxe", 1), "obsidian": ("diamond_pickaxe", 1)},
    "lake": {"water": ("bucket", 1)},
    "dark_woods": {"shadow_pearl": ("iron_sword", 1)},
    "meadow": {},
}
RIFT = {"ember_rod": ("iron_sword", 1)}
DESCRIBE = {
    "grove": "Tall trees. Resources here: wood (no tool needed).",
    "quarry": "Grey rock and black seams. Resources here: stone, coal (each needs a wooden_pickaxe).",
    "cave": "A cave with rusty streaks in the walls. Resources here: iron_ore (needs a stone_pickaxe).",
    "pit": "A deep pit. Lava glows between the rocks. Resources here: diamond (needs an iron_pickaxe), "
           "obsidian (needs a diamond_pickaxe and a water_bucket).",
    "lake": "A still lake. Resources here: water (fills a bucket into a water_bucket).",
    "dark_woods": "Pitch-dark woods; something moves between the trees. Resources here: shadow_pearl "
                  "(hunted with an iron_sword).",
    "meadow": "An empty meadow. Nothing to gather.",
    "rift": "The ember rift beyond the portal. Fire everywhere. Resources here: ember_rod (needs an iron_sword).",
}
SITES = ["north_ridge", "east_valley", "south_marsh", "west_hills", "old_ruins", "far_shore", "high_plateau"]
TOOLS = {"crafting_table", "furnace", "wooden_pickaxe", "stone_pickaxe", "iron_pickaxe", "bucket",
         "diamond_pickaxe", "iron_sword", "water_bucket"}
# minimum raw materials for one win (see the article): used to measure excess gathering
NEED = {"wood": 4, "stone": 11, "coal": 9, "iron_ore": 8, "diamond": 3, "obsidian": 6,
        "ember_rod": 2, "shadow_pearl": 3}
MILESTONES = ["wooden_pickaxe", "stone_pickaxe", "furnace", "iron_ingot", "iron_pickaxe", "bucket",
              "water_bucket", "diamond_pickaxe", "portal", "ember_rod", "shadow_pearl", "star_eye", "beacon"]
PILE_ROUNDS = 8  # a dead player's items stay on the ground this many rounds


class World:
    def __init__(self, seed, names, lives=8, actions_each=160):
        self.rng = random.Random(seed)
        types = list(SITE_TYPES)
        self.rng.shuffle(types)
        self.layout = dict(zip(SITES, types))
        self.names = list(names)
        self.pos = {n: "camp" for n in names}
        self.inv = {n: Counter() for n in names}
        self.chest = Counter()
        self.piles = []  # dicts: site, items, expires, owner
        self.portal = False
        self.won = None
        self.round = 0
        self.lives = lives
        self.deaths = []  # (round, agent, site, cause, items lost)
        self.actions_left = {n: actions_each for n in names}
        self.log = []  # one dict per action
        self.crafted = Counter()
        self.gathered = Counter()
        self.milestones = {}  # milestone: (round, agent, actions used so far)
        self.expired_piles = 0
        self.actions_done = 0

    def mark(self, item, n):
        if item in MILESTONES and item not in self.milestones:
            self.milestones[item] = (self.round, n, self.actions_done)

    # -- helpers
    def site_type(self, site):
        return "rift" if site == "rift" else ("camp" if site == "camp" else self.layout[site])

    def inv_text(self, n):
        items = [f"{k} {v}" for k, v in sorted(self.inv[n].items()) if v > 0]
        return ", ".join(items) or "empty"

    def describe(self, n):
        site = self.pos[n]
        if site == "camp":
            chest = ", ".join(f"{k} {v}" for k, v in sorted(self.chest.items()) if v > 0) or "empty"
            txt = f"Camp. The shared chest holds: {chest}. Portal {'built' if self.portal else 'not built'}."
        else:
            txt = DESCRIBE[self.site_type(site)]
        here = [p for p in self.piles if p["site"] == site]
        for p in here:
            txt += (f" Items dropped by {p['owner']} lie here (vanish after round {p['expires']}): "
                    + ", ".join(f"{k} {v}" for k, v in p["items"].items()) + ".")
        others = [m for m in self.names if m != n and self.pos[m] == site]
        if others:
            txt += " Here with you: " + ", ".join(others) + "."
        return txt

    def die(self, n, cause, hint):
        site = self.pos[n]
        items = Counter({k: v for k, v in self.inv[n].items() if v > 0})
        if items:
            self.piles.append(dict(site=site, items=dict(items), expires=self.round + PILE_ROUNDS, owner=n))
        self.deaths.append(dict(round=self.round, agent=n, site=site, cause=cause, items=dict(items)))
        self.inv[n] = Counter()
        self.pos[n] = "camp"
        self.lives -= 1
        return (f"YOU DIED: {cause}. {hint} You respawn at camp with nothing; your items lie at {site} "
                f"until round {self.round + PILE_ROUNDS}. Team lives left: {self.lives}.")

    def hazard(self, n, site_type):
        inv = self.inv[n]
        if site_type == "pit" and inv["water_bucket"] == 0 and self.rng.random() < 0.30:
            return self.die(n, "you slipped into lava while mining",
                            "Lesson: a carried water_bucket lets you douse lava safely here.")
        if site_type == "dark_woods":
            p = 0.05 if inv["torch"] > 0 else 0.30
            if self.rng.random() < p:
                return self.die(n, "something in the dark woods killed you",
                                "Lesson: the creatures avoid light; carry a torch here.")
        if site_type == "rift" and self.rng.random() < 0.10:
            return self.die(n, "you burned in the ember rift", "The rift is always dangerous; keep trips short.")
        return None

    def expire(self):
        keep = [p for p in self.piles if p["expires"] >= self.round]
        self.expired_piles += len(self.piles) - len(keep)
        self.piles = keep

    # -- one action; returns (ok, kind, text)
    def act(self, n, command):
        cmd = (command or "").strip().lower().split()
        inv = self.inv[n]
        site = self.pos[n]
        st = self.site_type(site)
        if not cmd:
            return False, "bad_command", "Empty command."
        verb, args = cmd[0], cmd[1:]

        def count(i, default=1):
            if len(args) > i:
                try:
                    return max(1, int(args[i]))
                except ValueError:
                    return None
            return default

        if verb == "move":
            if not args:
                return False, "bad_command", "move needs a destination."
            dest = args[0]
            if dest == "rift" and not self.portal:
                return False, "locked", "The rift can only be reached once a portal is built at camp."
            if dest not in SITES + ["camp", "rift"]:
                return False, "bad_command", f"Unknown place {dest}. Places: camp, {', '.join(SITES)}, rift."
            self.pos[n] = dest
            return True, "move", f"You walk to {dest}. {self.describe(n)}"
        if verb == "look":
            return True, "look", self.describe(n)
        if verb == "inventory":
            return True, "inventory", f"Inventory: {self.inv_text(n)}."
        if verb == "wait":
            return True, "wait", "You wait."
        if verb == "gather":
            if not args:
                return False, "bad_command", "gather needs a resource."
            res = args[0]
            table = RIFT if st == "rift" else SITE_TYPES.get(st, {})
            if res not in table:
                return False, "wrong_place", f"There is no {res} to gather at {site}."
            tool, y = table[res]
            if tool and inv[tool] == 0:
                return False, "missing_tool", f"You need a {tool} in your inventory to gather {res}."
            if res == "obsidian" and inv["water_bucket"] == 0:
                return False, "missing_tool", "Obsidian forms only where you pour water: you need a water_bucket."
            dead = self.hazard(n, st)
            if dead:
                return False, "death", dead
            if res == "water":
                inv["bucket"] -= 1
                inv["water_bucket"] += 1
                self.mark("water_bucket", n)
                self.gathered["water"] += 1
                return True, "gather", "You fill your bucket: you now have a water_bucket."
            inv[res] += y
            self.mark(res, n)
            self.gathered[res] += y
            return True, "gather", f"You gather {y} {res}."
        if verb == "craft":
            if not args or args[0] not in RECIPES:
                return False, "bad_command", f"Unknown recipe. Recipes: {', '.join(RECIPES)}."
            item, times = args[0], count(1)
            if times is None or times > 8:
                return False, "bad_command", "craft <item> [times], times from 1 to 8."
            ins, out, station = RECIPES[item]
            if station and inv[station] == 0:
                return False, "missing_station", f"Crafting {item} needs a {station} in your inventory."
            short = [f"{k} (need {v * times}, have {inv[k]})" for k, v in ins.items() if inv[k] < v * times]
            if short:
                return False, "missing_items", f"Cannot craft {item} x{times}: missing " + ", ".join(short) + "."
            for k, v in ins.items():
                inv[k] -= v * times
            inv[item] += out * times
            self.crafted[item] += times
            self.mark(item, n)
            return True, "craft", f"You craft {out * times} {item}."
        if verb == "build":
            if not args or args[0] not in BUILDS:
                return False, "bad_command", "build portal | build beacon."
            what = args[0]
            if site != "camp":
                return False, "wrong_place", f"The {what} must be built at camp."
            if what == "portal" and self.portal:
                return False, "duplicate", "The portal is already built."
            short = [f"{k} (need {v}, have {inv[k]})" for k, v in BUILDS[what].items() if inv[k] < v]
            if short:
                return False, "missing_items", f"Cannot build {what}: missing " + ", ".join(short) + "."
            for k, v in BUILDS[what].items():
                inv[k] -= v
            if what == "portal":
                self.portal = True
                self.mark("portal", n)
                return True, "build", "The portal is built at camp. Anyone can now move to rift."
            self.won = dict(round=self.round, agent=n)
            self.mark("beacon", n)
            return True, "win", "The beacon blazes into the sky. GOAL COMPLETE."
        if verb in ("deposit", "withdraw"):
            if site != "camp":
                return False, "wrong_place", "The chest is at camp."
            if not args:
                return False, "bad_command", f"{verb} <item> [n]."
            item, k = args[0], count(1)
            if k is None:
                return False, "bad_command", f"{verb} <item> [n]."
            src, dst = (inv, self.chest) if verb == "deposit" else (self.chest, inv)
            if src[item] < k:
                where = "you have" if verb == "deposit" else "the chest has"
                return False, "missing_items", f"Cannot {verb} {k} {item}: {where} {src[item]}."
            src[item] -= k
            dst[item] += k
            return True, verb, f"You {verb} {k} {item}."
        if verb == "give":
            if len(args) < 2 or args[0] not in self.names or args[0] == n:
                return False, "bad_command", "give <teammate> <item> [n]."
            to, item, k = args[0], args[1], count(2)
            if k is None:
                return False, "bad_command", "give <teammate> <item> [n]."
            if self.pos[to] != site:
                return False, "wrong_place", f"{to} is not here (they are at {self.pos[to]})."
            if inv[item] < k:
                return False, "missing_items", f"Cannot give {k} {item}: you have {inv[item]}."
            inv[item] -= k
            self.inv[to][item] += k
            return True, "give", f"You give {k} {item} to {to}."
        if verb == "pickup":
            here = [p for p in self.piles if p["site"] == site]
            if not here:
                return False, "wrong_place", "There is nothing on the ground here."
            got = Counter()
            for p in here:
                got.update(p["items"])
                self.piles.remove(p)
            inv.update(got)
            return True, "pickup", "You pick up " + ", ".join(f"{k} {v}" for k, v in got.items()) + "."
        return False, "bad_command", f"Unknown command {verb}."


# ---------------------------------------------------------------- prompts

RULES = """You are playing CraftWorld, a text survival-crafting game. GOAL: build the beacon at camp.

Each turn you call the tool `act` with exactly one command. Every command, including look and
inventory, uses one of your actions. Commands:
- move <place>          places: camp, north_ridge, east_valley, south_marsh, west_hills, old_ruins,
                        far_shore, high_plateau, and rift (only after a portal is built at camp)
- look                  describe where you are
- inventory             list what you carry
- gather <resource>     gather once at your current place
- craft <item> [times]  craft a recipe 1-8 times at once
- build portal | build beacon   at camp, from items in your inventory
- deposit <item> [n] / withdraw <item> [n]   the shared chest at camp
- give <teammate> <item> [n]    a teammate at the same place
- pickup                pick up items dropped where you stand
- wait

Recipes (inputs -> output; a station must be in YOUR inventory, and is not used up):
- planks: 1 wood -> 4 planks
- stick: 2 planks -> 4 sticks
- crafting_table: 4 planks
- torch: 1 stick + 1 coal -> 4 torches
- wooden_pickaxe: 3 planks + 2 sticks [crafting_table]
- stone_pickaxe: 3 stone + 2 sticks [crafting_table]
- furnace: 8 stone [crafting_table]
- iron_ingot: 1 iron_ore + 1 coal [furnace]
- iron_pickaxe: 3 iron_ingot + 2 sticks [crafting_table]
- iron_sword: 2 iron_ingot + 1 stick [crafting_table]
- bucket: 3 iron_ingot [crafting_table]
- diamond_pickaxe: 3 diamond + 2 sticks [crafting_table]
- ember_dust: 1 ember_rod -> 2 ember_dust
- star_eye: 1 ember_dust + 1 shadow_pearl
- build portal (at camp): 4 obsidian. It opens the way to the rift for everyone.
- build beacon (at camp): 3 star_eye + 2 obsidian. This wins the game.
Tools (pickaxes, sword, bucket, water_bucket, crafting_table, furnace) are never used up.

The world: wood, stone, coal, iron_ore, diamond, obsidian, water and shadow_pearl are found at
different places, and which place has what is different every game: explore to find out.
Arriving somewhere tells you what can be gathered there and what tool it needs. ember_rod is
only in the rift. Some places are dangerous: dying costs a life, sends you back to camp with
nothing, and leaves your items on the ground for a few rounds. Death messages explain the
danger. When lives or actions run out, the game is lost.

Work carefully: keep track of what you carry, verify results, do not repeat a command that
failed without changing something, and keep your text short."""

SOLO = """You play alone. You have {actions} actions and {lives} lives."""

TEAM = """You are {name}, one of a team of {k} players: {names}. The team shares one goal, one
world, the chest at camp and {lives} lives in total. You have {actions} actions of your own;
your teammates have their own. Players act at the same time, one command each per round.
The team has a message board: put text in the `message` field of `act` to post it (free; it does
not use an action). Teammates see new posts at their next turn. No one has assigned roles: the
team decides how to share the work. Only one player needs to build the beacon."""

ACT_TOOL = {
    "name": "act",
    "description": "Perform exactly one game command.",
    "input_schema": {"type": "object", "properties": {
        "command": {"type": "string", "description": "One command, e.g. 'gather wood' or 'craft stick 2'"},
        "message": {"type": "string", "description": "Optional post to the team message board (team games only)"},
    }, "required": ["command"]},
}


def status(world, n, team):
    s = (f"[round {world.round}] {n} at {world.pos[n]}. Your actions left: {world.actions_left[n]}. "
         f"Lives left: {world.lives}.")
    return s


# ---------------------------------------------------------------- agents

class Agent:
    def __init__(self, name, system, model, max_tokens, log):
        self.name, self.system, self.model, self.max_tokens, self.log = name, system, model, max_tokens, log
        self.messages = []
        self.pending_tool_id = None
        self.usage = Counter()
        self.calls = 0
        self.cutoffs = 0
        self.no_tool = 0
        self.cost = 0.0

    def request(self, user_content):
        self.messages.append({"role": "user", "content": user_content})
        kw = dict(model=self.model, max_tokens=self.max_tokens,
                  system=[{"type": "text", "text": self.system, "cache_control": {"type": "ephemeral"}}],
                  tools=[ACT_TOOL], tool_choice={"type": "auto", "disable_parallel_tool_use": True},
                  thinking={"type": "disabled"}, output_config={"effort": "medium"},
                  cache_control={"type": "ephemeral"}, messages=self.messages)
        for attempt in range(6):
            try:
                resp = ledger.create(CLIENT, PART, note=f"craftworld {self.log['run']} {self.name}", **kw)
                break
            except ledger.BudgetExceeded:
                raise
            except Exception as e:  # rate limits, overloads, connection resets
                if attempt == 5:
                    raise
                time.sleep(5 * 2 ** attempt)
        self.calls += 1
        u = resp.usage
        c = ledger.cost_of(self.model, u)
        self.cost += c
        self.usage.update(input=u.input_tokens, cache_read=u.cache_read_input_tokens or 0,
                          cache_write=u.cache_creation_input_tokens or 0, output=u.output_tokens)
        content = [b.model_dump(exclude_none=True) for b in resp.content]
        content = [{k: v for k, v in b.items() if k in ("type", "text", "id", "name", "input")} for b in content]
        self.messages.append({"role": "assistant", "content": content})
        if resp.stop_reason == "max_tokens":
            self.cutoffs += 1
        tu = next((b for b in content if b["type"] == "tool_use"), None)
        text = " ".join(b["text"] for b in content if b["type"] == "text").strip()
        self.pending_tool_id = tu["id"] if tu else None
        if not tu:
            self.no_tool += 1
            return None, None, text, resp.stop_reason, c
        return tu["input"].get("command", ""), tu["input"].get("message"), text, resp.stop_reason, c

    def reply(self, observation):
        """Wrap the observation for the next request."""
        if self.pending_tool_id:
            return [{"type": "tool_result", "tool_use_id": self.pending_tool_id, "content": observation}]
        return observation + "\n(You did not call act; that turn counted as a wait. Call act every turn.)"


CLIENT = None


def run_game(seed, team_size, *, model="claude-haiku-5-5", total_actions=160, lives=8, max_tokens=500,
             max_cost=0.40, out_dir=None, label=None):
    """Play one game. team_size 1 = solo. Returns a summary dict; writes a JSONL transcript."""
    global CLIENT
    if CLIENT is None:
        CLIENT = ledger.client()
    names = ["solo"] if team_size == 1 else ["alder", "brook", "cobalt", "dawn"][:team_size]
    each = total_actions // team_size
    w = World(seed, names, lives=lives, actions_each=each)
    label = label or f"{'solo' if team_size == 1 else f'team{team_size}'}-{model.split('-')[1]}-s{seed}"
    logmeta = {"run": label}
    path = Path(out_dir) / f"{label}.jsonl" if out_dir else None
    fh = path.open("w") if path else None

    def write(**r):
        if fh:
            fh.write(json.dumps(r, default=str) + "\n")
            fh.flush()

    agents = {}
    for n in names:
        if team_size == 1:
            sys_p = RULES + "\n\n" + SOLO.format(actions=each, lives=lives)
        else:
            sys_p = RULES + "\n\n" + TEAM.format(name=n, k=team_size, names=", ".join(names), lives=lives,
                                                 actions=each)
        agents[n] = Agent(n, sys_p, model, max_tokens, logmeta)
    write(event="start", seed=seed, team_size=team_size, model=model, layout=w.layout, total_actions=total_actions,
          lives=lives, system={n: a.system for n, a in agents.items()})
    obs = {n: f"The game begins. {status(w, n, team_size > 1)} You are at camp. {w.describe(n)}" for n in names}
    board = []  # (round, author, text)
    seen = {n: 0 for n in names}
    outcome, t0 = None, time.time()
    lock = threading.Lock()
    while outcome is None:
        w.round += 1
        w.expire()
        live = [n for n in names if w.actions_left[n] > 0]
        if not live:
            outcome = "out_of_actions"
            break

        def think(n):
            a = agents[n]
            new = [b for b in board[seen[n]:] if b[1] != n]
            seen[n] = len(board)
            o = obs[n]
            if new:
                o += "\nBoard (new posts): " + " | ".join(f"[r{r}] {who}: {t}" for r, who, t in new)
            content = a.reply(o) if a.messages else o
            return n, a.request(content)

        with ThreadPoolExecutor(max_workers=len(live)) as ex:
            results = list(ex.map(think, live))
        order = list(results)
        w.rng.shuffle(order)
        for n, (command, message, text, stop, cost) in order:
            w.actions_left[n] -= 1
            w.actions_done += 1
            if message and team_size > 1:
                board.append((w.round, n, message.strip()[:600]))
            if command is None:
                ok, kind, res = True, "no_tool", "(no command)"
            elif w.won:
                ok, kind, res = False, "over", "The game is already won."
            else:
                ok, kind, res = w.act(n, command)
            w.log.append(dict(round=w.round, agent=n, command=command, ok=ok, kind=kind))
            obs[n] = f"{res}\n{status(w, n, team_size > 1)}"
            write(event="action", round=w.round, agent=n, text=text, command=command, message=message, ok=ok,
                  kind=kind, result=res, stop=stop, cost=round(cost, 6))
            if w.won:
                outcome = "success"
            elif w.lives <= 0:
                outcome = "out_of_lives"
        total_cost = sum(a.cost for a in agents.values())
        if outcome is None and total_cost > max_cost:
            outcome = "cost_cap"
    summ = summarize(w, agents, outcome, seed, team_size, model, total_actions, label, time.time() - t0, board)
    write(event="end", **summ)
    if fh:
        fh.close()
    return summ


# ---------------------------------------------------------------- analysis

def loops(log):
    """Count loop episodes: 3+ consecutive identical failed commands by one agent, or 3+ A-B-A-B
    move round trips with nothing else in between."""
    by = defaultdict(list)
    for e in log:
        by[e["agent"]].append(e)
    n = 0
    for seq in by.values():
        run = 1
        for i in range(1, len(seq)):
            same = (seq[i]["command"] == seq[i - 1]["command"] and not seq[i]["ok"] and not seq[i - 1]["ok"])
            run = run + 1 if same else 1
            if run == 3:
                n += 1
        moves = [e["command"] if e["kind"] == "move" else None for e in seq]
        for i in range(len(moves) - 5):
            win = moves[i:i + 6]
            if all(win) and win[0] == win[2] == win[4] and win[1] == win[3] == win[5] and win[0] != win[1]:
                n += 1
                break
    return n


def summarize(w, agents, outcome, seed, team_size, model, total_actions, label, wall, board):
    u = Counter()
    for a in agents.values():
        u.update(a.usage)
    kinds = Counter(e["kind"] for e in w.log)
    used = len(w.log)
    dup_tools = sum(max(0, w.crafted[t] - 1) for t in
                    ("crafting_table", "furnace", "wooden_pickaxe", "stone_pickaxe", "iron_pickaxe", "bucket",
                     "diamond_pickaxe"))
    excess = sum(max(0, w.gathered[k] - NEED[k]) for k in NEED)
    lost = 0
    for d in w.deaths:  # items lost for good: piles that expired unclaimed
        if d["items"]:
            lost += 1
    picked = kinds["pickup"]
    return dict(label=label, seed=seed, team_size=team_size, model=model, outcome=outcome,
                success=outcome == "success", rounds=max([e["round"] for e in w.log] or [0]), actions_used=used,
                actions_to_goal=w.milestones["beacon"][2] if w.won else None,
                rounds_to_goal=w.won["round"] if w.won else None,
                deaths=len(w.deaths), death_causes=Counter(d["cause"] for d in w.deaths),
                deaths_with_items=lost, pickups=picked, lives_left=w.lives, portal=w.portal,
                errors=dict((k, v) for k, v in kinds.items() if k in
                            ("missing_items", "missing_tool", "missing_station", "wrong_place", "bad_command",
                             "locked", "duplicate", "over")),
                inventory_errors=kinds["missing_items"] + kinds["missing_tool"] + kinds["missing_station"],
                looks=kinds["look"] + kinds["inventory"], no_tool=kinds["no_tool"], loops=loops(w.log),
                dup_tool_crafts=dup_tools, excess_gathered=excess, gathered=dict(w.gathered),
                crafted=dict(w.crafted), messages=len(board),
                calls=sum(a.calls for a in agents.values()), cutoffs=sum(a.cutoffs for a in agents.values()),
                usage=dict(u), cost=round(sum(a.cost for a in agents.values()), 6), wall_s=round(wall, 1),
                layout=w.layout, milestones=w.milestones, n_milestones=len(w.milestones),
                expired_piles=w.expired_piles, waits=kinds["wait"] + kinds["no_tool"],
                deaths_list=w.deaths)
