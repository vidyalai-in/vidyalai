---
title: "Hundreds of Agents, One Git Repo: What GitSwarm Shows"
description: "GitSwarm runs hundreds of agent episodes on one shared Git repository. What it solved, what the 30/30 means, and a test of Haiku teams merging code."
slug: "gitswarm-agent-swarms"
category: "ai-frontiers"
tags: ["agents", "evals", "cost", "latency", "architecture"]
series: "ai-frontiers"
seriesOrder: 6
pubDate: 2026-11-13
---

## TL;DR

GitSwarm, from Meta Superintelligence Labs with co-authors at Mila, Columbia, Carnegie Mellon and Princeton (arXiv 2610.04862v1, October 4, 2026), runs many short-lived copies of one model against a single shared Git repository. Each worker reads what earlier workers committed, then adds one commit, votes for a candidate or steps aside; nobody assigns roles. "Hundreds of agents" means hundreds of episodes per task, at most five running at once on the benchmarks. With GPT-5.5 workers it solved all 30 IMOProofBench-Advanced problems in one run, as scored by an LLM judge, but the paper notes that best-of-N sampling with a perfect checker also reaches 30/30 with fewer tokens. On 50 ProgramBench tasks it reports 79.4% against 65.1% for one Codex agent told to keep working.

This part's own test puts Claude Haiku 5.5 agents on 10 small Python packages with five independent modules each and a real Git remote to merge into. Splitting one agent's 24 turns across four agents finished 1 of 20 packages. With 12 turns each, self-organized teams finished all 20 but barely sooner than one agent, because nearly every agent wrote the whole package; assigning the modules made `main` final 26% sooner at twice the cost.

## Why it matters

On ProgramBench, where an agent must rebuild a real program such as `jq` or `ripgrep` from its documentation, a single GPT-5.5 Codex agent prompted again and again to "keep working" stayed between 63.1% and 65.1% of hidden tests. Five hundred charged GPT-5.5 Codex worker episodes, never more than five running at once, all committing to one Git repository, reached 79.4% (§3.2).

Most ways of spending more inference compute throw work away: best-of-N sampling keeps one of N attempts, and a reasoning trace vanishes when the episode ends. The authors call their alternative compounding inference, "organizing inference-time computation so that intermediate work persists and can be inspected, extended, combined, or challenged by subsequent computation," and use the tool programmers already share work with: Git.

That raises the question [Agentic AI Part 7](/blog/multi-agent-systems/) asked about orchestrators and workers, at a larger scale: does parallel work add up, or collide? This part reads the paper and a related one closely, then tests Claude Haiku 5.5 agents that must merge their code into one `main` branch.

## The intuition

Picture a research group that works in shifts. Each person arrives, reads the lab notebook, picks something useful to do, writes one entry and leaves. A notice board shows who is in and what they are doing. At the end, everyone who has passed through votes for the best result in the notebook.

GitSwarm is that group, with the notebook as a Git repository and every person a fresh copy of the same language model.

The analogy breaks in three places. The "people" are identical, so the variety of a real group comes only from sampling and from what each one happens to read. They remember nothing between shifts; only the repository persists. And the votes come from the same model that wrote the candidates, so the vote cannot catch a blind spot they share.

## How GitSwarm works

The repository starts with one commit holding the task. Every accepted contribution is an atomic commit (a single, all-or-nothing change) with one Git parent, the state the worker started from. The key addition is a mandatory `informed_by=` field listing any other commits the work drew on, including ones on other branches, so a worker can build on one branch and cite discoveries from three others without merging anything (§2.2). The authors note these links are "declared by workers, not independently established as causal influence." The three properties they want from the repository are persistence, branchability and attribution (§2.1).

![A flowchart. A harness keeps up to C workers running at once, five on the benchmarks. Each new worker gets its own Git worktree of the shared repository, runs the same model and has no assigned role. It reads commits, a dashboard and its peers' activity logs, then ends its episode in one of three ways: contribute one checked commit with a parent and informed_by sources, which adds a node to the repository's graph; nominate an existing candidate, which is one vote; or abstain, which is not charged to the budget and triggers a replacement worker. After B charged episodes, the candidate with the most votes wins.](/diagrams/n06-gitswarm-loop.svg "The GitSwarm worker protocol, as described in §2.3 to §2.5 of the paper.")

