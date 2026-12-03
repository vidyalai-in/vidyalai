---
title: "November 2026's Frontier Models, and What the Month Added Up To"
description: "Fable 5.2, GPT-6.2, Gemini 4 and Qwen4-Max from vendor pages, how to read a launch chart, a settings test, and what this series found."
slug: "frontier-models-november-2026"
category: "ai-frontiers"
tags: ["evals", "benchmarks", "statistics", "cost", "reasoning"]
series: "ai-frontiers"
seriesOrder: 14
pubDate: 2026-11-30
updatedDate: 2026-12-03
---

## TL;DR

Between October 28 and November 18, 2026, Google, Anthropic, Alibaba and OpenAI shipped seven frontier models: Gemini 4 Carbon, Hydrogen and Neon, Claude Fable 5.2 (with its vetted twin Mythos 5.2), Qwen4-Max, and GPT-6.2 Astra and Sol. Read from the vendors' own posts and model cards, each launch claims a lead somewhere, and each lead depends on settings the chart doesn't always show. On the Artificial Analysis Intelligence Index, as charted in OpenAI's launch post, Claude Opus 5.5 scores 34.8 at low effort and 59.1 at max, a bigger gap than the 5.5 points between the top four models in that chart at their best settings. The same model on the same 70-task science benchmark appears as 58.7%, 59.0% or 63.3% depending on whose launch post you read. The independent trackers agree only roughly: Epoch AI's index puts Fable 5.2, Gemini 4 Neon and GPT-6.2 Astra within 1.5 points with overlapping intervals, and the Arena's human-vote leaderboard puts Gemini 4 Carbon first and Fable 5.2 eighth. In a small test here on 120 short programs, switching Claude Haiku 5.5 from low effort with thinking off to high effort with thinking on took it from 35% to 99%, while swapping Haiku for Sonnet 5.5 at the same setting moved the score by at most 6 points. The article closes the series' November run with what Parts 1 to 13 showed and what none of them could show yet.

## Why it matters

Claude Opus 5.5 scores 34.8 on one benchmark index, and 59.1 on the same index. Nothing changed between the two runs except one request field, the effort setting.

Every frontier launch comes with a chart, and the charts decide what people believe about a model before anyone outside the lab has run it. In November 2026 four labs published those charts within three weeks of each other, often about the same benchmarks, sometimes with each other's models in them. Reading them side by side shows where the numbers agree, where they don't, and which settings, harnesses and axes did the work. [Measuring LLMs Part 11](/blog/reading-model-cards/) built a checklist for reading one model card; this finale applies it to a whole month of launches, and then to the series.

## The intuition

A launch chart is like the fuel economy on a car advert. The number is real, but it was measured by the maker, on a test cycle the maker picked, with the air conditioning off. Two adverts with different test cycles can't be compared by their headline numbers, and your own driving won't match either.

The analogy breaks in two ways. Cars have a standard test set by regulators; AI benchmarks have no standard harness, so each lab runs the same test its own way. And a car's fuel economy is fixed when it leaves the factory, while a model's "settings" are chosen per request: you can run Opus 5.5 at low effort for a fraction of the cost and get the 34.8, or at max and get the 59.1.

## The November releases, from the vendors' pages

Each row below comes from the lab's own announcement, model card or API docs. Effort, in these posts, is a request setting that controls how much a model thinks before answering: more effort means more hidden reasoning tokens, higher cost and usually higher scores.

