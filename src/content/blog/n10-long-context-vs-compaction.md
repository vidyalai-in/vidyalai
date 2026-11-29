---
title: "Do You Still Need Long Context? Compaction vs the 1M-Token Window"
description: "NVIDIA argues frontier models barely need long context if they compact often. What four papers show, what compaction loses, and a Haiku test."
slug: "long-context-vs-compaction"
category: "ai-frontiers"
tags: ["agents", "memory", "caching", "cost", "evals"]
series: "ai-frontiers"
seriesOrder: 10
pubDate: 2026-11-21
---

## TL;DR

NVIDIA's technical report "You don't need long context" (arXiv 2611.05306v1, November 3, 2026) reran 13 benchmarks with Claude Opus 4.5 and GPT 5.6 Sol while forcing the conversation to stay short: at a threshold as low as 12,000 tokens, the model writes a brief and starts over from it. On agent tasks accuracy moved between -3.7 and +5.6 points; on long documents read with shell commands it rose by up to 40. Its headline savings (2.2x to 8.8x) come from a pricing model the authors built; at real list prices GPT 5.6 Sol cost more with compaction on SWE-bench Verified. Every result is one run.

Three October papers fill in the trade-offs: AutoCompact trains a model to decide when to compact, Cache Engineering drops old tool output from the KV cache without breaking the prompt cache, and MemoryTax finds a strong model searching raw history beat memory systems. This part's test ran Claude Haiku 5.5 through 13 scripted 96-turn sessions: full history answered all 143 late questions; compaction kept 96% to 99% of flagged facts but lost 27% to 77% of details mentioned in passing, and cost only 25% to 34% less, because prompt caching had already made the long history cheap.

## Why it matters

On SWE-bench Verified, NVIDIA's team capped Claude Opus 4.5's conversation at 24,000 tokens, about an eighth of its 200,000-token window, and it resolved more GitHub issues than with nothing removed: 74.8% against 70.0% (Tab. 3). This part asks how a model can do better with less of its own history, and what it gives up.

Context windows have grown to a million tokens; Claude Haiku 5.5, tested here, accepts 1M. Long contexts cost in two ways: every new token looks back at every earlier one, so generation slows and memory fills as context grows ([Inference Part 11](/blog/long-context-inference/)), and models use long inputs less reliably than short ones ([Measuring LLMs Part 9](/blog/long-context-evals/)). The alternative is to keep the context short on purpose, as [Agentic AI Part 5](/blog/context-engineering/) measured on tool-heavy tasks. The new papers say short contexts are enough; this part also tests a case they barely touch, a long conversation where the user's details, changes of plan and standing rules matter later.

## The intuition

Think of a hospital shift change. The night nurse doesn't reread the whole day; the day nurse hands over a sheet: the patient, current medication and doses, what changed today, what to watch tonight. A good sheet is short and lets the night shift work as if it had been there all day.

The context window is the day's full transcript, and compaction is the handover sheet, written by the model when the transcript gets long. NVIDIA claims a good sheet loses almost nothing the task needs.

The analogy breaks in two places. A nurse who needs a detail that missed the sheet can walk down the hall and ask; a model can only do that if its harness kept the full history and gave it a search tool. And the person writing the sheet knows tonight's likely questions; a model compacting a conversation has to guess which details someone will ask about next week.

## Why later tokens cost more

A transformer stores two vectors, a key and a value, for every token it has seen, in every layer: the KV cache. To generate each new token it reads that whole cache from GPU memory, so a 256,000-token context means reading 16 times as much cache per token as a 16,000-token one, and the cache crowds out other users' requests.

NVIDIA measured the effect (§2.5, Fig. 4). Three open-weight models ran under vLLM on 8 or 16 H100 GPUs, each server configured for a maximum context and loaded with as many requests as fit. Shrinking the window from 256K to 16K bought 3.6 times the generated tokens per second for GLM 5.2, 5.6 times for Kimi K2.6 and 7 times for Qwen 3 Coder Next on the same GPUs, and at $3.85 per GPU-hour the same factor in dollars per token (Fig. 1).