A run has a budget of B charged episodes and a concurrency limit C. Each worker gets its own Git worktree (a separate checkout of the same repository) and ends in one of three ways (§2.3):

| Ending | What it does | Charged to B? |
|---|---|---|
| Contribute | Publishes one commit that passes the harness's format checks (not a correctness check) | Yes |
| Nominate | Records a vote for an existing candidate, with a rationale | Yes |
| Abstain | Stops because the work is already done or under way | No, but its tokens are still spent |

Two tools stand in for a team's chat: `gs_dashboard` shows the budget, the workers in flight and the vote tally, "noting that votes are not evidence of correctness," and `gs_inflight` lets a worker announce its scope before editing (§2.4).

### What "hundreds of agents" means

The headline number counts episodes. ProgramBench runs used budgets of 100, 200, 300 and 500 worker episodes and proof runs 20 to 160, but "we always use a worker concurrency of 5" on these problem-solving tasks (§3.1). The architecture research runs used 12 to 20 concurrent workers for 24 to 72 hours.

Coordination still costs something. About one ProgramBench worker in six abstained because equivalent work already existed; in 407 of 419 matched cases the duplicate landed after the worker started, so it had already edited, built and tested (Appendix G.4). Abstainers used 6% to 7% of all tokens. Reading stayed bounded: late in a 100-episode run about 72 candidates existed and each worker opened about six (Appendix G.5).

## The results, read carefully

### IMOProofBench-Advanced: what the 30/30 is

IMOProofBench-Advanced comes from IMO-Bench, built by Google DeepMind researchers (Luong et al., EMNLP 2025, arXiv 2511.01846). It has 30 proof problems at International Mathematical Olympiad level: 18 new problems written by IMO medalists, 6 "robustified" from IMO 2024 and 6 taken directly from USAMO 2025 (IMO-Bench §3.1). Twelve of the 30 come from public competitions, and all 30 have been public since November 2025.

In GitSwarm the selected proof is scored by "an LLM judge" on the benchmark's 0, 1, 6, 7 scale, and a problem counts as solved only at 7 (Appendix B.1, H.3). The paper does not name the judge model. IMO-Bench's own ProofAutoGrader, built on Gemini 2.5 Pro, correlated with human experts at 0.93 (Pearson) on the advanced set, but on averages per model, not proof by proof.

With GPT-5.5 workers at high reasoning effort, GitSwarm solved 28 of 30 problems at a budget of 20 episodes and all 30 at budgets of 40 and 80 (§3.2). With Gemini 3.1 Pro workers the mean rose from 23.3 at 20 episodes to 29.0 at 160, with a dip at 80; a single mini-SWE-agent baseline reached at most 23, and a continued bash agent 26.5 with a similar number of input tokens.

The paper then adds: "Best-of-N baselines (with oracle verifier) also reach the benchmark ceiling at lower token consumptions, so saturating this benchmark does not establish a unique advantage for GitSwarm" (§3.2). An oracle verifier always knows which attempt is right, which no deployment has, so that baseline is an upper bound. The limitations add that the perfect score "is a single run" (§4).

The paper is also inconsistent about which harness produced it: the abstract says "using GPT-5.5," the introduction "Codex (GPT-5.5-High) workers," and Figure 17 "base (tool-calling) GPT-5.5-high workers." Its "slightly under one million output tokens" does not say whether that is per problem or per run.

### ProgramBench and the research tasks

ProgramBench (Yang et al., 2026) gives the agent a program's documentation and an execute-only reference binary; the score is the share of hidden cases where the rebuilt program behaves the same (Appendix B.1). The paper uses a fixed subset of 50 of its 200 tasks, mostly Rust, Go and C, from `cmatrix` to FFmpeg and SQLite. Codex workers rose from 73.1% at 100 episodes to 79.4% at 500, GPT-5.5 workers at default effort from 64.6% to 71.2% at 300, and the forced Codex agent stayed between 63.1% and 65.1% (§3.2). Gains shrank at larger budgets while input tokens grew.

