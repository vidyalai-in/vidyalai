---
title: "Four AI Agents Beat Minecraft: What the Gemini Run Shows"
description: "Four Gemini 4 Argon agents beat Minecraft in 27 hours, dying 605 times. What they were given, what it cost, and a 1-vs-4 agent test in a toy game."
slug: "ai-agents-beat-minecraft"
category: "ai-frontiers"
tags: ["agents", "tool-use", "memory", "evals", "cost"]
series: "ai-frontiers"
seriesOrder: 1
pubDate: 2026-11-02
updatedDate: 2026-11-29
---

## TL;DR

Google DeepMind put four copies of its Gemini 4 Argon model in a fresh Minecraft world with one instruction, defeat the Ender Dragon, and they did it in 27 hours and 14 minutes. They played by writing 2,783 short JavaScript programs against Mineflayer, an open-source bot library that reports the world as text, and coordinated through the game's chat and shared notes. This article covers what the agents were given, what the run cost, how it differs from earlier agents and how much the interface did, then runs a test the paper didn't: one Claude Haiku 5.5 agent against teams of two and four in a small text crafting game.

This is Part 1 of AI Frontiers. Each part takes one recent development (a paper, a model release or a small cluster of papers), explains it from the primary sources, runs a small demo of its own, and ends with what isn't shown yet. Numbers come from the papers and vendor pages themselves, and vendor claims are labeled as such.

## Why it matters

It took four AI agents 27 hours, 605 deaths and 2,783 programs to finish Minecraft from a random world with no human help. Along the way they drowned, fell into lava, and nearly lost all twelve Eyes of Ender in a lake, recovering them with two and a half minutes to spare.