Most APIs hide this behind a flat price per token. Anthropic's pricing page says Claude 4.6 and later models "include the full 1M token context window at standard pricing," except Claude Haiku 5.5, which charges five times as much, $0.50 instead of $0.10 per million input tokens, for any request whose prompt passes 100,000 tokens ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)).

Prompt caching changes the arithmetic. The API is stateless, so every turn re-sends the whole history; with caching, the part already seen is read back at a tenth of the input price ([Inference Part 6](/blog/prefix-caching/) explains how servers find the cached prefix). That makes a long context cheap to re-read, but only while the history stays unchanged: summarize or delete an early message and everything after it must be processed again.

## Three ways to keep the context short

NVIDIA compares three regimes, built on mini-swe-agent, a minimal agent loop that runs one shell command per turn (§2.4).

![Three diagrams stacked vertically. Full history: the task, then every turn and result appended to the same conversation. Compaction at a threshold: the task plus a brief plus recent turns, work until the context reaches the threshold, the model writes a new brief, old turns are dropped and the loop repeats. Single-action compaction: the task plus a state description, exactly one action, the model updates the state, and a fresh context starts.](/diagrams/n10-context-regimes.svg "The three context regimes compared in arXiv 2611.05306 (§2.4.1), drawn for this article.")

With full history, every action and result stays in the conversation. With compaction at a threshold, the model is told to stop and write "a concise handoff recap," and a fresh conversation starts from the task and that recap. Settings read "total limit / threshold": at 16K / 12K, compaction starts at 12,000 tokens and the conversation never passes 16,000. With single-action compaction, the model gets the task and a state description, takes one action, updates the state, and the conversation is discarded.

What goes into the recap matters more than how often it happens. Appendix A reports that summaries which "give equal weight to all facts" did worse than briefs written for the work ahead: the task copied near word for word, what the agent is doing and plans next, a plan, the conditions for being done, and pointers to anything else relevant. Their prompt (Appendix G) asks for "exact paths, relevant symbols or commands, observed values," changes made, checks run and dead ends.

For long documents, instead of pasting 500,000 tokens into the prompt, the harness saves them as files and the agent reads them with `grep`, `sed` and `head` (§2.4.2), turning a long input into many short steps.

### What NVIDIA found

On six agent benchmarks, Opus 4.5 with compaction landed between 3.7 points below and 5.6 points above its full-history score, and GPT 5.6 Sol between -3.3 and +4.4; each model ran 22 settings, and at most 5 lost more than 2 points (§3).

| Setting (SWE-bench Verified) | Opus 4.5 resolved | List-price cost | Authors' estimated cost | GPT 5.6 Sol resolved | List-price cost | Authors' estimated cost |
|---|---|---|---|---|---|---|
| Full history | 70.0% | $420.00 | $420.00 | 84.4% | $167.68 | $167.68 |
| 48K / 36K | 73.6% | $379.85 | $130.20 | 88.8% | $186.08 | $55.82 |
| 24K / 18K | 74.8% | $295.75 | $69.71 | 85.0% | $188.96 | $42.52 |
| 16K / 12K | 68.8% | $312.65 | $62.53 | 84.6% | $203.12 | $40.62 |

The two cost columns disagree. "List-price cost" multiplies the tokens used by the providers' published prices. The "estimated optimized retail cost" assumes a provider would charge less per token for short contexts, scaling down to 20% of the full price at 16K, a ratio fitted to the open-weight throughput measurements (App. B). That is how compaction "saves" 3x or more for GPT 5.6 Sol while its list-price bill rose 10% to 21%: it read fewer cached tokens but wrote more new input and output. The headline multiples are all on the estimated scale.

On long-document benchmarks, selective reading took Opus 4.5 from 62.5% to 95.7% mean recall on RULER, and both models to 100% on needle-in-a-haystack (Tab. 14, 15). Part of that is the baseline: these inputs run to about 500,000 tokens (BABILong to 1 million), past Opus 4.5's 200,000-token window in the paper's own Table 1, and the paper doesn't say what the full-input baseline did with inputs that didn't fit. On LongBench v2, with natural documents, the change was -0.4 points for Opus and +1.8 for GPT (Tab. 11).