Do the episodes build on each other? On ProgramBench, later workers built on 94.7% of published contributions, and the winning program's ancestry (everything it descends from through parents or `informed_by=` links) covered 81.6% to 92.6% of the contribution graph. On proofs it covered only 21.3% to 33.0%: the selected proof usually appeared early, and later workers mostly checked and voted (§3.4, §3.5).

In three architecture-research tasks on shared GPU nodes, a 12-worker swarm improving a Residual Matrix Transformer reached held-out losses of 2.890 and 2.894 against the reference's 3.147 at the same 1.3 billion training tokens, while single-agent baselines gained mostly by training longer (§3.3, Appendix E). In another, an idea rejected after a 128-example check was later confirmed on 512 examples; the small check had misranked five of twelve model pairs.

### The ablations that exist

Table 13 compares design choices on nine development tasks with three seeds each. Asynchronous workers scored 62.06% ± 2.44 in 38.0 minutes, synchronized waves of five 63.11% ± 0.58 in 49.3 minutes. A central selector scored 64.40% ± 1.49, higher than the default vote; a central aggregator 58.19% ± 4.53. The authors say these runs "do not establish statistical equivalence or isolate the benefits of persistent memory." No benchmark run removes the shared repository, the `informed_by=` links or concurrency (three synthetic tests in Appendix C probe them on toy tasks), and §4 says comparisons "with matched total compute and wall-clock budgets" are still needed.

## Learning to coordinate instead of prompting it

GitSwarm's workers coordinate only through what their prompt and tools suggest. Earlier multi-agent software systems hard-wired the organization: ChatDev (arXiv 2307.07924) runs design, coding and testing agents through a fixed "chat chain," and MetaGPT (arXiv 2308.00352) turns standard operating procedures into an "assembly line" of roles. The other common design is one agent with good tools, as in SWE-agent (arXiv 2405.15793).

s3, "Simple Scaling of Swarms via Cooperative Multi-agent RL" (Jha et al., arXiv 2611.08615v1, November 5, 2026), asks whether agents can learn the organization. Every agent is a copy of one small model (Qwen3-0.6B or Qwen3-1.7B) that can message teammates or read messages at will. Training gives the whole team one reward, 1 if any agent answers correctly, minus a small charge for tokens used, and compares teams on the same problem, a group-relative scheme like GRPO with the team as the unit (§3.2, §3.3).

The results come from two synthetic tasks. In information aggregation, where each agent holds one private number and the team must report all of them sorted, four-agent s3 teams succeeded 93% of the time, against 35% for a team trained to imitate successful teams and 13% for one where each agent was rewarded only for its own answer (§5.1). Under individual rewards agents learned to wait for others to share first. At eight agents, twice the training size, s3 led the imitation control by 52.6 points (Table 9); the abstract calls this "over 25×" more problems solved, §5.3 "more than twenty times."

In decentralized exploration, a maze any agent could solve alone, removing messages cut four-agent success by 19 points. Against N independently trained agents (best-of-N), the gain was 9.4 points at four agents, not significant after a multiple-comparison correction, 7.3 points at six, significant, and nothing from 8 agents up (Table 8). The authors list the limits: "two tasks, small models, and one training run per condition."

