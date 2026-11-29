---
title: "World Models: Genie 4 and Generated Worlds You Can Walk Through"
description: "How Genie 4 and other world models draw a playable world one frame at a time, why those worlds drift and forget, and a tiny world model trained on a laptop."
slug: "world-models-genie"
category: "ai-frontiers"
tags: ["multimodal", "video", "diffusion", "agents", "training"]
series: "ai-frontiers"
seriesOrder: 8
pubDate: 2026-11-18
updatedDate: 2026-11-29
---

## TL;DR

A world model predicts what you will see next from what you have seen and what you do. Google DeepMind's Genie 4, announced on October 27, 2026 as a research preview, uses one to draw a world you can walk through, frame by frame, with sound, that you can change by typing. This part traces the Genie line from about one frame per second in 2024 to 720p at up to 24 frames per second, and the two problems every such system fights: errors that pile up when the model feeds on its own frames, and forgetting what has left the screen. DeepMind gives no measurements for Genie 4 beyond resolution and frame rate, and its pages say "around a minute of continuous interaction," not the "two minutes" in press coverage.

A tiny world model trained here shows both problems: under 0.5% of cells wrong with real past frames as input, 28-34% wrong by step 64 on its own frames, and no object redrawn after more frames out of sight than its context holds. GameNGen's fix for drift, training on noisy context, made it worse.

## Why it matters

Nothing in a Genie world is a 3D model or a game engine. Every frame is drawn by a neural network from the frames before it and the key you just pressed, up to 24 times a second.

The hard part is drawing the same world a minute later, with the door you walked past still there when you turn around. The first Genie, in February 2024, had 16 frames of memory and ran at about 1 frame per second. Genie 3, eighteen months later, kept 720p worlds consistent for "a few minutes" in real time, with "visual memory extending as far back as one minute ago." A small model trained for this article got under 0.5% of cells wrong when shown the real past frames, and 28% wrong within 64 steps when drawing from its own; anything out of sight longer than its 16 frames of memory came back as empty floor.

A model that predicts what happens next can also train robots and software agents in simulation, a use DeepMind names for Genie 4. This part builds on the site's [video generation](/blog/video-generation/) article on how video models generate whole clips, and on [Part 1](/blog/ai-agents-beat-minecraft/), where agents played Minecraft through text instead of pixels.

## The intuition

Picture a storyteller running a tabletop game with no map. You say "I open the door on the left," and the storyteller describes the room behind it.

Two things go wrong over a long evening. A small slip early on ("the room had two windows") becomes a fact everything later has to agree with. And if the storyteller remembers only the last few minutes, the dragon you left in the cellar may be gone when you come back.

A world model is that storyteller, drawing pictures instead of talking. The analogy breaks in one place: a person can write things down. A model like Genie has no notebook beyond the frames it can still see, unless its designers build one in.

## What a world model predicts

A world model learns `p(next frame | past frames, action)`: a probability for every possible next frame, given what came before and what the player did, such as a key press. Run it in a loop and you get an interactive world. Each new frame joins the context, the recent frames the model looks at.

![A loop drawn top to bottom. A prompt, text or an image, gives the first frame, which starts the context of recent frames. The context and an action from a player or agent go into the world model, which draws the predicted next frame. That frame is shown on screen or to the agent, who picks the next action, and it is also appended to the context, closing the loop.](/diagrams/n08-world-model-loop.svg "The loop every interactive world model runs: predict a frame, show it, take an action, repeat.")

Each frame goes back in as input, so everything the model draws depends on what it drew before. The loop has two uses:

- Generating environments. A person or an agent plays inside the predicted frames, as in Genie and GameNGen.
- Training agents. An agent tries actions inside the model instead of the real environment and learns from the imagined results, as DreamerV3 and Dreamer 4 do.

### Where the actions come from