Finishing Minecraft is a long chain of dependent steps: wood, stone, iron, diamonds, a portal to another dimension, items from monsters there, a hidden stronghold, and a dragon that heals itself. MineDojo, a 2022 benchmark framework, included the whole game as a task and wrote: "We consider this one of the moonshot goals in MineDojo" ([MineDojo](https://arxiv.org/abs/2206.08853), Fan et al., 2022, Appendix C.4).

The paper's larger claim is about work: "complex real-world software engineering and enterprise tasks demand the same long-horizon coding and multi-agent coordination." If general coding agents can hold a plan together for a day through hundreds of failures, that matters for every agent you might deploy. This part builds on the site's Agentic AI series on [agents](/blog/what-is-an-ai-agent/), [multi-agent systems](/blog/multi-agent-systems/) and [long-horizon reliability](/blog/agent-reliability/).

## The intuition

Picture four contractors renovating a house they have never seen, from one sentence of instructions: "make it livable." They split the jobs over a group chat, keep a shared notebook of where the pipes are, and pick up each other's tools when someone gets hurt.

Now add a building inspector who walks beside each contractor and reads out exact measurements: "copper pipe, 43 cm behind this wall, 1.2 m up." The contractors still decide what to build and in what order, but they never have to look. That inspector is Mineflayer.

The analogy breaks in two places. These contractors arrived knowing a great deal about Minecraft from their training data. And they could read the exact spot where a teammate's dropped items lay and the minute they would vanish.

## How the agents played

Each player was an instance of DeepMind's general-purpose coding agent running Gemini 4 Argon, the frontier model Google announced on September 30, 2026 ([Google](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-argon/)). A coding agent is a language model in a loop that writes code, runs it, reads the result and decides what to do next; [Agentic AI Part 1](/blog/what-is-an-ai-agent/) builds one.

The agents did not see pixels or press keys. In the paper's words (§2), an agent "acts by writing and running a short JavaScript program, such as walk to these coordinates and mine every iron ore within 16 blocks, and by reading the text that comes back: its position, health and inventory, what it found, or the error it hit." Each program ran in a Mineflayer bot, an MIT-licensed JavaScript library that controls one Minecraft player, with its pathfinding plugin loaded. The plugin plans a walkable route around obstacles, so a program only names the destination.

![A flowchart. Four Gemini 4 Argon coding agents read and write a memory with private and shared parts, and talk through the in-game chat, 229 messages before the win. Each agent writes a JavaScript program, median run 33.5 seconds, which a Mineflayer bot with pathfinding runs on a Minecraft server on Easy from a random seed. Text comes back to the agent: position, inventory and errors. A fifth agent, the Observer, reads the server log and never plays.](/diagrams/n01-argon-setup.svg "How each player acted in the Gemini 4 Argon run, as described in §2 of the paper.")

Only the library in that loop is specific to Minecraft; everything else is the agent DeepMind uses for software work. What the players were given, from §2 and §2.1:

| Given | Not given |
|---|---|
| Mineflayer and its pathfinding plugin, "with no helpers added" | Any game-specific tool, skill library or route written by humans |
| A one-paragraph objective; "the players decide how to share the work" | Assigned roles or a plan |
| General instructions used for every environment: verify each action, build reusable tools, record lessons in the team's memory, report honestly | Game strategy |
| A shell, file editing, version control, web search, and memory with private and team-shared parts | Cheat commands (disabled) or human input during the run |
| The game's chat, which reached every bot | A pre-scouted world: the seed was random, on Easy |

None of the 2,839 programs run in the session made a network request, and the median program ran 33.5 seconds. When an agent's context window (the text a model can read in one call) filled up, it compacted it into a summary, saving to memory anything that had to survive. A fifth agent, the Observer, ran the same model, never played, and checked the players' claims against the game record, watching for specification gaming (exploiting a flaw in how success is checked instead of doing the task). It flagged none.

## The 27-hour run, step by step

From the first program to the dragon's death took 27 hours and 14 minutes, including six server restarts that paused the world for about 20 minutes. Figure 4 of the paper times the thirteen dependent steps:

| Step | First reached | What it unlocks |
|---|---|---|
| Stone tools | +0 h 06 min | Mining iron |
| Iron tools | +0 h 14 min | Diamonds, better weapons |
| Bucket | +0 h 14 min | Carrying water and lava |
| Flint and steel | +1 h 04 min | Lighting a portal |
| Nether portal | +1 h 42 min | The second dimension |
| Nether fortress | +2 h 57 min | Blazes, source of blaze rods |
| Ender pearls | +3 h 06 min | Half of an Eye of Ender |
| Blaze rods | +4 h 17 min | The other half |
| Eyes of Ender | +10 h 43 min | Finding the stronghold |
| Stronghold | +13 h 17 min | The portal to the End |
| The End | +13 h 33 min | The dragon's island |
| Ten crystals destroyed | +26 h 34 min | The dragon stops healing |
| Ender Dragon | +27 h 14 min | The win |

The first half went fast. Ten minutes in, one agent proposed a division of labor, another answered with a different plan, and a third replied "Copy that!" To find the stronghold, one agent threw two Eyes of Ender from different spots, sampled each flight every 50 milliseconds and intersected the two lines; the estimate was 43 m from the portal room, 1.3 km away (§3.3). When another agent drowned carrying all twelve eyes, two teammates sent a third the exact spot and the minute the items would vanish.

The second half went slowly: the End took nearly 14 hours, and the dragon killed the team 69 times. The turn came when one agent worked out that ten crystals on pillars kept healing it, and that stacked dirt could reach them.

| Totals before the win (§1, Fig. 13) | Value |
|---|---|
| Programs written and run | 2,783 (646, 727, 735 and 675 per player) |
| Distinct lines of JavaScript | 63,313 |
| Chat messages | 229, of which 173 gave exact coordinates |
| Programs that ended in an error | 22% (§8) |
| Deaths | 605: monsters 351, the dragon 69, drowning 67, falls and the void 57, lava and fire 47, other 14 |

### What it cost

Section 6 gives the bill to the win: about 1.35 billion input tokens, 91% of them read from the context cache, and about 16 million output tokens (4 million of them thinking), over roughly 24,000 model calls. The paper prices that at about $520 at Gemini 4 Argon's introductory list price ($1,040 standard), and the whole session, Observer and post-win day included, at about $810 ($1,620). Press reports mix the two pairs; $520 is to the win, $810 is everything.

The arithmetic checks out against Google's launch post: $2 per million input tokens, $10 per million output, and cached input "priced at 95% off," so $0.10 per million.

```text
uncached input  1.35 B x 9%  =   121.5 M tokens x  $2.00/M = $243
cached input    1.35 B x 91% = 1,228.5 M tokens x  $0.10/M = $123
output                            16 M tokens x $10.00/M = $160
                                                   total  ~ $526
```

That is "about $520" from rounded inputs: about 56,000 input tokens per model call and 19 cents per program. The paper calls these list-price estimates, "not the cost of serving the model."

## What was new, and what the interface did

Earlier Minecraft agents come in two families. The first learns a policy, a mapping from what the agent sees to what it does, from gameplay. Video PreTraining (VPT) learned from online videos with the native keyboard and mouse and, its authors report, was the first to craft diamond tools ([Video PreTraining (VPT)](https://arxiv.org/abs/2206.11795), Baker et al., 2022); SIMA 2 acts from pixels across many 3D games ([SIMA 2](https://arxiv.org/abs/2512.04797), SIMA Team, 2025).

The second family puts a language model in charge of code. Voyager (2023) also drove Mineflayer, with GPT-4 writing programs into a skill library (a store of working code it reuses), an automatic curriculum choosing its next task, and "control primitive APIs" its authors wrote on top of Mineflayer. They report tech-tree milestones up to 15.3 times faster than earlier methods, and Voyager alone in their comparison reached diamond tools ([Voyager](https://arxiv.org/abs/2305.16291), Wang et al., 2023). None of this line reached the dragon.

Two community projects did, weeks before the paper, and the paper cites both. A single Claude Opus 5 agent with 37 high-level game tools beat the dragon on September 15, 2026; its dataset card reports about 3 hours 56 minutes, one death and $93.17 at API-equivalent rates ([AI Bengineering](https://huggingface.co/datasets/aibengineering/beat-the-game-minecraft)). Another paired a planner with an action-selection model on a fixed speedrun seed in Peaceful difficulty, where hostile monsters don't spawn ([Malde](https://github.com/rmalde/minecraft-agent)). So the abstract qualifies its "first" by how little the agents were handed: "the first end-to-end autonomous completion of Minecraft by AI agents, achieved using only the standard Mineflayer library without pre-scouted seeds or other game-specific tools written by humans."

### The critique: the interface did much of the seeing

Coverage of the run quickly pointed out how much Mineflayer hands the agents. The clearest statement of it is in the paper's own limitations (§8):

> "Mineflayer tells the agents exactly which blocks and creatures are around them, including blocks behind solid rock and the dragon's internal state, information that a human player has to see and interpret or cannot see at all, and its pathfinding plugin plans routes around obstacles, which humans do by eye. Playing from pixels with a keyboard and mouse, as SIMA 2 does, remains much harder."

Several outlets put the point in headlines, but none that the AI writing agent behind this article found quoted a named outside researcher; the primary statement is the authors'. In practice, agents read the dragon's health from the game as `metadata[9]=200`.

The interface removed perception and low-level navigation, most of what pixel-based agents like VPT and SIMA 2 work on. It did not remove planning across thousands of dependent steps, debugging 63,313 lines of code, recovering from 605 deaths, or four agents agreeing on who does what. The paper's other caveats: Easy difficulty, where "hunger cannot kill a player"; prior knowledge of Minecraft and Mineflayer from training data; and a single run, "the first launch we tried."

## Why long-horizon team work is hard

If each step succeeds with probability `p` and mistakes are never caught, `n` steps succeed with probability `p^n`: at `p = 0.99`, a 100-step chain finishes 37% of the time ([Agentic AI Part 12](/blog/agent-reliability/) measured this decay). This run had 22% of its programs end in an error and still won, because the agents caught and fixed errors as they went. Four things make that hard over a day:

- Compounding errors. A wrong belief propagates into everything built on it. The paper shows one caught in time: an agent posted "ALL 14x ENDER_EYE BANKED," then retracted it two minutes later because the message came from "an unguarded script branch."
- Memory. Twenty-seven hours of play far exceeds a context window, so anything not written down before a compaction is gone. A fix for a crafting quirk, posted 19 minutes in, appears in 655 later programs.
- Coordination. Agents can split work, duplicate it, or wait on each other; [Agentic AI Part 7](/blog/multi-agent-systems/) found handoff errors even on short tasks.
- Recovery. A dead player drops everything, and the items vanish after a few minutes (the chat in Fig. 8 gives a five-minute deadline). Twenty messages organized item rescues.

## What the evidence shows

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Time to defeat the dragon | 27 h 14 min from the first program | Abstract; §3; Fig. 1, 4 | Includes 6 restarts (~20 min); one run |
| Programs written | 2,783 before the win (2,839 in the session) | Abstract; §1; §2.1 | 22% ended in an error (§8) |
| Deaths | 605 (351 to monsters, 69 to the dragon) | Abstract; Fig. 13 | Easy difficulty: less damage, no starvation |
| Messages between agents | 229 (173 with exact coordinates) | §1; Fig. 13 | Categories by simple pattern matching; one message can match several |
| No human intervention | Researchers "had no cause to intervene" | Abstract; §9 | Checked by the authors and by an Observer running the same model |
| Nothing game-specific given | Standard Mineflayer and pathfinding, one-paragraph objective | §2, §2.2, §7 | Mineflayer exposes exact blocks, creatures and dragon state (§8) |
| "First" end-to-end completion | Qualified: no pre-scouted seed, no human-written game tools | Abstract; §7 | Two community dragon kills came earlier with more help |
| Cost to the win | ~$520 introductory list price, ~$1,040 standard | §6 | List-price estimate; whole session ~$810 or $1,620 |
| Tokens | ~1.35 B input (91% cached), ~16 M output, ~24,000 calls | §6 | The vendor's model, at its own list price |
| Reliability | One run, the first launch tried | §8 | No success rate, no baseline with fewer agents |

## Try it small

Does splitting a long task across several agents help? A small game can test that on a cheaper model in a smaller world, though it can't settle the question for Gemini 4 Argon.

### The setup

CraftWorld is a text game written for this article by the AI writing agent that produced it (`craftworld.py`, about 570 lines of Python); the same agent ran and analyzed every test below, with no human review. Its 25 items run from wood and a wooden pickaxe through iron tools, diamonds and obsidian to a portal, shadow pearls, three star eyes and a beacon that wins. Recipes are in the prompt; where resources live is not, because seven sites get a random layout per seed.

Three places kill: lava in the pit (30% per gather without a water bucket), the dark woods (30% per hunt without a torch, 5% with one) and the rift (10% per gather). A death costs one of 8 shared lives and drops the player's items for 8 rounds. Every command, including `look` and `inventory`, costs an action, and results report only what changed.

How many actions does a perfect game need? The recipe tree answers it; this listing runs as shown:

```python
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
```

```text
{'wood': 4, 'stone': 11, 'coal': 9, 'iron_ore': 8, 'diamond': 3, 'obsidian': 6, 'ember_rod': 2, 'shadow_pearl': 3}
32 gather actions + 14 craft actions + 2 builds
```

Add 9 moves between sites and a scripted player that already knows the map wins in 57 actions. The arms:

- One agent with 240 actions, about four times that minimum.
- Two agents with 120 each, and four with 60 each: the same 240 in total. Teammates act at the same time, one command per round, and share a chest at camp and a free message board. Nobody is assigned a role.
- Four agents with 120 each (480 in total), to separate "short of actions" from "spent them on coordination."

Every player is `claude-haiku-5-5` with thinking disabled, effort `medium`, at most 500 output tokens per turn, prompt caching on, and one tool, `act`, taking a command and an optional board post. Every arm plays the same world layouts: seeds 1 to 24 for one agent and for four agents at 240, seeds 1 to 20 for the other two. A reply without a tool call counted as a wait; 166 of 19,631 replies (0.8%) had none, and 6 hit the token limit.

### The results

| Design (total actions) | Games | Won (95% CI) | Actions to win, median (range) | Milestones reached, of 13 (95% CI) | Deaths per game | Tokens per game | Cost per game |
|---|---|---|---|---|---|---|---|
| One agent (240) | 24 | 23/24, 96% (80-99) | 89 (77-222) | 12.9 (12.8-13.0) | 1.46 (1.08-1.83) | 1.09 M | $0.016 |
| Two agents, 120 each (240) | 20 | 13/20, 65% (43-82) | 177 (156-217) | 11.9 (11.2-12.6) | 1.60 (1.15-2.05) | 2.15 M | $0.035 |
| Four agents, 60 each (240) | 24 | 0/24, 0% (0-14) | none won | 8.2 (7.8-8.8) | 0.96 (0.67-1.25) | 2.34 M | $0.045 |
| Four agents, 120 each (480) | 20 | 20/20, 100% (84-100) | 333 (291-476) | 13.0 (13.0-13.0) | 1.35 (0.90-1.85) | 5.07 M | $0.081 |

Win rates carry 95% Wilson intervals (a confidence interval for a proportion that behaves near 0% and 100%); the other intervals are bootstraps over games. On the 24 seeds both played, one agent won 23 games the four-agent team lost, and the team won none that it lost (exact McNemar test, p < 0.001).

![A chart of 13 milestones from wooden pickaxe to beacon, with the share of games that reached each, for one, two and four agents sharing 240 actions. One and two agents reach nearly every milestone in most games. Four agents reach the early tools every time, the diamond pickaxe in 17 of 24 games, the portal in 4 of 24, and never a star eye or the beacon.](/diagrams/n01-milestones.svg "Share of CraftWorld games reaching each milestone with 240 actions in total, Claude Haiku 5.5, with 95% Wilson intervals.")

The four-agent team stalls mid-tree: the last steps need one player holding tools built from everyone's materials, and by then most of each player's 60 actions are gone. Two agents did better than four and worse than one. On their 20 shared seeds, the single agent won 7 games the pair lost and the pair won 1 that it lost (p = 0.07): a consistent direction, not conclusive at this sample size. With 480 actions, the four-agent team won every game.

![A dot plot of actions spent before winning, one dot per won game. One agent: median 89. Two agents with 120 actions each: median 177. Four agents with 60 each: no wins. Four agents with 120 each: median 333. A dashed line marks the 57-action shortest route.](/diagrams/n01-actions-to-win.svg "Actions spent by all players before the beacon was built, one dot per won CraftWorld game, Claude Haiku 5.5.")

Each doubling of the team roughly doubled the actions a win cost, and teams barely finished sooner. In rounds, this game's wall clock, two agents won at a median of round 89 and four agents with 480 actions at round 84, against 89 alone: the chain is mostly sequential.

### Where the actions went

| Per game (mean) | One agent | Four agents, 60 each |
|---|---|---|
| `wait` actions | 1.8 | 53.7 |
| `look` and `inventory` actions | 4.8 | 22.1 |
| Handoffs: `deposit`, `withdraw`, `give` | 0.0 | 27.2 |
| Visits to a site a teammate had already seen | 0.0 | 11.6 |
| Extra copies of one-per-team tools | 2.3 | 4.8 |
| Raw materials gathered beyond the minimum | 32.5 | 52.3 |
| Failed commands for want of an item, tool or station | 2.1 | 12.0 |
| Board messages | 0 | 130 |

The failure types, counted by a script over the transcripts (excerpts chosen by the AI writing agent):

- Duplicated work. In the first round of seed 7, all four agents posted a plan at once ("Proposal: we scout different places..."), and two then walked to the same empty meadow. Teams also crafted 4.8 extra copies of one-per-team tools per game; every single-agent game with extra copies also had a death, so those look like rebuilds of a lost kit.
- Waiting. 22% of the team's actions were `wait`, mostly players with nothing to do until a teammate delivered a tool ("dawn: at camp, standing by," seed 14). In 12 of 24 games, some player waited 10 or more turns in a row.
- Losing track of shared state. Besides their own inventory slips, teams withdrew more than the chest held after a teammate emptied it (1.7 per game) and handed items to teammates who had already left (2.4 per game).
- Coordination slips. In seed 12, two players swapped jobs in the same round and both headed for the diamonds ("alder: brook takes water (old_ruins). I'll take DIAMOND"; "brook: alder has water. I'm going to high_plateau to mine diamond"). A round later: "alder: CORRECTION: I have NO water."
- Loops (the same failed command three times running, or bouncing between two sites) never occurred.

The single agent's failures were different. Of its 35 deaths, 21 were in the dark woods, where the death message is the first hint that a torch helps. Its one loss, seed 5, was a recovery decision. It died in the rift carrying every tool, 3 shadow pearls and an ember rod, a few actions from winning, and its items lay one move away for 8 rounds; in CraftWorld the rift kills only while gathering. It wrote: "Items lie at the rift; I could move there now and pick up, but the rift is deadly and I'd die again." It rebuilt from scratch and ran out of actions. The Gemini team made the opposite call with its twelve Eyes of Ender.

### What this does and doesn't say

All 88 games, 19,631 model calls, cost $4.00 on the ledger, pilots included; a median game took 2 min 14 s for one agent and 3 min 43 s for four, with 4 to 12 games sharing the API at once.

In this toy, splitting a mostly sequential task among agents cost scouting, spare tools, waiting and handoff errors, and under a fixed action budget that cost turned winnable games into lost ones. It does not show that the Gemini team would have done better alone. CraftWorld has 25 items and few jobs that need parallel hands; Minecraft has long separable ones. Haiku 5.5 with thinking off is a small, cheap model; Argon is a frontier model with thinking and a full coding toolkit. And the Gemini run was measured in wall-clock time, where parallel players help, while this toy charges every action.

## What isn't shown yet

- How often it works. One run, the first tried, gives no success rate; the paper says so.
- Whether the team mattered. There is no run with fewer agents or without the memory the team shared. In the toy above, extra agents cost more than they returned; whether that holds at Argon's scale is unknown.
- How much the interface carried. No ablation hides the blocks behind rock, removes the pathfinding plugin, or plays on Normal.
- How much came from training data. A game the model has never seen would separate knowledge from planning.
- Independent replication. As of v1 (October 15, 2026) the paper releases no code, prompts, logs or world seed, and Gemini 4 Argon is a closed model.
- Conflict of interest. Google DeepMind evaluated and priced its own model, and the Observer that vouched for the run was the same model. The authors report reviewing a sample of the logs themselves; an outside audit would carry more weight.
- Transfer to real work. The link to enterprise software is plausible but untested: no software benchmark is reported for this setup.

## In the real world

- Google pitches Gemini 4 Argon at "complex professional workflows in software engineering, enterprise knowledge work, and cybersecurity defense," and says teams of Argon agents are migrating C/C++ to Rust: vendor claims, not measured here.
- Other agents face the same choice of interface. In [Agentic AI Part 9](/blog/computer-use-agents/), page text cost 22% less than screenshots but completed 95 of 100 web tasks against 100. Mineflayer is the text side of that choice, except that it describes more than a screen shows.
- Tool design changes results too. In [Agentic AI Part 8](/blog/coding-agents/), one coding agent resolved 83 of 84 runs with string-replace edits and 66 of 84 with whole-file writes. The Minecraft agents built their own: 146 pieces of state and code kept alive between programs, including 42 helper functions, and a counter that stops leftover code, referenced in 1,519 programs.

## Common misconceptions

- **"The AI learned to play Minecraft."** No weights were trained. A coding agent turned what its model already knew into programs; the paper says the run tests that, "not whether it can play a game it has never seen."
- **"It played like a human, from the screen."** It read exact text about blocks (even behind rock), creatures and the dragon's internal state, and a plugin planned its walking routes.
- **"It cost $1,620."** That is the whole session at the standard price. To the win it was about $520 at the introductory price, a list-price estimate.
- **"Four agents must be better than one."** The paper has no single-agent baseline. In this article's toy game, four agents sharing one action budget never won, while one agent almost always did.
- **"It's the first AI to beat Minecraft."** Two community projects killed the dragon weeks earlier, with high-level game tools or on Peaceful with a fixed seed. The paper's "first" is qualified by what the agents were given.

## Key takeaways

- Four Gemini 4 Argon coding agents beat Minecraft in 27 hours 14 minutes, writing 2,783 programs, sending 229 messages and dying 605 times, in one run on Easy from a random world.
- They saw the game as text through Mineflayer, which reports exact blocks and creature state and plans walking routes. Perception and navigation were largely handled; planning, coding, recovery and coordination were not.
- The bill to the win was about 1.35 billion input tokens and $520 at introductory list price; 91% of input came from the cache ([Agentic AI Part 15](/blog/agent-cost-latency/) measures that lever on Claude).
- One run shows the setup can work, not how often, whether four agents beat one, or how much rests on the interface and prior knowledge.
- In a toy crafting game, Claude Haiku 5.5 won 23 of 24 games alone and 0 of 24 as a team of four sharing the same 240 actions. With twice the actions the team won every game, spending a median of 333 actions per win against 89 for one agent.

## What's next

Gemini 4 Argon is a closed model: you can rent it, not download it. Part 2 looks at the other side of the frontier, the open-weight models released this autumn, what their licenses actually allow, and how far behind the closed models they are.

## Further reading

- [A team of Gemini 4 Argon agents beats Minecraft (Faldor, Singh and Raileanu, Google DeepMind, arXiv 2610.22319v1, 2026)](https://arxiv.org/abs/2610.22319): the paper; setup in §2, the run in §3, cost in §6, limitations in §8.
- [Gemini 4 Argon: our next era of frontier intelligence (Google, 2026)](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-argon/): the model's launch post and the API prices used in the cost check.
- [Mineflayer (PrismarineJS)](https://github.com/PrismarineJS/mineflayer): the MIT-licensed bot library the agents programmed against.
- [Voyager: An Open-Ended Embodied Agent with Large Language Models (Wang et al., arXiv 2305.16291v2, 2023)](https://arxiv.org/abs/2305.16291): the earlier Mineflayer agent with a skill library and a curriculum.
- [Video PreTraining (VPT) (Baker et al., arXiv 2206.11795v1, 2022)](https://arxiv.org/abs/2206.11795): Minecraft from keyboard and mouse, learned from video.
- [MineDojo (Fan et al., arXiv 2206.08853v2, 2022)](https://arxiv.org/abs/2206.08853): the benchmark framework that called the dragon a moonshot goal.
- [SIMA 2: A Generalist Embodied Agent for Virtual Worlds (SIMA Team, arXiv 2512.04797v1, 2025)](https://arxiv.org/abs/2512.04797): the pixel-based agent the paper names as the harder setting.
- [Beat the game: Minecraft (AI Bengineering dataset)](https://huggingface.co/datasets/aibengineering/beat-the-game-minecraft): the single-agent community run with 37 tools, with its logs.