## What the evidence shows

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| IMOProofBench-Advanced solved | 30 of 30, GPT-5.5 workers at 40 and 80 episodes; 28 at 20 | Abstract; §3.2 | One run; scored by an unnamed LLM judge; best-of-N with an oracle checker also reaches 30 with fewer tokens |
| Gemini 3.1 Pro on the same benchmark | 23.3 (20 episodes) to 29.0 (160) | §3.2; Fig. 17 | Not monotonic; mean of three judge passes; run settings differ across budgets (App. B.4) |
| ProgramBench mean score | 79.4% with 500 Codex episodes vs 65.1% for one forced Codex agent | Abstract; §3.2; Fig. 3 | 50 of 200 tasks; "comparable" rather than matched compute |
| "Hundreds of agents" | 100 to 500 episodes per task, at most 5 at once | §3.1 | Episodes, not simultaneous agents |
| Work is reused | 94.7% of contributions built on; winner's ancestry 81.6% to 92.6% | §3.4; Fig. 7 | Links are declared by the workers; proofs reach only 21.3% to 33.0% |
| Duplicate work avoided | About 1 worker in 6 abstains on ProgramBench | App. G.4; Fig. 25 | Abstainers still used 6% to 7% of tokens |
| Asynchronous vs waves | 62.06% in 38.0 min vs 63.11% in 49.3 min | §3.5; Tab. 13 | 9 development tasks, 3 seeds; no equivalence test |
| Vote vs central selector | 62.06% vs 64.40% | Tab. 13 | The default readout scored lower |
| RMT research | Held-out loss 2.890 and 2.894 vs 3.147 | §3.3; App. E.2 | Baselines trained on more tokens; one run per setup |
| s3 information aggregation | 93% vs 35% (imitation) and 13% (individual reward), 4 agents | s3 §5.1; Tab. 7 | Synthetic task, Qwen3-0.6B, one training run per condition |
| s3 vs best-of-N in a maze | +9.4 points at 4 agents, +7.3 at 6 | s3 Tab. 8, Tab. 9 | The 4-agent gain is not significant after correction; none at 8 or more |

## Try it small

[Part 1](/blog/ai-agents-beat-minecraft/) found that one Haiku agent beat a team of four in a crafting game whose steps had to happen in order, and noted that the task had little separable work. This test gives teams a friendlier case: work that splits cleanly, agents running truly in parallel, timed by the clock, and a real Git repository every change must reach.

### The setup

The AI writing agent that produced this article wrote 10 small Python packages for it (dates, ciphers, geometry, CSV, money and so on) and ran and analyzed every test below, with no human review. Each package has 5 independent modules, given as stubs whose docstrings are the specification, with a few `>>>` examples the agents can run. A hidden suite of 29 to 42 cases per package (356 in all, see [Measuring LLMs Part 8](/blog/code-math-benchmarks/) on what such suites miss) grades the result; a reference implementation, also written by the AI writing agent, passes all 356 and the stubs pass none.

Each run starts a bare Git repository as the "origin." Every agent gets its own clone, and every command runs in a bubblewrap sandbox with no network ([Agentic AI Part 13](/blog/agent-sandboxing/)). Only `origin/main` is graded. One file is shared by design: `__init__.py` must re-export every module's names, and two agents adding a line each is enough for a conflict:

```bash
git init -q --bare -b main origin.git
git clone -q origin.git a 2>/dev/null && cd a
echo '"""Re-export every public name here."""' > __init__.py
git add . && git commit -qm stub && git push -q origin main && cd ..
git clone -q origin.git b
cd a && echo "from .slug import slugify, unslug" >> __init__.py
git commit -qam "slug exports" && git push -q origin main && cd ..
cd b && echo "from .wrap import wrap" >> __init__.py
git commit -qam "wrap exports"
git push -q origin main 2>/dev/null || echo "push rejected: pull first"
git pull -q --no-rebase origin main; cat __init__.py
```

```text
push rejected: pull first
Auto-merging __init__.py
CONFLICT (content): Merge conflict in __init__.py
Automatic merge failed; fix conflicts and then commit the result.
"""Re-export every public name here."""
<<<<<<< HEAD
from .wrap import wrap
=======
from .slug import slugify, unslug
>>>>>>> c3fa51503c610b788e62837d182beb8cf092ddc8
```