Single-action compaction held up too: Opus 4.5 resolved 70.2% of SWE-bench Verified against 70.0%, and GPT 5.6 Sol 82.4% against 84.4%, with a median largest context of 7,000 to 9,000 tokens (Tab. 2). From this the authors propose "semantic state space models," models post-trained to carry a plain-language state between short contexts, the way a state-space model like Mamba carries a fixed-size hidden state (§5.1). Open-weight models were less robust: Qwen 3 Coder Next fell from 53.0% to 3.6% at 16K / 12K (App. D).

## Compaction you train, and compaction that keeps the cache

AutoCompact (Zhang et al., with authors at Singapore Management University, Nanyang Technological University and Harvard, arXiv 2610.02163v1, October 1, 2026) gives a coding agent a `compact()` action and trains it to choose when to call it. A judge model, GPT-5.5-Codex, watched the untrained model on 379 tasks and corrected bad compaction decisions, summaries and the first actions after them before they ran; 1,052 corrected trajectories went into fine-tuning, followed by reinforcement learning rewarded only by task success. On Qwen3-Coder-30B-A3B-Instruct, SWE-bench Verified rose from 30.4% to 39.6% and SWE-PolyBench Verified from 19.5% to 24.5%, averaged over three runs (Tab. 1). Most of the gain came from the reinforcement-learning stage (fine-tuning alone gave 32.2%), and compacting whenever 16K tokens filled up scored 28.8%, below the untrained model. The same trained model with its `compact()` calls ignored did worse at every budget, by 19.9 points at $0.10 per task and 1.9 points at $4.00 (§3.3).