Recorded games come with controller inputs; most internet video doesn't. The first Genie paper (Bruce et al., arXiv 2402.15391v1) got around this with a latent action model, a network that looks at two consecutive frames and guesses which of eight unnamed actions happened between them. Trained on 30,000 hours of 2D platformer video, each of the eight kept the same meaning, such as a move to the left, across different starting frames (§2.2). A video tokenizer (a VQ-VAE) turns frames into discrete tokens, and a MaskGIT-style transformer predicts the next frame's tokens from past tokens and the action. The model had 11 billion parameters, 160 × 90 frames and, in its own words, "16 frames of memory," and it "currently operates around 1FPS."

## The Genie line, from one frame per second to Genie 4

Every number below comes from DeepMind's own paper, posts or model card.

| Model and date | What was new | Numbers DeepMind gives | Access |
|---|---|---|---|
| Genie, Feb 2024 (arXiv 2402.15391v1) | Latent actions learned from unlabeled video | 11B parameters; 160 × 90 at 10 fps; 16 frames of memory; about 1 fps when played | Paper only; no weights or code |
| Genie 2, Dec 4, 2024 | 3D worlds from a single image; keyboard and mouse actions | "Consistent worlds for up to a minute, with the majority of examples shown lasting 10-20s"; no resolution given | Blog post only |
| Genie 3, Aug 5, 2025 | Real-time play; text prompts that change the world while you are in it | 720p at 24 fps; consistent "for a few minutes"; visual memory "as far back as one minute ago" | Limited preview for "a small cohort of academics and creators" |
| Project Genie, Jan 29, 2026 | A web app built on Genie 3 | Generations limited to 60 seconds at launch; Genie 3 worlds up to 3 minutes per generation by Nov 18, 2026 | Google AI Ultra subscribers in the U.S., 18 and older; later wider |
| Genie 4, Oct 27, 2026 | Native audio; steering the scene by typing; Gemini models keep the scene coherent | 720p video at up to 24 fps (model card); "around a minute of continuous interaction" (model page) | Trusted testers first; Project Genie for eligible Ultra subscribers from Nov 18 |

Genie 2's post calls it "an autoregressive latent diffusion model": an autoencoder compresses each frame, and a large transformer with a causal mask, like a language model's, predicts the compressed frames one after another (Beyond Text covers [diffusion](/blog/diffusion-math/) and [autoregressive image generation](/blog/autoregressive-image-generation/)). A distilled version ran in real time "with a reduction in quality of the outputs." Genie 3's post says it generates frame by frame and that its consistency is "an emergent capability," with no explicit 3D representation of the scene.

### What Genie 4 adds, according to DeepMind

The announcement (Hadsell, Rivas and Qi, October 27, 2026), the model page and the model card claim, as vendor claims not measured here:

- Audio. "Genie 4 is our first real-time world model to generate audio natively": music, ambient sound and dialogue alongside the frames.
- Steering by text. With Genie 4, "you can use natural language to modify a simulation in real-time," such as changing the weather or adding a character.
- Gemini in the loop. "Gemini Omni anchors the simulations in real-world appearance and behavior," and Gemini 3.8 Flash acts as "a guiding agent in the loop" that tracks goals and checks incoming frames. The model card calls Genie 4 "a transformer-based system" that "is built on top of Gemini Omni Flash."
- Output. "Real-time 720p video at up to 24 frames per second, with synchronized audio" (model card).

None of the three pages gives a consistency length in minutes, a memory horizon, latency, a parameter count or an evaluation score. The model card says Genie 4 "improved significantly compared to Genie 3 on photorealism, fluid movement, and real-time steering," with no numbers, and there is no paper. The model page lists its limits: "Visual details and object permanence can shift or drift over time"; modeling interactions between users, several agents and a shared environment is "an ongoing research challenge"; and "the model currently supports around a minute of continuous interaction, rather than extended sessions."

News reports say Genie 4 "can maintain a consistent scene for up to two minutes, double its predecessor's limit." That figure is not in DeepMind's post, model page or model card, and it doesn't fit them: Genie 3's post claimed "a few minutes," and the Genie 4 page says about one. Treat it as widely reported, not found in a primary source.

## Why generated worlds fall apart: drift and memory