Every agent is `claude-haiku-5-5` with thinking disabled, effort `medium`, prompt caching and three tools: `bash`, `write_file` and `str_replace`. A turn is one model call with at most one tool call, and teammates run at the same time. A pilot showed that with room for 8,000 output tokens one agent writes all five modules in a single reply, leaving nothing to split, so the main runs cap each reply at 1,000 tokens (about one module) and tell the agents; a reply that hits the cap is cut off and its tool call is not run.

Teams are told "Nobody assigns roles or work: decide for yourselves who does what" and share a `NOTES.md`; one arm instead names each agent's modules. Every arm runs all 10 packages twice, paired with the single agent on the same package and repeat.

### The results

![A chart with three panels and six rows. One agent with 24 turns passed 100% of hidden tests, main was final after 23 seconds, cost 0.004 dollars per run. Four agents with 6 turns each passed 19% and finished 1 package in 20 runs; cost 0.009. Four self-organized agents with 12 turns each passed 100%, final after 21 seconds, 0.015 dollars. Four agents with assigned modules and 12 turns each passed 99%, final after 17 seconds, 0.008 dollars. Four agents with 24 turns each passed 100%, 24 seconds, 0.017 dollars. Eight agents with 12 turns each passed 100%, 24 seconds, 0.029 dollars.](/diagrams/n06-team-results.svg "Claude Haiku 5.5 teams on 10 Python packages, 20 runs per row: hidden tests passed on origin main, time until main reached its final score, and API cost per run.")

| Team (turns each) | Packages complete (95% CI) | Hidden tests passed | Seconds until main was final | Paired change vs one agent | Cost vs one agent | Modules written by 2+ agents, of 5 |
|---|---|---|---|---|---|---|
| 1 agent (24) | 20/20 (84-100%) | 100% | 23.4 (21.9-25.3) | - | 1x | 0 |
| 4 agents (6) | 1/20 (1-24%) | 19% (10-29%) | 1 run only | - | 2.4x | 1.0 |
| 4 agents (12) | 20/20 (84-100%) | 100% | 21.5 (20.4-22.6) | -2.0 s (-3.7 to -0.4) | 3.9x | 4.6 |
| 4 agents, assigned (12) | 19/20 (76-99%) | 99% | 17.3 (16.1-18.6) | -6.1 s (-8.2 to -4.4) | 2.0x | 0 |
| 4 agents (24) | 20/20 (84-100%) | 100% | 24.1 (22.8-25.3) | +0.7 s (-1.3 to 2.6) | 4.5x | 3.7 |
| 8 agents (12) | 20/20 (84-100%) | 100% | 23.9 (20.2-30.0) | +0.5 s (-3.3 to 7.0) | 7.9x | 4.9 |

Package counts carry 95% Wilson intervals; the other intervals are bootstraps over the 10 packages. "Seconds until main was final" is the time of the push that gave `main` its final score, read from the origin's reference log.

Splitting the same 24 turns four ways failed for the reason Part 1's teams did: fixed costs per agent. Each spent about two of its six turns reading and checking, and a third of all team turns (33%) were replies cut off at the output cap, often an agent trying to write several modules at once. "I have one turn left, which isn't enough to implement all five modules, test them, and push," one wrote, and stopped.

With 12 turns each the self-organized teams always finished, but barely sooner, because they did not divide the work. In one `datekit` run, within six seconds of the start, three agents wrote in `NOTES.md`: "agent3: implementing all 5 modules + `__init__.py` in one push," "agent2: implementing all modules + `__init__.py` in one pass," and "agent4: claimed ALL modules." On average 2.8 of the 4 agents wrote at least four of the five modules themselves. The first push won and the others hit conflicts; in 22 of 52 conflicts the agent dropped its own commit within a few turns (`git rebase --skip` or `git reset --hard origin/main`). No run left conflict markers on `main`.

Assigned teams wrote each module once, had their conflicts almost all in `__init__.py` (45 of 58 conflicted files) and usually resolved them by rewriting the file in full (41 of 49 conflicts). Theirs was the only team design that reached a final `main` clearly sooner than one agent, by 6.1 seconds (26%), at 2.0 times the cost. In its one miss, an agent spent its last turns inside a rebase conflict, and its finished `leap.py` never reached `main`.