| Date (2026) | Model | Lab | Access at launch | API price per 1M tokens, input / output | Context window |
|---|---|---|---|---|---|
| Oct 28 | Gemini 4 Carbon | Google | Cyber defenders first; developers and Ultra subscribers from Nov 10 | $2 / $10 until Nov 30, then $4 / $20 | 1M, input and output combined |
| Nov 9 | Claude Fable 5.2 and Mythos 5.2 | Anthropic | Fable: API, apps and the big clouds; Mythos: vetted organizations | $8 / $40 ($16 / $80 fast mode) | 1M, up to 128K output |
| Nov 12 | Gemini 4 Hydrogen | Google | All tiers, including Search and the Gemini app | $1.50 / $7.50 | 1M |
| Nov 16 | Qwen4-Max | Alibaba | API and Alibaba apps; no weights announced | $1.50 / $4.50 (international) | 1M |
| Nov 17 | GPT-6.2 Astra | OpenAI | ChatGPT paid plans, Codex, API | $8 / $40 | 1,050,000, up to 128K output |
| Nov 17 | GPT-6.2 Sol | OpenAI | Same as Astra | $2 / $10 | 1,050,000, up to 128K output |
| Nov 18 | Gemini 4 Neon | Google | API, Gemini for business, Pro and Ultra subscribers | $3 / $15 | 1M |

A few facts the table can't hold:

- Anthropic says "Claude Fable and Claude Mythos are the same underlying model," with Fable carrying cyber and biology safeguards; [Part 4](/blog/ai-vulnerability-discovery-mythos/) covers that split. Blocked Fable requests are answered by Claude Opus 4.8 (cyber) or Opus 5 (biology) instead.
- OpenAI says both GPT-6.2 models "meet the Critical threshold for cybersecurity" in its Preparedness Framework, and that Astra is "our first externally released model to meet the High threshold for AI Self-improvement."
- Carbon is "based on Gemini 4 Argon," the model behind [Part 1](/blog/ai-agents-beat-minecraft/)'s Minecraft run. Google announced Argon on September 30, but Carbon's October 28 post calls Argon "launched two weeks ago," and Epoch AI dates it October 13; none of the three sources says which event its date counts.
- Alibaba's release gives Qwen4-Max 2.4 trillion parameters with 71 billion active per token, a mixture-of-experts design. It names a sixth place on Code Arena and an internal benchmark, Work360, but publishes no benchmark table or model card. Benchmark tables for Qwen4-Max circulate widely; none was found on an Alibaba page, so none is used here.

## How to read a launch chart

The same five checks catch most of what a launch chart leaves out.

### 1. Which setting is each bar?

A single model now has up to five scores, one per effort level. Anthropic's table scores "show each model's highest-available effort unless otherwise noted," OpenAI charts every level as a curve against cost per task, and Google reports Gemini "with the highest thinking settings unless indicated otherwise."

![Dot plot of the Artificial Analysis Intelligence Index v5.0.1 on an axis from 0 to 70, one row per model, one dot per effort setting. Claude Fable 5.2 runs from 53.9 at low to 64.6 at max. GPT-6.2 Astra from 45.7 to 62.1. Gemini 4 Carbon from 54.2 at low to 60.0 at high, its highest setting. Claude Opus 5.5 from 34.8 to 59.1. GPT-6.2 Sol from 40.6 to 57.3. GPT-6 Astra from 43.3 to 56.9.](/diagrams/n14-effort-spread.svg "The same index, each model at each effort setting. Data: chart data in OpenAI's GPT-6.2 post (November 17, 2026), citing Artificial Analysis.")

The spread within a model is larger than the gaps between models. Opus 5.5 moves 24.3 points from low to max; the four leaders in the chart sit within 5.5 points of each other at their best settings. Settings can also be picked per benchmark. Anthropic's headline FrontierCode 2.0 score for Fable 5.2, a coding test of whether maintainers would merge a model's changes, is 49.1% at xhigh, marked as such; at max, the setting used for most of its table, the same chart shows 45.6%.

### 2. Where does the axis start?