### Drift: small errors pile up

World models are trained with teacher forcing: the model sees real past frames and learns to predict the real next frame. When you play, it sees its own earlier predictions instead. If one is slightly off, the next prediction starts from a picture the model never saw in training. That mismatch is called exposure bias, and the growing error it causes is drift, or compounding error.

If each frame is right with probability 0.99 and mistakes are never repaired, 100 frames in a row are all right with probability `0.99^100`, about 37%. At 24 frames per second, that is about four seconds.

GameNGen (Valevski et al., arXiv 2408.14837v2, ICLR 2025), by researchers at Google Research, Google DeepMind and Tel Aviv University, measured this on DOOM. It is Stable Diffusion 1.4 retrained to predict the next frame from the last 64 frames and the player's actions, on 70 million examples recorded from a reinforcement learning agent's play, and it runs at 20 frames per second on one TPU (Google's machine-learning chip). Its single-frame quality is 29.4 PSNR (peak signal-to-noise ratio, a pixel similarity score where higher is better), "comparable to lossy JPEG compression." Without a fix, the paper reports quality degrading after about 10 to 20 frames of play (§5.2.2, Fig. 7).

The fix is noise augmentation. In training, GameNGen adds Gaussian noise to the past frames it conditions on, at a level drawn uniformly up to 0.7, and tells the model the level. The model learns to correct a wrong context from the rest of the context instead of copying the error forward, which keeps long sessions stable. Dreamer 4 (Hafner, Yan and Lillicrap, arXiv 2509.24527v1) does something similar, "adding corruption to past inputs" to make the model "robust to small imperfections in its generations."

### Memory: what leaves the screen

A model that sees only the last `K` frames cannot know anything visible only earlier than that, unless it kept redrawing it. GameNGen's 64 frames are "a little over 3 seconds of history," and its authors say it relies on what is on screen for anything older. In its context ablation (Table 2), on 8,912 test frames, one frame of context gives 20.94 PSNR, four give 22.26 and sixty-four give 22.36: most of the gain comes early.

The Genie line went from 16 frames of memory to "as far back as one minute," and Dreamer 4 uses 192 frames of context. None of these sources says how Genie 3 does it, beyond ruling out an explicit 3D map.

## Training agents inside a world model

The second use is older and better measured. DreamerV3 (Hafner, Pasukonis, Ba and Lillicrap, arXiv 2301.04104v2; Nature, April 2025) learns a compact world model from its own experience, then trains its policy, the network that picks actions, "purely from abstract trajectories" the world model predicts, 16 steps at a time. One unchanged configuration "outperforms specialized methods across over 150 diverse tasks," and the authors report it as the first algorithm to "collect diamonds in Minecraft from scratch without human data or curricula."

Dreamer 4 learns Minecraft only from 2,541 hours of recorded human play, without touching the game, and trains its agent inside a 2-billion-parameter world model. The authors call it "the first agent to obtain diamonds in Minecraft purely from offline data." The rate is low: diamonds in 0.7% of 1,000 hour-long episodes (Fig. 3).

DeepMind's November 2025 post on its SIMA 2 agent says that in Genie 3 worlds it had never seen, SIMA 2 could "sensibly orient itself, understand user instructions, and take meaningful actions toward goals," and improved over generations of self-directed training. It shows videos, not success rates.

NVIDIA's Cosmos (arXiv 2501.03575v3) aims world models at robots and cars: about 20 million hours of curated video, 10,000 H100 GPUs for about three months, and open-weight models of 4B to 14B parameters under the NVIDIA Open Model License. On simulated rigid-body scenes its predicted objects overlapped the true ones by a mean intersection-over-union of 0.33 to 0.60 (Table 20), and the authors write that all their models "equally struggle with physics adherence."

## What the evidence shows

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Genie 4 output | 720p video at up to 24 fps, with synchronized audio | Genie 4 model card ("Published 18 November 2026") | Vendor claim; no latency or hardware given |
| Genie 4 session length | "Around a minute of continuous interaction" | Genie 4 model page, limitations | "Two minutes, double Genie 3" in press coverage is not on DeepMind's pages |
| Genie 4 quality | "Improved significantly" over Genie 3 | Model card, evaluation | No numbers, raters, prompts or baselines published |
| Genie 4 native audio | "First real-time world model to generate audio natively" | DeepMind post, Oct 27, 2026 | "First" is DeepMind's word, about its own models |
| Genie 3 consistency and memory | 720p, 24 fps, "a few minutes"; memory up to one minute back | Genie 3 post, Aug 5, 2025 | Shown with curated videos; no measurement protocol |
| Genie 2 consistency | Up to a minute, most examples 10-20 s | Genie 2 post, Dec 4, 2024 | Undistilled model; real-time version lower quality |
| Genie (2024) | 11B parameters, 16 frames of memory, about 1 fps | arXiv 2402.15391v1, §3.1, §5 | 160 × 90 frames, 2D platformers |
| GameNGen frame quality | PSNR 29.4, "comparable to lossy JPEG" | arXiv 2408.14837v2, §5.1 | One game; trained on 70M examples of agent play |
| GameNGen fools people | Raters picked the real game 58% (1.6 s clips) and 60% (3.2 s) of the time | §5.1 | 10 raters, 130 clips; chance is 50% |
| Drift without noise augmentation | Quality degrades after about 10-20 frames | §5.2.2, Fig. 7 | Shown as curves for 200k-step models |
| Dreamer 4 offline diamonds | 0.7% of 1,000 episodes | arXiv 2509.24527v1, §4.1, Fig. 3 | 60-minute episodes; trained on 2,541 hours of human play |
| Cosmos physics | Mean IoU 0.33 to 0.60 on rigid-body scenes | arXiv 2501.03575v3, §5.3.2, Table 20 | Synthetic test scenes; 33 frames |

## Try it small

Does a world model of a few hundred thousand parameters show the same two failures, and does GameNGen's fix carry over? A gridworld that trains in about 90 seconds on a laptop GPU can test that, though not Genie 4 itself.

### The setup

LanternWorld is a 16 × 16 gridworld written for this article by the AI writing agent that produced it; the same agent ran and analyzed every test below, with no human review. A room has walls, 4 boxes, 3 gems and an agent with five actions: stay, up, down, left, right. Walking into a box pushes it if the cell beyond is floor, and walking onto a gem collects it. Frame 0 shows the whole room, as if the lights came on. After that only the 5 × 5 cells around the agent are lit, its lantern; the rest is drawn dark. A box the agent walks away from leaves the picture, and when the agent comes back the model must draw it again from memory. The rules:

```python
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
```

```text



  ...B.
  .....
  G.@..
  .....
  #####
```

Each room gets 3 to 5 random wall segments, and the agent repeats its last action with probability 0.8, so it wanders off and loses sight of things. There are 8,000 training episodes of 64 steps and 500 test episodes from a different random seed.

The world model is a small convolutional network (5 residual blocks, 64 channels, about 373,000 parameters). It reads the last `K` frames, the action and an augmentation level, and predicts each of the 256 cells of the next frame as one of six types. Each model trained for 3,000 steps of 256 examples (about 1.5 passes over the 512,000 training transitions) with cross-entropy loss and AdamW, in 80 to 90 seconds on an NVIDIA GeForce RTX 4060 Laptop GPU (8 GB) with PyTorch 2.11. The arms vary two things, with 3 training seeds each:

- Context: `K` = 4 or 16 frames.
- Augmentation of the context in training: none; GameNGen-style Gaussian noise with a level drawn up to 0.7 (GameNGen's value) or up to 0.2; or cell swaps, where each context cell becomes a random type with a probability drawn up to 10%.

Each model is tested on the 500 test episodes two ways: teacher-forced, with real past frames as context at every step, and open-loop, starting from the real frame 0 with the true actions and feeding its own predicted frames back in for 64 steps.

### The results

| Model (3 seeds each) | Wrong lit cells, real context | Wrong lit cells after 10 / 32 / 64 own frames | Agent in the right place at step 64 | Median steps to the first wrong frame | Boxes and gems redrawn after 1-3 dark frames |
|---|---|---|---|---|---|
| 4-frame context | 0.47% | 6.7% / 24.0% / 34.0% (30.8-37.3) | 57% (52-61) | 14 | 98.5% (97.2-99.5) |
| 4-frame, noise up to 0.7 | 0.53% | 9.4% / 25.3% / 34.6% (31.4-38.0) | 56% (51-60) | 9 | 35.8% (31.0-40.6) |
| 16-frame context | 0.29% | 0.1% / 10.6% / 28.2% (25.0-31.4) | 65% (61-69) | 30 | 99.2% (98.4-99.9) |
| 16-frame, noise up to 0.2 | 0.33% | 0.9% / 12.8% / 29.7% (26.4-32.7) | 63% (59-67) | 23 | 86.2% (83.1-89.5) |
| 16-frame, noise up to 0.7 | 0.42% | 5.3% / 19.3% / 31.8% (28.7-34.8) | 60% (56-64) | 11 | 52.4% (47.3-57.9) |
| 16-frame, cell swaps up to 10% | 0.38% | 1.9% / 14.0% / 29.4% (26.4-32.5) | 63% (58-67) | 18 | 80.6% (76.5-84.5) |

Ranges are 95% bootstrap intervals over the 500 test episodes, with each episode's value averaged over the three seeds. The seeds barely differ (the 16-frame model's step-64 error was 28.4%, 28.1% and 27.9%), because all three trained on the same data.

![Three rows of seven small grids at steps 0, 6, 16, 24, 32, 48 and 64 of one test episode. Top row: the true frames, the full room at step 0, then only a 5 by 5 lit window around the agent. Middle row, the 4-frame model: at step 6 it draws floor where a box should reappear, and by step 16 its lit window is in the wrong place, with dots on every wrong cell. Bottom row, the 16-frame model: correct through step 24, a few wrong cells at step 32, then lost by step 48.](/diagrams/n08-strip.svg "One test episode rolled out open loop by a 4-frame and a 16-frame model trained here. Dots mark cells that differ from the true frame.")

In this episode the agent's first step takes a box out of the light, and when it comes back into view at step 6, the 4-frame model draws floor there. At step 12 it does the same to a wall last seen in frame 0. Two steps later the true agent walks into that wall and stops, while the model's agent walks through it, and from then on the model's lantern is in the wrong place. The 16-frame model gets both right, then makes the same kind of mistake at step 31 with walls and a box last seen in frame 0.

What the numbers show:

- Teacher forcing hides the collapse. With real context, the two models without augmentation got cells that were lit in the previous frame wrong about 0.001% of the time. Fed their own frames, the same models got 28-34% of lit cells wrong by step 64. The median first wrong frame was the same either way, step 14 for 4 frames and step 30 for 16, so memory misses trigger the collapse, and feeding back its own frames turns one missing wall into a wrong agent position and then a wrong room.
- Memory is exactly the context. With real context, both models redrew 98-99% of boxes and gems that had been dark for fewer frames than they could see, and none that had been dark longer (0 of 1,338 per seed for the 4-frame model); they drew floor, the commonest cell. Longer context moved the first mistake from step 14 to step 30, but by step 64 both models had lost about a third of the room.
- GameNGen's fix hurt, and more noise hurt more. Noise up to 0.7 cut the 16-frame model's redrawn boxes and gems from 99% to 52% and moved its first mistake from step 30 to step 11. Weaker noise and cell swaps did less damage, and no augmented model had lower error than its baseline after the first step. This model makes almost none of the errors the fix targets, small mistakes in what it just drew. Its errors come from missing memory, and training it to distrust its context taught it to doubt a box seen in only a frame or two.

![A line chart of the share of wrong cells in the lit area against the number of frames generated, 1 to 64, for four models. Teacher-forced lines stay near 0% throughout. Open-loop lines: the 4-frame model rises from step 5 to about 34% at step 64; with noise augmentation it rises earlier and ends at about 35%. The 16-frame model stays near 0% until step 16, then rises to about 28%; with noise augmentation it rises from the start and ends at about 32%.](/diagrams/n08-drift.svg "Error on the lit cells of each predicted frame, open loop (thick, with 95% bands) and teacher-forced (thin); noise means Gaussian noise up to 0.7. LanternWorld, mean of 3 seeds per model.")

![A bar chart of the share of boxes and gems drawn correctly when they come back into the light, grouped by how many frames they had been dark: 1-3, 4-7, 8-15, 16-31 and 32-63. The 4-frame model gets 98% at 1-3 and 0% for every longer gap. The 16-frame model gets 99%, 98% and 98% for gaps up to 15 and 0% for 16 and longer.](/diagrams/n08-memory.svg "Boxes and gems redrawn correctly after leaving the light, with real past frames as context, mean of 3 seeds, 95% bootstrap intervals over 500 test episodes.")

### What this does and doesn't say

All 18 training runs and their evaluations used about 31 minutes of GPU time and no API calls ($0 on the ledger); generating the data took 4 seconds on the CPU.

The toy puts a number on DeepMind's own warning that "object permanence can shift or drift over time": a frame-by-frame model forgets everything older than its context, and once it feeds on its own frames, one forgotten object can derail everything after it. It does not show that noise augmentation is a bad idea. GameNGen draws continuous images whose small errors compound; this model draws exact cells and rarely makes such errors, so the fix had nothing to repair. The toy is also deterministic, its frames are 16 × 16 symbols rather than 720p video, and its memory has no tricks, while Genie 3's minute of memory comes from methods DeepMind hasn't described.

## What isn't shown yet

- Any measurement of Genie 4: no paper, benchmark or human-rating number, no consistency length beyond "around a minute," no latency; only selected videos.
- How Genie 3 and 4 remember. Going from 16 frames to a minute of memory is the line's biggest jump, and no post says whether it comes from longer context, a compressed memory or something else.
- Weights and code. No Genie model has released either; the first paper says "We have chosen not to release the trained model checkpoints." GameNGen's paper doesn't release its own. DreamerV3's code is public under the MIT license, and Cosmos weights under the NVIDIA Open Model License.
- What "consistent" means. No Genie post defines or measures it, say by walking away from an object and back.
- Transfer. SIMA 2 improved inside Genie 3 worlds, by DeepMind's account, with no numbers and no test back in real games.
- Physics. Cosmos measured it and found it hard; Genie 4 claims "aerodynamics, collisions, and more" with no test.
- Conflict of interest. Every Genie number is DeepMind evaluating its own model, and the frontier-safety section of Genie 4's model card relies on evaluations of other Gemini models.

## In the real world

- Access. Genie 4 started with trusted testers and reached eligible Google AI Ultra subscribers in Project Genie on November 18, 2026. Update: on November 19, Google said Genie 4 is available to developers through the Gemini API, generating "continuous 720p worlds at 24fps with synchronized native audio"; the post gave no prices.
- Real places. Since May 19, 2026, Project Genie can start a world from Street View imagery of U.S. locations, though the Genie 4 page says it "is currently unable to simulate real-world locations with perfect accuracy."
- Watermarks. All Genie 4 video and audio carries SynthID, Google's invisible watermark.
- Open options. DreamerV3's code and the Cosmos weights are public, though the larger Cosmos models need far more memory than a laptop GPU has.

## Common misconceptions

- **"Genie renders a 3D scene like a game engine."** Genie 3's post says it generates frame by frame with no explicit 3D representation. The consistency is learned, which is why it can drift.
- **"Genie 4 stays consistent for two minutes."** DeepMind's pages say "around a minute of continuous interaction." The two-minute figure comes from press coverage.
- **"A model that predicts the next frame well will play well."** In the toy here, a model with under 0.5% one-step error got 28-34% of cells wrong after 64 of its own frames. GameNGen needed noise augmentation to stay stable.
- **"Longer context fixes drift."** It adds memory, and the slide still comes. Here, 16 frames instead of 4 delayed the first mistake from step 14 to step 30, but by step 64 both models had about a third of the lit cells wrong.

## Key takeaways

- A world model predicts the next frame from past frames and an action. Run in a loop, it becomes a world you can walk through, or a simulator an agent can practice in.
- The Genie line went from 1 frame per second with 16 frames of memory in 2024 to 720p at 24 frames per second with about a minute of memory in 2025. Genie 4 adds sound and steering by text, but DeepMind has published no measurement of it beyond resolution and frame rate.
- Two problems decide how long a generated world holds together: drift, where errors in the model's own frames compound, and memory, where anything older than the context is gone.
- In a toy trained here, a 16-frame model remembered objects for at most 15 dark frames, and noise augmentation hurt, because its errors came from forgetting, which noisy training can't repair.
- Until someone publishes how long a generated world stays the same and how that was tested, a world-model demo is a selected video.

## What's next

Genie 4 keeps a world alive by feeding its own output back in. Part 9 looks at a stranger loop: language models that edit their own weights, what the paper behind that claim measured, and whether a model can repair damage to itself.

## Further reading

- [Genie 4: A new generation of world simulation (Hadsell, Rivas and Qi, Google DeepMind, October 27, 2026)](https://deepmind.google/blog/genie-4-a-new-generation-of-world-simulation/): the announcement, with the audio, steering and limitations statements.
- [Genie 4 model page](https://deepmind.google/models/genie/) and [Genie 4 model card (Google DeepMind, November 2026)](https://deepmind.google/models/model-cards/genie-4/): the "around a minute" limit, 720p at up to 24 fps, and the evaluation without numbers.
- [Genie 3: A new frontier for world models (Parker-Holder and Fruchter, Google DeepMind, 2025)](https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/): real-time 720p worlds, one minute of visual memory, the limitations list.
- [Genie 2: A large-scale foundation world model (Parker-Holder et al., Google DeepMind, 2024)](https://deepmind.google/discover/blog/genie-2-a-large-scale-foundation-world-model/): the autoregressive latent diffusion design.
- [Genie: Generative Interactive Environments (Bruce et al., arXiv 2402.15391v1, 2024)](https://arxiv.org/abs/2402.15391): latent actions from unlabeled video.
- [Project Genie (Google, January 29, 2026)](https://blog.google/innovation-and-ai/models-and-research/google-deepmind/project-genie/) and [Project Genie update featuring Genie 4 (Google, November 18, 2026)](https://blog.google/innovation-and-ai/models-and-research/google-deepmind/genie-4-now-available-project-genie/): the app, its access rules and session limits.
- [Diffusion Models Are Real-Time Game Engines (Valevski et al., arXiv 2408.14837v2, ICLR 2025)](https://arxiv.org/abs/2408.14837): GameNGen, noise augmentation and the drift ablation.
- [Mastering Diverse Domains through World Models (Hafner et al., arXiv 2301.04104v2)](https://arxiv.org/abs/2301.04104), published in [Nature (2025)](https://www.nature.com/articles/s41586-025-08744-2): DreamerV3.
- [Training Agents Inside of Scalable World Models (Hafner, Yan and Lillicrap, arXiv 2509.24527v1, 2025)](https://arxiv.org/abs/2509.24527): Dreamer 4, diamonds from offline data.
- [Cosmos World Foundation Model Platform for Physical AI (NVIDIA, arXiv 2501.03575v3, 2025)](https://arxiv.org/abs/2501.03575): open world models for robots and driving, with physics tests.
- [SIMA 2 (Google DeepMind, November 2025)](https://deepmind.google/blog/sima-2-an-agent-that-plays-reasons-and-learns-with-you-in-virtual-3d-worlds/): an agent playing and self-improving in Genie 3 worlds.
- [Genie 4 now available through the Gemini API (Google, November 19, 2026)](https://blog.google/innovation-and-ai/technology/developers-tools/genie-4-in-gemini-api/): the developer release noted in the update above.