More agents and more turns did not buy speed. Eight agents averaged 6.8 conflicts per run and cost 7.9 times as much; four agents with 24 turns each kept verifying and re-syncing until about 80 seconds into a run, long after `main` was final.

Where the turns went, as a mean per run (classified by a script from the commands; the final summary reply is left out):

| Turns per run | Writing module code | `__init__.py` | Git sync and merges | Reading and checks | Cut off |
|---|---|---|---|---|---|
| 1 agent (24) | 5.5 | 0.9 | 1.0 | 3.5 | 0.3 |
| 4 agents (6) | 3.5 | 0.3 | 1.5 | 7.8 | 7.9 |
| 4 agents (12) | 20.4 | 2.7 | 8.2 | 10.6 | 3.1 |
| 4 agents, assigned (12) | 5.0 | 8.1 | 7.7 | 5.8 | 0.3 |
| 8 agents (12) | 40.8 | 4.9 | 18.7 | 21.1 | 6.0 |

Without the output cap, the same comparison favored the single agent more. One agent finished each package in 6.1 calls on average, writing all five modules in one or two replies; a self-organized team of four reached its final `main` 2.1 seconds sooner (95% CI 1.2 to 3.1) at 5.3 times the cost, with 4.6 of 5 modules written more than once.

### What this does and doesn't say

All 160 runs (6,129 model calls, costed as in [Agentic AI Part 15](/blog/agent-cost-latency/)) cost $1.97; with pilots and runs stopped while fixing the harness, this part's ledger total is $2.12. Up to 10 runs went at a time with the arms interleaved, so they shared API conditions; turn latency includes a free token-count request.

On separable work, splitting helped only when the split was decided for the agents. Left to organize themselves through Git and a notes file, Haiku agents all reached for the whole job at once, and Git's first-push-wins rule turned the extra agents into duplicated effort and conflict handling.

That is not a test of GitSwarm. Its workers are frontier models with long episodes and a dashboard and activity logs built to prevent this duplication, and they build on one parent and cite others instead of merging. Its tasks, like rebuilding SQLite, are far larger. Here one agent finishes in about 12 turns, which leaves little room for parallel gains; Haiku 5.5 with thinking off is a small model; and the output cap is an artificial way to make a module cost a turn.

## What isn't shown yet

- Whether the repository is what helps. No benchmark run removes the shared history, the `informed_by=` links or the concurrency; the authors list these interventions as future work (§4).
- A matched single-agent budget. The forced baseline used a "comparable" budget, not an equal one, in tokens and wall-clock time.
- The proof score's robustness. It is one run, graded by an LLM judge the paper does not name, on 30 problems, 12 of them from public competitions, all of them public since November 2025, and best-of-N with an oracle reaches the same ceiling.
- Dollar costs. Tokens appear only in figures; no price or bill is given, unlike Part 1's Minecraft paper.
- Code. As of v1 the arXiv page and paper link no GitSwarm code or prompts beyond those printed in Appendix H; GPT-5.5, GPT-5.6-sol, GPT-6-Astra and Gemini 3.1 Pro are closed models.
- Independence. The models are other labs' products, but the harness, judge and baselines are the authors' own, and no one outside the author team has replicated the results.
- s3 at scale. Two synthetic tasks, models under 2 billion parameters and one training run per condition; the authors say more runs "may change some of our findings."

## In the real world