![Two horizontal bar charts of the same six Agents' Last Exam v1.1 scores. Left, on an axis from 60% to 80%: GPT-6.2 Astra 78.3 at xhigh, Gemini 4 Carbon 77.4 at high, GPT-6 Astra 73.1, GPT-6.2 Sol 73.0, Claude Fable 5.2 72.8 and Claude Opus 5.5 71.6, all at max. Right, the same bars on an axis from 0% to 100%, where they look almost equal. Costs per task range from $1.32 for GPT-6.2 Sol to $60.05 for Claude Fable 5.2.](/diagrams/n14-axis-choice.svg "Agents' Last Exam v1.1 scores from OpenAI's GPT-6.2 post, drawn on a truncated axis and on a full one.")

OpenAI's chart for Agents' Last Exam, a benchmark of long professional workflows, runs from 60% to 80% and, to its credit, marks the cut with an axis-break symbol. On that axis GPT-6.2 Astra's 5.5-point lead over Fable 5.2 fills more than a quarter of the plot. The cost is the larger difference: $2.89 a task against $60.05, which is OpenAI's "5% of the cost."

### 3. Whose harness ran the competitor?

A harness is the program around the model that sets up the task, runs the tools and grades the result. Google's methodology pages say that "all the results for non-Gemini models are sourced from providers' self-reported numbers unless otherwise mentioned." OpenAI's post notes that its Terminal-Bench-Science figure for Fable 5.2 comes from Artificial Analysis's harness, while "Anthropic reported Fable 5.2's score of 74.6% at max reasoning in Claude Code," and that Fable's Agents' Last Exam results "exclude nine tasks that used a fallback model." Here is one benchmark, Terminal-Bench-Science 0.1 (70 science tasks run in a terminal), as each launch printed it:

| Model | Anthropic post, Nov 9 | Google Carbon card, Oct 28 | OpenAI post, Nov 17 | Google Neon card, Nov 18 |
|---|---|---|---|---|
| Claude Fable 5.2 | 74.6% (max, Claude Code) | not shown | 73.3% (max, Artificial Analysis harness) | not shown |
| Claude Opus 5.5 | 58.7% | 59.0% (via Artificial Analysis) | 63.3% (max) | 63.3% (public leaderboard) |
| GPT-6 Astra | 68.1% | 63.3% (via Artificial Analysis) | 68.1% (max) | not shown |
| Gemini 4 Carbon | 64.8% | 64.8% (via Artificial Analysis) | not shown | not shown |
| GPT-6.2 Astra | not shown | not shown | 77.1% (max) | not shown |
| Gemini 4 Neon | not shown | not shown | not shown | 70.5% (own run, mean of 5 attempts) |

None of the posts explains why Opus 5.5 is 58.7% in one and 63.3% in another. Size matters too. With 70 tasks, a model that scores 75% has a 95% confidence interval of roughly 63% to 83% (a range built so that 95 of 100 such ranges contain the true rate), so most gaps in this table are inside the noise ([Measuring LLMs Part 3](/blog/eval-statistics/) and [Part 4](/blog/eval-harness-sensitivity/) work through both effects).

Some settings go beyond effort. Google's Carbon methodology reports OSWorld 2.1 scores for Gemini "maxed over 3 runs with a single attempt per run," against competitors' own published numbers. Best of three runs is a different statistic from one run: in the test below, Sonnet 5.5's best of three runs scored 44.2% against an average of 40.6%.

### 4. Who was left off the chart?

Google's Neon table compares Neon with Claude Opus 5.5 and GPT-6.2 Sol, not with Fable 5.2 or GPT-6.2 Astra, the two models that score higher on the index Google quotes. Its post is open about the result ("#3 overall... landing just behind larger, slower models"), but the table alone shows Neon ahead in 16 of 19 rows. Anthropic's Fable table, published eight days before GPT-6.2, compares against GPT-6 Astra; OpenAI's charts include Fable 5.2 and Gemini 4 Carbon but not Neon, released a day later.

### 5. Is the test still the same test?

Artificial Analysis changed its index three times in five weeks. Version 5.0 (October) added three tests and dropped four; 5.0.1 (November) regraded CritPt; 5.0.2 swapped Terminal-Bench 4.0 for 4.1, scored with "updated verifiers that improve reliability and resistance to reward hacking," and regraded FrontierCode. Carbon's October 28 post says it "ranks #1 on the recently updated v5.0 of Artificial Analysis Intelligence Index at 59." On v5.0.2, retrieved November 30, Carbon at high scores 60.1 and is the fourth-ranked model. Carbon's own score barely moved; the field around it did. Tests also saturate, meaning models score so close to the ceiling that the test stops telling them apart: Anthropic retired CyberGym from its system card for that reason ([Part 4](/blog/ai-vulnerability-discovery-mythos/)), and [Measuring LLMs Part 5](/blog/benchmark-contamination/) covers the related problem of public test questions leaking into training data.

## What the independent trackers say

Three outside groups rank these models with methods of their own.

| Tracker (date) | What it measures | Top of the board |
|---|---|---|
| Artificial Analysis Intelligence Index v5.0.2 (retrieved Nov 30) | Nine tests it runs itself, 60% of the weight on private test sets | Fable 5.2 max 64.8; GPT-6.2 Astra max 62.2; Neon xhigh 61.5; Carbon high 60.1; Opus 5.5 max 59.1 |
| Epoch Capabilities Index (CSV retrieved Nov 30) | One scale fitted across many benchmarks, with uncertainty intervals | Fable 5.2 173.2 (interval 169.7 to 176.9); Neon 171.8; GPT-6.2 Astra 171.6; Carbon 169.1 |
| Arena text leaderboard (page dated Nov 22) | Human votes between two anonymous answers | Carbon (high) 1,527; Argon 1,520; Neon 1,512; Fable 5.2 (max) eighth at 1,502 |

Artificial Analysis and Epoch agree that the top tier is Fable 5.2, GPT-6.2 Astra and the Gemini 4 models, and differ on the order. On the Arena, no GPT-6.2 model is in the top 15, and a model called Muse Wonder (max) ties Neon at 1,512. Epoch's intervals for its top three overlap almost entirely, so its own data doesn't name a winner. The Arena measures which answer people prefer in a chat, a different question from finishing a 70-task science run, and [Measuring LLMs Part 7](/blog/chatbot-arena-elo/) explains how its Elo-style ratings are fitted and why about 13,700 votes per model are needed to separate two models 10 points apart.

Two more numbers from the trackers. Qwen4-Max scores 42.8 on the Artificial Analysis index (no effort level listed) and 160.0 on Epoch's, level with Claude Haiku 5.5. And GPT-6.2 Sol scores slightly below GPT-6 Sol on Epoch's index (162.6 against 163.7), while OpenAI's post calls it "smarter, more efficient" than GPT-6.1 Sol; both can be true, since the comparison models differ.

## What the month added up to: Parts 1 to 13

This series read one development per part from its primary sources and tested a small version of each. The table pairs what each source showed with what it couldn't.

| Part | What the primary sources showed | What wasn't shown yet |
|---|---|---|
| [1. Agents beat Minecraft](/blog/ai-agents-beat-minecraft/) | Four Gemini 4 Argon agents beat the game in 27 h 14 min, writing 2,783 programs | One run, no code or logs; no test without the team |
| [2. Open-weight frontier](/blog/open-weight-frontier-2026/) | Six labs released 500B to 2.8T weights; three of six licenses are standard permissive ones | No matched-settings evaluation of all six; the gap depends on index version |
| [3. Pretraining poisoning](/blog/pretraining-poisoning-agent-backdoors/) | 0.1% poisoned tokens planted a backdoor that survived clean fine-tuning: up to 92.7% attack success within 32 tries | Trigger test set rebuilt Nov 12 with no corrected number; largest model 4B |
| [4. Mythos and bug finding](/blog/ai-vulnerability-discovery-mythos/) | 5,087 vulnerabilities disclosed by Nov 2, 629 known patched | Most findings unverifiable until disclosure; headline evals are Anthropic's own |
| [5. Diffusion LMs](/blog/diffusion-language-models/) | DiffusionGemma 69.1% vs Gemma 4's 88.3% on AIME 2026 | Speed claims vendor-run at small batch; no like-for-like speed test |
| [6. GitSwarm](/blog/gitswarm-agent-swarms/) | 30/30 proofs in one LLM-judged run with a shared Git repo | Best-of-N with a perfect checker also gets 30/30; no ablation of the repo |
| [7. Erdős problems](/blog/ai-erdos-problems-math/) | Lean-checked proofs, and a disproof checked by nine outside mathematicians; Epoch's fixed protocol: 3% of 68 | Most AI proofs unrefereed; failed attempts mostly uncounted |
| [8. Genie 4](/blog/world-models-genie/) | 720p at up to 24 fps, "around a minute" of consistency | No measurements beyond resolution and frame rate |
| [9. Self-rewriting weights](/blog/llms-rewrite-own-weights/) | Abstract's 6.6 points is the best of three edits from eight sessions | One session per size; no code or edited weights |
| [10. Long context vs compaction](/blog/long-context-vs-compaction/) | Compaction at 12K tokens moved agent accuracy −3.7 to +5.6 points | Every result one run; savings from the authors' own price model |
| [11. Self-improving agents](/blog/self-improving-agents/) | Prompt and harness rewrites gained on small held-out sets | Several gains tuned near the test; nothing past ~20 rounds |
| [12. Agents doing ML engineering](/blog/agents-ml-engineering/) | Agent-written kernels 4.40× faster on 209 problems | No paper repeats its main result; AutoRL's agents watched benchmark scores |
| [13. Latent reasoning](/blog/latent-reasoning/) | Reads Hybrid Reasoning Agents, Latent Lattice LMs and In-Place Test-Time Training on reasoning in hidden vectors instead of written tokens | See Part 13's own list |

Read down the right-hand column and four patterns repeat. Most headline results are one run, with no interval. Most are measured by the team that built the system. Most papers release no code, prompts or weights. And most numbers depend on a setting, harness or test version that the headline leaves out. November's launch charts show the same habits.

## What the evidence shows

Every number below is reported by its source and not reproduced here.

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Fable 5.2 leads FrontierCode 2.0 | 49.1% at xhigh; 45.6% at max | Anthropic Fable 5.2 post, benchmark table and FrontierCode chart | Headline uses its best setting; OpenAI's chart shows the same values |
| GPT-6.2 Astra leads Agents' Last Exam | 78.3% (xhigh) vs Fable 5.2 72.8% (max), $2.89 vs $60.05 per task | OpenAI GPT-6.2 post, Agents' Last Exam chart | Fable excludes nine fallback tasks; axis starts at 60% |
| GPT-6.2 Astra on Terminal-Bench-Science | 77.1% (max) | OpenAI post, science chart | 70 tasks; Fable 5.2 is 74.6% or 73.3% by harness |
| Effort moves one model more than the field | Opus 5.5: 34.8 (low) to 59.1 (max) | OpenAI post, Intelligence Index v5.0.1 chart | Artificial Analysis data quoted by OpenAI |
| Neon "#3 overall" | 61 at xhigh | Google Neon post; model card table | Table compares only Opus 5.5 and GPT-6.2 Sol, self-reported |
| Carbon "#1" | 59 on index v5.0 | Google Carbon post, Oct 28 | Fourth on v5.0.2 at 60.1 |
| Carbon OSWorld 2.1 | 81.5% | Carbon model card; methodology, "Computer use" | Gemini maxed over 3 runs |
| Qwen4-Max size and rank | 2.4T total, 71B active; sixth on Code Arena | Alibaba press release, Nov 16 | No benchmark table or model card found |
| Top of Epoch's index | 173.2, 171.8, 171.6 | Epoch eci_scores.csv, Nov 30 | Intervals overlap |

## Try it small

The launch charts change effort, thinking, harness and attempts all at once. This test changes one of them at a time, on a task where the right answer can be checked by a script, with the two models this project may call.

### Setup

The AI writing agent behind this article wrote a generator for short Python programs: three integer variables, a loop and a few arithmetic or `if` statements, ending in `print`. Three tiers differ in size: short (4 loop passes, 2 statements), medium (8 and 3) and long (14 and 4), 40 programs each from a fixed seed. The answer key comes from running each program. The model sees the code and must return the printed integer as JSON through structured outputs, `{"answer": <integer>}`, so any working-out has to happen in hidden thinking, not in the reply.

The main comparison is two settings, the same for both models: low effort with thinking off (`disabled` for `claude-haiku-5-5`; `between_tools` for `claude-sonnet-5-5`, which rejects `disabled`; with no tools in the request, Sonnet produced no thinking in any of these replies), and high effort with adaptive thinking, where the model decides whether and how much to think. Haiku also ran at low, medium and max effort with adaptive thinking, and both models ran once more with thinking off but a free-text reply that may show its working before an `ANSWER:` line, a different harness for the same model and setting. Arms with thinking off and Haiku's thinking arms below max ran three times per program; Haiku at max and Sonnet's thinking arms ran once. All 2,689 requests, 22 of them pilots, went through the ledger, and all but the pilots through the Message Batches API, which runs requests asynchronously at half price. The code below runs from the folder that holds `lab/`:

```python
from lab import launchcharts as L

items = L.make_items()  # 120 programs from a fixed seed, answer key by running them
print(len(items), "programs:", {t: sum(i["tier"] == t for i in items) for t in L.TIERS})

it = next(i for i in items if i["id"] == "s00")
print(it["code"])
print("key:", it["answer"])

# The two settings, as request fields (Haiku 5.5; Sonnet 5.5 uses "between_tools" for off)
low_off = dict(thinking={"type": "disabled"}, output_config={"effort": "low", **L.FORMATS["json"]})
high_on = dict(thinking={"type": "adaptive"}, output_config={"effort": "high", **L.FORMATS["json"]})

print(L.parse('{"answer": 8}', "json") == it["answer"])
print("Haiku, low effort, thinking off: %.3f (95%% CI %.3f to %.3f)" % L.wilson(126, 360))
```

```text
120 programs: {'short': 40, 'medium': 40, 'long': 40}
x = 4
y = 8
z = 9
for i in range(4):
    z = abs(y - i) + 4
    if i % 3 == 0:
        y = abs(y - i) + 8
    else:
        y = (i + 5) % 17
print(z)
key: 8
True
Haiku, low effort, thinking off: 0.350 (95% CI 0.303 to 0.401)
```

### Results

![Two-panel dot plot with 95% Wilson intervals. Claude Haiku 5.5: low effort with thinking off 35.0% (126 of 360); the same with working shown in a free-text reply 96.1%; low effort with adaptive thinking 95.3%; medium 99.2%; high 99.4%; max 100% (120 of 120). Claude Sonnet 5.5: low effort with thinking off 40.6% (146 of 360); the same with working shown 99.2%; low effort with adaptive thinking 71.7% (86 of 120); high effort with adaptive thinking 97.5% (117 of 120).](/diagrams/n14-spotcheck.svg "Share of 120 generated programs answered correctly, per reply, by model and setting.")

With thinking off and only the JSON answer allowed, Haiku got 35.0% of replies right (95% Wilson interval 30.3% to 40.1%) and Sonnet 40.6% (35.6% to 45.7%). Both fell with program length: Haiku from 57.5% on short programs to 9.2% on long ones, Sonnet from 56.7% to 20.0%. At high effort with adaptive thinking, Haiku scored 99.4% (98.0% to 99.8%) and Sonnet 97.5% (92.9% to 99.1%).

Measured on the same programs, the setting moved Haiku by 64.4 points (paired bootstrap interval 56.4 to 72.5) and Sonnet by 56.9 (48.6 to 65.6). The model moved the score far less: Sonnet beat Haiku by 5.6 points with thinking off (0.6 to 10.6) and trailed it by 1.9 at high effort (5.0 behind to 0.6 ahead). A chart comparing the two models here would mostly report its settings.

The same effort label also meant different things to the two models. At low effort with adaptive thinking, Haiku thought on 262 of 360 replies and scored 95.3%; Sonnet skipped thinking on 66 of 120 programs, mostly the short ones, and scored 71.7%, 23.6 points below Haiku (15.6 to 31.9). When Sonnet did think at low effort it sometimes kept going: 7 of its 120 replies hit the 8,000-token cap and 5 of those had no answer, counted as wrong. Higher settings bought little once Haiku was near the ceiling. Max effort used three times the output tokens of high (1,468 against 489 on average) for 0.6 more points.

The reply format mattered as much as thinking. With thinking still off at low effort, letting the models write their working before an answer line lifted Haiku to 96.1% and Sonnet to 99.2%. One Haiku reply begins "I need to trace this carefully," then steps through the loop one pass at a time. A harness that asks for the answer alone and one that allows working are, for this task, two different benchmarks.

Repeats show the best-of-runs effect from the Carbon methodology. Sonnet's three thinking-off runs scored 44.2%, 37.5% and 40.0%; reporting the best run instead of the mean adds 3.6 points without any change to the model. Counting a program as solved if any of three replies was right (pass@3) gives 50.0%.

The 2,689 requests cost $1.35 from the ledger, $0.07 of it pilots. Haiku arms cost from under $0.01 to $0.05 each; Sonnet's ran from $0.14 with thinking off to $0.43 at low effort with thinking, where the cut-off replies ran long. The 20 batches took 38 minutes in total. One Haiku reply also ran to its 16,000-token cap and one high-effort Sonnet reply to 8,000; the second Sonnet run at high effort was stopped by the budget guard after 27 programs and is left out of the numbers above.

### What this does and doesn't say

The programs are synthetic, short and written for this test, with answers small integers, so this is a narrow arithmetic-tracing task, far from the agentic, multi-hour benchmarks in the launch charts. It measures two small models that this project may call; no Fable, Opus, GPT or Gemini model was run. Haiku and Sonnet effort levels are calibrated by Anthropic per model, so "low" on one is not "low" on the other. The answer key comes from running each program, so grading is exact; the task design, prompts and analysis came from the AI writing agent that ran this test, with no human review. What the test does show is the size of the effect: on one task, the setting alone moved a score by around 60 points, the reply format by about the same, and the choice between two models by under 6.

## What isn't shown yet

- Matched-settings comparisons. No source runs Fable 5.2, GPT-6.2 Astra, Gemini 4 Neon and Qwen4-Max on one harness at stated, equal settings and publishes per-task results; Artificial Analysis comes closest and changes versions often.
- Repeats and intervals in launch charts. Vendor charts show points without error bars; Google says it averages "over multiple trials for smaller benchmarks" without saying how many for most of them.
- Qwen4-Max's evidence. Alibaba's release names a rank and an internal benchmark; no model card, system card or benchmark table was found on an Alibaba page as of November 30.
- What "Default Fallback" means. Artificial Analysis labels its Fable 5.2, Opus 5.5 and Sonnet 5.5 entries that way without defining it on its methodology page, and OpenAI excluded nine fallback tasks from Fable's Agents' Last Exam score. How often safeguards route a benchmark task to another model is not published for any lab.
- The settings people actually use. Anthropic says medium effort is "the default in Claude apps and Claude Code"; Google's Hydrogen and Neon default to high. Launch tables mostly show max.
- Conflicts of interest. Each lab chose the benchmarks, harnesses, settings and competitors on its own chart, and Google's competitor numbers are other labs' self-reports.

## In the real world

- Default settings score below the headlines. On the Artificial Analysis index (v5.0.2) Fable 5.2 scores 64.8 at max and 56.3 at medium, the default in Anthropic's apps; GPT-6.2 Astra at its low setting (45.7) scores below Opus 5.5 at medium (48.3).
- Price per token doesn't decide the bill. Fable 5.2 and GPT-6.2 Astra both list at $8 / $40 per million tokens, yet OpenAI's own chart puts them at $60.05 and $2.89 per Agents' Last Exam task at their chosen settings, because they use very different numbers of tokens.
- Prices move. Carbon's introductory price of $2 / $10 ends today, November 30, and becomes $4 / $20, Google's post says.
- The cheaper tier covers most of the gap at a fraction of the cost: GPT-6.2 Sol is "within 0.5 points" of Astra on FrontierCode at "about one-fifth the cost," and Anthropic itself recommends starting with Opus 5.5 rather than Fable for "most coding and knowledge tasks."

## Common misconceptions

- **"A launch chart compares models."** It compares configurations: a model at an effort level, in a harness, on one version of a test, often with competitors' numbers taken from their own reports.
- **"The model at the top of the chart is the best model."** Artificial Analysis and Epoch put Fable 5.2 first, the Arena puts Gemini 4 Carbon first, and Epoch's top three have overlapping intervals.
- **"Higher effort always scores higher."** Fable 5.2 scored 49.1% on FrontierCode at xhigh and 45.6% at max, and several of OpenAI's curves dip at xhigh while costing more.
- **"A 5-point lead is a big lead."** On a 70-task benchmark the 95% interval around one score is about 20 points wide.
- **"Independent leaderboards settle it."** They measure different things (private task suites, a fitted capability scale, human chat preferences) and they revise their methods, sometimes monthly.

## Key takeaways

- Seven frontier models shipped in three weeks; each launch claimed a lead, and each lead was measured by the lab that built the model.
- Before trusting a launch chart, check five things: the setting behind each bar, where the axis starts, whose harness ran the competitors, which models were left off, and which version of the test was used.
- One model's spread across effort settings can exceed the gap between the top four models in a launch chart.
- The two benchmark trackers agree on a top tier of Fable 5.2, GPT-6.2 Astra and Gemini 4, not on a winner, and the human-vote Arena ranks the models differently again.
- Across this series, most headline results were single runs, self-evaluated and unreleased; the open question each time was the same: has anyone else reproduced it?

## What's next

This part closed the November run of AI Frontiers: fourteen recent developments, each read from its primary sources and tested at small scale. [Part 15](/blog/sleep-framework-continual-learning/), added in December, covers Google's sleep framework for learning new things without forgetting old ones. To go deeper on how to check results like these yourself, start the [Measuring LLMs series](/blog/why-llm-evals-are-hard/); to see how the agents in so many of these papers are built, start the [Agentic AI series](/blog/what-is-an-ai-agent/).

## Further reading

- [Introducing Claude Fable 5.2 and Claude Mythos 5.2 (Anthropic, November 9, 2026)](https://www.anthropic.com/claude-fable-and-mythos-5-2): benchmark table, effort-versus-cost charts, prices and availability.
- [Introducing GPT-6.2 Astra and Sol (OpenAI, November 17, 2026)](https://openai.com/index/introducing-gpt-6-2-astra-sol/): effort curves with cost per task for every benchmark, footnoted competitor sources.
- [Gemini 4 Carbon: our next frontier model (Google, October 28, 2026)](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-carbon/), [Gemini 4 Carbon is now available (November 10)](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-carbon-now-available/), [Introducing Gemini 4 Hydrogen (November 12)](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-hydrogen/) and [Introducing Gemini 4 Neon (November 18)](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon/).
- [Gemini 4 Carbon model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-4-Carbon-Model-Card.pdf) and [Neon model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-4-Neon-Model-Card.pdf), with the evaluation methodology pages for [Carbon](https://deepmind.google/models/evals-methodology/gemini-4-carbon) and [Neon](https://deepmind.google/models/evals-methodology/gemini-4-neon): results tables and how each number was produced.
- [Alibaba unveils Qwen4-Max (Alibaba Cloud, November 16, 2026)](https://www.alibabacloud.com/press-room/alibaba-unveils-qwen4-max) and [Model Studio pricing](https://www.alibabacloud.com/help/en/model-studio/model-pricing).
- [Artificial Analysis Intelligence Index methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking): the nine tests, weights, repeats and version history.
- [Epoch Capabilities Index](https://epoch.ai/benchmarks/eci): method and the CSV behind the scores here (CC BY).
- [Arena text leaderboard](https://arena.ai/leaderboard/text): human-preference ratings.