Cache Engineering (Fu et al., Tsinghua University and the Chinese University of Hong Kong, arXiv 2610.28577v1, October 20, 2026) attacks the cost side. Summarizing or trimming history changes the prompt's prefix, so the cache misses and the server recomputes everything after the edit: with GPT-OSS-120B on 100 BrowseComp-Plus research tasks, keeping only the latest 12 tool results cost 1.85 times as much as keeping everything (§3.2). Their alternative leaves the text alone and edits the KV cache: `drop` hides chosen entries from attention, and `repos` shifts the rest's position encodings so the model never runs past its position limit. A policy that keeps every reasoning step but only the last 12 tool results scored 1.7 points higher on average across three open models and four benchmarks, and cost 27.7% less than summarizing at 96,000 tokens (192,000 for one model) as common harnesses do (Tab. 1). Costs are "API-equivalent," from published token prices. The code is public under Apache-2.0 ([thu-nics/AKV](https://github.com/thu-nics/AKV)), but it needs a server you run yourself.

## Designed memory against plain search

MemoryTax (Peng, arXiv 2610.29823v1, October 21, 2026) tests memory systems such as Mem0 and Zep, which extract facts before any question arrives, against coding agents that search the raw history with their own tools. On one LoCoMo conversation (419 turns, 152 questions) with Claude Opus 5.5, full context scored 95% for $17.84 per run; the Pi coding agent searching the raw history scored 99% for $6.95; Mem0's build step alone cost $25.88 (§3, §5). A strong model reading a store written by a weak one couldn't recover what was left out: on Zep's GPT-4o-mini graph, Claude Opus 5.5 scored 45%; on its own graph, 87% (§4). The author lists the limits: one conversation, one run per cell, a GPT-4o-mini judge, and photo captions only the agents could read. Without photo evidence, Pi and full context differ by one answer in 88.

## What the evidence shows

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Short windows decode faster on the same GPUs | 3.6x, 5.6x, 7x tokens/s at 16K vs 256K | 2611.05306 §2.5, Fig. 4 | Three open models, vLLM, H100; throughput at peak load, not one user's latency |
| Compaction barely moves agent accuracy | -3.7 to +5.6 points (Opus 4.5), -3.3 to +4.4 (GPT 5.6 Sol) | §3, Fig. 5, Tab. 3 to 8 | One run per setting, no intervals; gaps of a few points on a few hundred tasks |
| Compaction saves 2.2x to 8.8x | Estimated optimized retail cost | §3, App. B | A hypothetical price model; at list prices GPT 5.6 Sol cost more on SWE-bench Verified |
| Selective reading beats pasting long documents | RULER 62.5% to 95.7% (Opus), NIAH to 100% | Tab. 14, Tab. 15 | Inputs up to 500K tokens exceed Opus 4.5's 200K window; baseline handling not described |
| One action per context is enough | SWE-bench Verified 70.2% vs 70.0% (Opus) | Tab. 2 | Two benchmarks, two models; GPT 5.6 Sol lost 2.0 and 3.3 points |
| Trained compaction beats triggered compaction | 39.6% vs 30.4% base, 28.8% fixed at 16K | 2610.02163 Tab. 1 | One 30B model; mean of three runs, no intervals; no code found |
| Dropping KV entries beats summarizing | +1.7 points, -27.7% cost | 2610.28577 Tab. 1 | Self-hosted open models only; API-equivalent costs |
| A strong model needs no memory system | Pi 99% at $6.95 vs full context 95% at $17.84 | 2610.29823 §5 | One conversation, one run per cell; photo captions favor the agents |

## Try it small

NVIDIA's benchmarks are tasks an agent finishes. A chat assistant must still have early details, changed values and one-time rules right a hundred turns later.

### The setup

The AI writing agent that produced this article wrote a generator of scripted work sessions, and ran and graded every session with scripts, with no human review. Each session is 96 user turns, about 850 tokens each, about a fictional scanner pilot for a fictional client: stand-ups, overnight logs, forwarded client mail, metrics, minutes and design debates. Hidden in that filler, each session plants:

- 3 stable facts, such as the client contact and a security review date
- 3 values that change: the launch date moves once, the hardware budget twice, and a third value once, followed by a proposal that is rejected
- 3 exact identifiers (purchase order numbers, hostnames, feature flags, branches, booking references), each with two near-miss distractors, such as the same PO number with two digits swapped
- 2 asides the user doesn't flag ("Unrelated, but the courier who brought the test devices was 40 minutes late; the delivery note number was DN-21474.")
- 2 standing rules: end every reply with "Signed: <project> desk" (changed at turns 48 to 56 to "Signed: <project> ops"), and write every date as YYYY-MM-DD

Claude Haiku 5.5 (`claude-haiku-5-5`, thinking disabled, default effort, prompt caching on) replies to every turn live, so its own replies join the history. After turn 96, 11 questions are each forked from the same end state. A script grades the reply's ANSWER line (dates parsed, numbers compared, identifiers matched exactly); a reply follows the sign-off rule only if its last line is the current sign-off, and the date rule only if every date in it is YYYY-MM-DD.

| Arm | What the model sees on each turn |
|---|---|
| Full history | Everything, cached |
| Recent turns | The last 12 to 24 turns, trimmed 12 at a time so the cache survives between trims |
| Plain summary | Every 20 turns the model "summarize[s] our conversation so far"; then that summary plus the last 6 turns |
| Structured brief | Same schedule, with a handoff prompt modeled on NVIDIA's: rules word for word, current values, exact identifiers, open items, "leave out routine logs" |
| Brief, 8K room | The same, with 8,000 output tokens for the brief instead of 4,000 |
| Brief + notes | The brief plus a `set_note` tool: 30 keys of up to 200 characters, shown again after every compaction |

Fifteen sessions ran per arm. Two notes-arm sessions were stopped when this part's API budget ran out, so comparisons use the 13 sessions every arm finished, 143 questions per arm, with 95% bootstrap intervals over sessions and differences paired by session.

### The results

![A chart with six rows and four panels. Full history, cached: 100% of facts, values and identifiers, 100% of unflagged asides, 71% of replies with the current sign-off, 0.062 dollars per session. Last 12 to 24 turns: 12%, 0%, 0%, 0.036 dollars. Plain summary every 20 turns: 98%, 73%, 84%, 0.041 dollars. Structured brief every 20 turns: 96%, 27%, 78%, 0.043 dollars. The same brief with room for 8,000 tokens: 99%, 46%, 62%, 0.047 dollars. Brief plus notes file: 97%, 23%, 96%, 0.12 dollars with a wide interval from about 0.07 to 0.18.](/diagrams/n10-results.svg "Claude Haiku 5.5 on 13 scripted 96-turn sessions per row, 11 late questions each, graded by a script. Lines are 95% bootstrap intervals over sessions.")

| Arm | Facts, values, IDs (117) | Unflagged asides (26) | Dates in YYYY-MM-DD (26) | Peak tokens read | Cost per session |
|---|---|---|---|---|---|
| Full history | 117 (100%) | 26 (100%) | 20 (77%) | 81,068 | $0.062 ($0.060-0.064) |
| Recent turns | 14 (12%) | 0 | none given | 22,005 | $0.036 ($0.035-0.038) |
| Plain summary | 115 (98%) | 19 (73%) | 26 (100%) | 26,242 | $0.041 ($0.039-0.044) |
| Structured brief | 112 (96%) | 7 (27%) | 25 (96%) | 26,816 | $0.043 ($0.042-0.046) |
| Brief, 8K room | 116 (99%) | 12 (46%) | 26 (100%) | 28,114 | $0.047 ($0.044-0.050) |
| Brief + notes | 113 (97%) | 6 (23%) | 25 of 25 | 50,121 | $0.120 ($0.073-0.176) |

"Peak tokens read" is each session's largest request, averaged. Thirteen of the recent-turns arm's 14 right answers named the client contact, who signs some forwarded mail.

Full history answered everything. Compaction kept almost all that the user had marked as a decision or identifier: the paired loss against full history was 0.9 points (95% interval 0 to 2.6) for the 8K brief and 4.3 (0 to 11.1) for the 4K brief, and changed values came through the four compacted arms with one stale answer in 156.

Compaction lost the asides. The plain summary kept 73% of them; the structured brief, told to "leave out routine logs, metrics and chatter," kept 27%, a paired loss of 73 points (54 to 88). A typical brief-arm reply: "Nothing in the Meridian project notes mentions a birthday cake or Soren Achterberg bringing one in, so I can't say what flavor it was." A brief written for the work ahead suits a task with a known goal, but in a conversation nobody knows which aside will matter.

Room for the brief mattered too. The sessions repeat "queue or cache?" design debates dozens of times and the prompt asks for the current value of every decision, so Haiku listed them all: 23 of 52 briefs hit the 4,000-token cap, 5 before reaching the identifiers section. With 8,000 tokens, 1 of 52 did, and exact identifiers rose from 34 of 39 to 38 of 39. NVIDIA's setup has the same limit: at 16K / 12K, the brief must fit in the 4,000 tokens between threshold and limit.

Rules held better after compaction. Full history used the required date format in 20 of 26 date answers ("booked for 18 May 2027"); every compacted arm, whose summaries restate the rule, scored 96% to 100%, a paired gain of about 20 points (intervals start near 4). The sign-off was erratic in every arm (62% to 84%) except the notes arm, which saved it as a note and used it in 96% of replies.

### What the notes tool did

The notes file was meant to keep exact values safe, but it hit its 30-key limit by the first compaction in 12 of 13 sessions, and by a keyword screen about three quarters of the entries (276 of 360) were stand-ups, minutes, logs, metrics, client mail or design debates, despite the instruction "Do not save routine logs, metrics or chatter." In 7 sessions the model then mostly stopped saving. In 5 others, and both unfinished sessions, it kept saving on 63 to 95 turns, and six of those seven deleted 69 to 200 entries each to make room:

```text
The route planner discussion didn't save because the file is full. I'll clear one more superseded entry and retry it.
```

Those five finished sessions took 187 to 307 model calls instead of 111; in one, 19 calls passed 100,000 tokens and paid Haiku's higher rate. Notes-arm sessions cost $0.042 to $0.357 (median $0.059); the two stopped ones had cost $0.38 and $0.23. One session never saved a note.

### What caching does to the cost argument

Full history read 4.8 million input tokens per session, 2.7 times the plain summary's, but 98% came from the cache, so it cost 1.5 times as much. Priced with no caching, the sessions would have cost $0.48 and $0.19. This short calculation reproduces the effect, and shows what crossing Haiku 5.5's 100,000-token line does:

```python
# Input cost of re-sending a growing chat history on Claude Haiku 5.5 ($ per million tokens)
IN, WRITE, READ = 0.10, 0.125, 0.01   # base input, 5-minute cache write, cache read
LONG = 5                              # all prices x5 once a prompt passes 100,000 tokens
TURN, TURNS = 900, 96                 # tokens added per turn, turns per session

def session_cost(cached, scale=1):
    total = 0.0
    for t in range(1, TURNS + 1):
        prompt = t * TURN * scale
        new = TURN * scale
        price = (prompt - new) * READ + new * WRITE if cached else prompt * IN
        total += price * (LONG if prompt > 100_000 else 1) / 1e6
    return total

for scale in (1, 2, 4):
    size = TURNS * TURN * scale // 1000
    print(f"{size}K-token session: ${session_cost(False, scale):.3f} uncached, "
          f"${session_cost(True, scale):.3f} cached")
```

```text
86K-token session: $0.419 uncached, $0.052 cached
172K-token session: $3.082 uncached, $0.362 cached
345K-token session: $7.836 uncached, $0.938 cached
```

At this test's size, caching does most of what compaction would do for the bill. Double the session and the cached cost rises sevenfold, because the second half pays five times the price; past that line, compaction pays for itself on Haiku 5.5.

![A line chart of tokens read per turn over 96 turns of one session. Full history rises steadily from about 300 tokens to 83,000. The brief arm rises to about 25,000, drops to about 10,000 after each compaction at turns 20, 40, 60 and 80, and ends near 23,000. The recent-turns arm saw-tooths between about 11,000 and 23,000. The brief plus notes arm climbs much faster, above full history, with compaction calls at 53,000, 112,000, 103,000 and 58,000 tokens, the middle two above a dashed line at 100,000 marking Haiku 5.5's higher price.](/diagrams/n10-context-growth.svg "Tokens read per turn in session seed 0, one of the sessions where the notes arm kept rewriting a full notes file (Claude Haiku 5.5, from each reply's usage fields).")

### What this does and doesn't say

All runs used 11,685 billed API calls and cost $5.95 by the ledger, $0.37 of it for two pilot runs that set the notes cap and the date grading (the pilot's uncapped notes file reached 281 keys and $0.17 in one session). Up to 15 runs went at a time.

This is one small model on one synthetic task family, at about 81,000 tokens, a length where Haiku 5.5 still recalls planted facts perfectly. The sessions are scripted, the asides exist to be asked about, and the filler is more repetitive than real work. It says nothing about SWE-bench. In this conversational case, compaction kept what the user labeled important, lost much of what the user didn't, and with prompt caching saved about a third at this length.

## What isn't shown yet

- Repeat runs. None of NVIDIA's results has a second run or a confidence interval.
- Real prices. The largest savings use a price scale no provider charges. Short contexts do cost less to serve (Fig. 4); whether that reaches customers is a business decision.
- Fair long-input baselines. Several needle-style tests give the full-input baseline inputs longer than the model's window.
- Code. As of v1, neither the NVIDIA report nor AutoCompact links code; Cache Engineering's AKV is public under Apache-2.0, and MemoryTax names its agent versions but releases no harness.
- Conversations. NVIDIA's long-horizon benchmarks are tasks scored by a final test; none checks whether a user's early instruction still holds a hundred turns later.
- Interest. NVIDIA sells the GPUs whose throughput Figure 1 prices and runs a project on "local frontier intelligence" that short contexts help. The models it tested belong to other companies, so no lab is scoring its own model.
- Independent replication of any of the four papers.

## In the real world

- Anthropic's API offers compaction as a beta: the server summarizes when input reaches a trigger, 150,000 tokens by default and at least 50,000, and a custom `instructions` prompt "completely replaces the default prompt" ([compaction at a token threshold](https://platform.claude.com/docs/en/build-with-claude/compaction-threshold)). The overview says compaction keeps the active context small "because response quality degrades as a conversation grows" ([compaction](https://platform.claude.com/docs/en/build-with-claude/compaction)). Vendor documentation, not measured here.
- AutoCompact's authors note that Codex and Claude Code "compact the context automatically when it approaches the window limit," the length-triggered design their paper argues against (§5).
- Chroma's "Context Rot" report tested 18 models and found that "model performance consistently degrades with increasing input length"; on LongMemEval, prompts with only the relevant ~300 tokens beat the full ~113,000-token history for every model ([Hong et al., July 2025](https://www.trychroma.com/research/context-rot)).
- NoLiMa removed word overlap between needle and question: at 32K tokens, 11 of 13 models fell below half their short-context score ([Modarressi et al., arXiv 2502.05167v3](https://arxiv.org/abs/2502.05167)).

## Common misconceptions

- **"A 1M-token window means the model uses 1M tokens well."** Accepting a context and using it are different; accuracy falls with length well before the limit.
- **"Compaction is just summarization."** NVIDIA's best compactions were briefs for the work ahead, and AutoCompact found that when to compact mattered as much as what was written.
- **"Compaction always saves money."** At list prices GPT 5.6 Sol cost more with compaction on SWE-bench Verified. In this part's test, with caching on, compaction saved 25% to 34%, and a notes tool that kept rewriting itself cost more.
- **"Long-input tasks need long context."** Reading files with `grep` and `sed` matched or beat pasting whole documents on NVIDIA's benchmarks, because answers usually depend on a small part.
- **"Memory systems make agents remember better."** On one LoCoMo conversation, a strong model searching raw history beat Mem0 and Zep.

## Key takeaways

- Long context costs real compute: on the same H100s, a 16K window served 3.6 to 7 times the output of a 256K one. Most APIs hide this behind a flat price; Haiku 5.5 charges five times more past 100,000 tokens.
- NVIDIA's frontier models kept their accuracy on agent benchmarks with contexts held to 16K to 48K tokens. Each result is one run, and the big savings use a hypothetical price model.
- A good compaction is a brief of current state, exact values and the user's rules, with room to finish, and when to compact can be learned.
- Rewriting history breaks the prompt cache; dropping KV entries instead keeps the cache, if you run your own server.
- On a 96-turn Haiku 5.5 chat, compaction kept nearly every flagged fact but lost most passing details, and saved about a third once caching was on.

## What's next

Compaction is one way an agent manages its own working state without new weights. Part 11 looks at agents that go further and rewrite their own prompts, tools and harness code to get better at a task, and at how easily that turns into overfitting or gaming the benchmark.

## Further reading

- [You don't need long context (Belcak et al., NVIDIA, arXiv 2611.05306v1, 2026)](https://arxiv.org/abs/2611.05306): the report; regimes in §2.4, cost model in App. B, per-benchmark tables in App. C and F, compaction prompts in App. G.
- [AutoCompact: Learning When to Compact Context in Long-Horizon Coding Agents (Zhang et al., arXiv 2610.02163v1, 2026)](https://arxiv.org/abs/2610.02163): judge-corrected fine-tuning and RL for compaction decisions.
- [Cache Engineering for Agents (Fu et al., arXiv 2610.28577v1, 2026)](https://arxiv.org/abs/2610.28577) and its code, [thu-nics/AKV](https://github.com/thu-nics/AKV) (Apache-2.0): KV-level drop and reposition with a serving engine.
- [MemoryTax: The Bitter Lesson of Agent Memory (Peng, arXiv 2610.29823v1, 2026)](https://arxiv.org/abs/2610.29823): memory systems against coding agents on one LoCoMo conversation, with costs.
- [Compaction overview (Claude API docs)](https://platform.claude.com/docs/en/build-with-claude/compaction) and [Compaction at a token threshold](https://platform.claude.com/docs/en/build-with-claude/compaction-threshold): server-side compaction, triggers and custom instructions.
- [Pricing (Claude API docs)](https://platform.claude.com/docs/en/about-claude/pricing): cache multipliers and Haiku 5.5's prices over 100,000 tokens.
- [NoLiMa: Long-Context Evaluation Beyond Literal Matching (Modarressi et al., arXiv 2502.05167v3, 2025)](https://arxiv.org/abs/2502.05167): long-context retrieval without word overlap.
- [Context Rot: How Increasing Input Tokens Impacts LLM Performance (Hong, Troynikov and Huber, Chroma, 2025)](https://www.trychroma.com/research/context-rot): 18 models, accuracy against input length.
- [Effective context engineering for AI agents (Anthropic, 2025)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents): compaction, note-taking and just-in-time retrieval in practice.