- Anthropic's Research feature uses a lead agent that spawns parallel subagents. In Anthropic's internal research eval, a Claude Opus 4 lead with Claude Sonnet 4 subagents beat a single Claude Opus 4 agent by 90.2%, and multi-agent runs used about 15 times the tokens of a chat. The same post warns that "most coding tasks involve fewer truly parallelizable tasks than research" ([Anthropic, June 2025](https://www.anthropic.com/engineering/multi-agent-research-system)). Vendor claims, not measured here.
- The same post found that token usage alone explained 80% of performance variance on BrowseComp: more agents usually means more tokens, and the tokens may be doing the work.
- [Agentic AI Part 8](/blog/coding-agents/) measured how much a coding agent's tools change its success rate; GitSwarm's dashboard and activity log are tools of that kind for teams, and its workers ran "in isolated Git worktrees and isolated environments with no internet access."

## Common misconceptions

- **"Hundreds of agents worked at the same time."** On the benchmarks at most five ran at once; the hundreds are episodes over the course of a run.
- **"GitSwarm beat the IMO benchmark."** It reached the ceiling of IMOProofBench-Advanced in one run, by an LLM judge's grading, and the paper says best-of-N with an oracle checker also reaches it with fewer tokens.
- **"The agents merge each other's branches."** They mostly don't need to: a worker builds on one parent and cites other branches through `informed_by=`, and a vote picks the final commit.
- **"More agents always means faster."** In this part's test a self-organized team of four reached a final `main` only 2 seconds sooner than one agent, at 3.9 times the cost, and eight agents were no faster at all. Assigned work was the clear speedup.
- **"Coordination needs a manager."** GitSwarm has none; in its small ablation a central selector did slightly better than voting and a central aggregator worse.

## Key takeaways

- GitSwarm uses a shared Git repository as the memory for many short agent episodes: each worker commits one piece of work, cites what it built on, votes or steps aside, and nobody assigns roles.
- "Hundreds of agents" means 100 to 500 episodes per task, at most five at once on the benchmarks. With GPT-5.5 they reached 79.4% on 50 ProgramBench tasks against 65.1% for one forced agent.
- The 30/30 on IMOProofBench-Advanced is one run, judged by an LLM, on a benchmark that best-of-N with a perfect checker also saturates with fewer tokens.
- The paper measures reuse but not its effect: 94.7% of contributions were built on, and no run removes the repository to show how much it adds.
- In this part's Haiku test, self-organized teams duplicated almost every module and finished about 2 seconds sooner than one agent at four times the cost; assigning modules made `main` final 26% sooner at twice the cost.

## What's next

GitSwarm's proof result leans on a judge and a saturated benchmark. Part 7 turns to mathematics where the problems are open and famous: the Erdős problems, what "solved by AI" has meant in 2026 case by case, and why a checker you can run, in Python or in Lean, changes how much to trust the claim.

## Further reading

- [GitSwarm: Decentralized Compounding Inference (Shah et al., Meta Superintelligence Labs and others, arXiv 2610.04862v1, 2026)](https://arxiv.org/abs/2610.04862): the paper; protocol in §2, benchmarks in §3.2, reuse in §3.4, limitations in §4, prompts in Appendix H.
- [s3: Simple Scaling of Swarms via Cooperative Multi-agent RL (Jha et al., arXiv 2611.08615v1, 2026)](https://arxiv.org/abs/2611.08615): agents trained with a team reward to decide when to share; results in §5 and Tables 7 to 9.
- [Towards Robust Mathematical Reasoning (Luong et al., arXiv 2511.01846v1, 2025)](https://arxiv.org/abs/2511.01846): IMO-Bench, the source of IMOProofBench-Advanced and of the ProofAutoGrader scale.
- [ChatDev: Communicative Agents for Software Development (Qian et al., arXiv 2307.07924v5, 2023)](https://arxiv.org/abs/2307.07924) and [MetaGPT (Hong et al., arXiv 2308.00352v7, 2023)](https://arxiv.org/abs/2308.00352): multi-agent software teams with fixed roles.
- [SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering (Yang et al., arXiv 2405.15793v3, 2024)](https://arxiv.org/abs/2405.15793): the single-agent design with purpose-built tools.
- [Why Do Multi-Agent LLM Systems Fail? (Cemri et al., arXiv 2503.13657v3, 2025)](https://arxiv.org/abs/2503.13657): a taxonomy of 14 failure modes from 1,600+ annotated traces.
- [How we built our multi-agent research system (Anthropic, 2025)](https://www.anthropic.com/engineering/multi-agent-research-system): a production orchestrator-worker system, its token costs and where it does not fit.
