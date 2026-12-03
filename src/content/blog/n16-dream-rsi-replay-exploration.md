---
title: "Dream-RSI: Replaying an Agent's Past Searches to Improve the Next"
description: "How Google's Dream-RSI scores search strategies on recorded runs, which of its numbers come from the dreaming, and a small test of what replay can't see."
slug: "dream-rsi-replay-exploration"
category: "ai-frontiers"
tags: ["agents", "evals", "benchmarks", "cost"]
series: "ai-frontiers"
seriesOrder: 16
pubDate: 2026-12-03
---

## TL;DR

Dream-RSI (Google, the University of Maryland, Google DeepMind and the University of Virginia; arXiv 2609.14858v2, October 2026) aims to improve the strategy that steers a coding agent through a long search. It records every attempt of a finished run as a tree, then scores new strategies by looking up what the recorded attempts returned, with no new agent calls. The authors report competitive results on 9 tasks with fewer calls in several of them, including up to 162 times fewer than an earlier system, SimpleTES. Most of that 162 is not from the dreaming: the paper's own fixed-strategy baseline already used 93 times fewer, and SimpleTES ran a different model. No repeated searches or intervals are reported. A small test here is not a replication: it uses random strategies, a numerical search in place of the AI agent, and no memory between rounds. In it, replay-picked strategies reached an easy target with 33 to 42 calls where the fixed strategy used 110. For a hard target they needed more calls than the fixed strategy in 76% of picks at a middle budget setting and in 52%, about a coin flip, at the highest.

## Why it matters

One extra search run would have cost over $100,000, so the authors skipped it. That is their estimate for a fixed-strategy comparison on harness optimization (rewriting the program around a language model, such as its tools and memory), the most expensive of their nine tasks (§4).

Systems in this family have a language model propose a program, run it, score it and try again, hundreds or thousands of times. [Part 7](/blog/ai-erdos-problems-math/) met one of them, AlphaEvolve. Something has to decide which attempt to continue, when to start over, how many to run in parallel and when to quit. That strategy is usually written by a person and left alone, because testing a different one means paying for another whole search.

Dream-RSI's proposal is to test it on searches already paid for. RSI stands for recursive self-improvement, and [Part 11](/blog/self-improving-agents/) looks at how loosely that label is used. Here the language model's weights never change, and neither does the agent. The only thing that gets better, if it works, is a small program that allocates attempts.

## The intuition

Picture a mining company that has drilled ten holes, each eleven meters deep, and logged what came up at every meter. A new foreman proposes a rule: abandon any hole after two dry meters and start the next one. Nobody needs to drill to see how that rule would have done on this site. You read the logbook, stop where the rule says stop, and count the meters and the gold.

The logbook is the recorded search, the holes are lines of attempts, and the foreman's rule is the exploration policy. You can try rule after rule in an afternoon.

The analogy breaks where the drilling stopped. The logbook says nothing about meter twelve, or about an eleventh hole. Agents add a second break: rock doesn't change with the order you drill in, but an agent that reads its earlier attempts may write something different when they happen in a different order.

## How the loop works

### The discovery tree

A round starts from an initial program. Each attempt is one call to a coding agent that writes a candidate, plus a fixed evaluator that scores it. An attempt either starts a new branch or continues the last attempt of an existing one, with that attempt's files and notes as its starting point (§3). So the tree is a set of chains hanging from one root: the only places to continue are the root and the tips.

The policy is a program that looks at the scores so far and picks a batch of places to continue. For the kernel and math tasks a round allows 10 parallel workers and at most 110 calls, arranged as 10 branches of 11 attempts (Tab. 3). The hand-designed starting policy uses all 110 in waves.

![Flowchart of one Dream-RSI round. The exploration policy, a small program, steers an online round of up to 110 agent calls. The new tree joins the replay worlds. In the dreaming step the policy is rewritten three times, each version replayed on every tree. The best of four, old policy included, steers the next round.](/diagrams/n16-dream-loop.svg "One round of Dream-RSI, drawn from §3 and Tab. 3 of the paper. The 110-call limit is the one used for the kernel and math tasks.")

The agent, its model and the evaluator stay the same in every box.

### Dreaming on the recorded tree

After a round, a coding agent reads how the current policy behaved on the recorded trees, rewrites its code, and has the new version replayed on all of them. In replay, choosing a branch reveals the next recorded attempt on it. When the record runs out, so does the branch. The best-scoring version steers the next round, whose tree joins the pool.

The paper says one run can yield "a large number" of evaluations (Fig. 2), and the project page speaks of "thousands of candidates." The experiments used far fewer. Table 3 sets `M = 4`: the current policy and three rewrites per dreaming phase. ConvDiv, one of the GPU kernel tasks, has nine rounds. They leave eight dreaming phases between them, which makes 24 new policies in the whole run. Replay is close to free; writing a policy still takes a model call.

### What the score rewards

The replay score (Eq. 1) runs each policy at five settings of a budget knob, ρ, from 0 to 1. Each setting gives a point: calls used, and best score found as a share of the tree's best. The score is the area under the best of those points, minus a small penalty for working serially. A toy version, without the penalty and with a made-up tree:

```python
tree = [[1, 2, 2, 2], [3, 3, 4, 9], [2, 1, 1, 3]]   # 3 branches, 4 recorded attempts each
total = sum(len(branch) for branch in tree)
top = max(max(branch) for branch in tree)

def replay(patience):
    """Walk the recorded branches, leaving each after `patience` attempts without a gain."""
    calls, best = 0, 0
    for branch in tree:
        high, flat = 0, 0
        for score in branch:                         # a lookup: nothing is re-run
            calls += 1
            flat = 0 if score > high else flat + 1
            high = max(high, score)
            if flat == patience:
                break
        best = max(best, high)
    return calls, best

points = []
for patience in (1, 2, 4):
    calls, best = replay(patience)
    points.append((calls, best / top))
    print(f"patience {patience}: {calls} calls, best {best}, area {best / top * (1 - calls / total):.3f}")

area, previous = 0, 0
for calls, quality in sorted(points):                # the sweep counts each gain once
    if quality > previous:
        area += (quality - previous) * (1 - calls / total)
        previous = quality
print(f"all three together: {area:.3f}")
```

```text
patience 1: 7 calls, best 3, area 0.139
patience 2: 11 calls, best 9, area 0.083
patience 4: 12 calls, best 9, area 0.000
all three together: 0.194
```

Patience 1 missed the 9 and still got the highest single area, because it stopped early. The policy that uses every recorded call scores exactly zero, whatever it finds. The comment in the released code says so: "needing the full exhaustive budget (parallel-refine) -> ~0", where parallel-refine is the starting policy.

That makes the first dreaming phase an easy win. The paper notes that the chosen policy "is never worse than" the current one on average replay score (§3). On a tree it recorded itself with the full budget, the starting policy's score is about zero, so nearly anything that stops early beats it. The promise covers the recorded trees and says nothing about the next online round.

The design has counterweights. Sweeping ρ rewards a policy for also having a patient setting. The rewriting prompt (Listing 2) tells the agent to raise the default setting when live progress stalls. Figure 7 fits that: on ConvDiv, calls per round fell from 110 to 50, then went back up to between 80 and 92.

## What the evidence shows

Every number in this table is the authors' own, not reproduced here. "Chart" marks values read off a figure. "Fixed" is Recursive Fixed Exploration, the same system with the starting policy never updated. The Lasso task is to write a fast solver for a standard statistics method that fits a model while pushing most of its weights to zero. The kernel tasks come from KernelBench, where an agent writes GPU code that must match a PyTorch reference.

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Fewer calls than SimpleTES on the Lasso solver | 317 vs 51,200 (162×) | Fig. 4a, §4.3 | Gemini 3.1 Pro vs gpt-oss-120b; Fixed used 550 calls (93×) |
| Faster Lasso solver, Gemini 3.1 Pro | Mean 2,931 ms vs 3,587 ms for Fixed | Fig. 4a | Slower on 5 of 6 datasets; one dataset drives the mean |
| Faster Lasso solver, Gemini 3.7 Flash | 2,351 ms vs 2,517 ms, 1,879 vs 3,200 calls | Fig. 4a | Faster on 5 of 6 datasets |
| GPU kernels, fewer calls at similar speed | 2.43× (VGG16), 1.79× (LayerNorm) | Fig. 3 | Fixed ends slightly higher on both (chart) |
| GPU kernels, faster at a similar budget | 2.09× (ConvDiv), 1.44× (ConvMax) | Fig. 3 | ConvMax rests on one jump in its last round (chart) |
| Math constructions | Sum-difference 1.145427 vs 1.144047 for Fixed | Tab. 1 | Worse than Fixed on autocorrelation; circle packing tied |
| Terminal-Bench 2.1 harness | 0.7247 to 0.8090; Meta-Harness 0.79 | Fig. 5, §4.4 | No Fixed run; searched and reported on the same 89 tasks |
| Using all past trees helps | 1.90 vs 1.59 on ConvDiv | Tab. 2 | One task; 786 vs 430 calls |

Most of the 162 comes from elsewhere. Fixed has no dreaming, and 51,200 divided by its 550 calls is 93. Dream-RSI's own share is 550 against 317, or 1.7 times. The authors say these comparisons "use different model backbones." One call to Gemini 3.1 Pro through a coding agent may also do more work than one generation elsewhere, so call counts are only a rough guide to cost.

The Lasso average depends on how you average. RCV1 takes 14.6 of every 17.6 seconds in Dream-RSI's Gemini 3.1 Pro row, and the paper says the gain there "is driven by RCV1, despite slower runtimes on the other five datasets." Taking the geometric mean of the six published times, the kind of average the search score itself uses (Appendix B.3), gives 179 ms for Dream-RSI and 159 ms for Fixed. With Gemini 3.7 Flash it gives 118 ms and 128 ms, so that win holds under both averages, with 1.7 times fewer calls.

The harness gain starts before any dreaming could help. In Fig. 5a the score is already about 0.79 after three generations (chart). The first round allows up to 16 calls and runs the starting policy, so if it used them all, roughly 6 of the 8.4 points arrived before the first dreamed policy was deployed. The final 0.8090 equals 144 of 178 task runs, and Meta-Harness's 0.79 is about 141. That is a gap of some 3 runs, from a best-of-many pick on the same tasks. [Measuring LLMs Part 3](/blog/eval-statistics/) shows why that is hard to tell from noise.

ConvDiv is the strongest case. Dream-RSI led Fixed through most of the run, and ended at 1.90 after 786 calls, against about 0.9 for Fixed at that point (implied by the 2.09). Fixed kept going to about 990 calls and reached roughly 1.3 (chart), which narrows the gap to about 1.5 times.

Version 1 of the paper (September 14) defined a different Eq. 1: best score, minus a cost per call, plus a bonus for parallel work. Version 2 (October 6) replaced it with the area formula and the ρ sweep. The results the two versions share, including the Lasso, math and kernel headline numbers, are identical. The paper doesn't say which formula produced them. The released code implements the second. Version 2 also softened the abstract, from "substantially reducing discovery cost in several settings" to "improves discovery efficiency in several settings."

## Try it small

The paper reports no check of how well replay scores predict what happens in the next online run. This test asks that on a problem cheap enough to run thousands of times. The AI writing agent designed, wrote and ran it, and scripts did the scoring, with no human review.

It is not a replication. No language model is involved: the "agent" is a numerical local search, and the policies are random settings of one fixed template written for this article by the AI writing agent, not programs a model rewrites from feedback. Rounds share no memory, while Dream-RSI's agent reads all earlier rounds.

- Task: the paper's circle packing, 26 circles in a unit square, maximizing the sum of radii. The best value in Tab. 1 is 2.635983.
- Attempts: a new branch starts from a random layout. A continuation perturbs the branch's best layout and improves it again with a series of small linear programs. 4,000 branches of 30 attempts, 120,000 in all.
- Recorded trees: 2,000 branches, cut to 11 attempts and grouped in tens, make 200 trees as the fixed policy would record them. The other 2,000 branches are kept for fresh runs.
- Policies: 300 random ones, varying starting width, patience, depth, number of branches and stopping rule. The fixed policy runs 10 branches of 11 attempts.
- Scoring: Eq. 1 in replay, with the penalty weight of 0.05 that the released code uses (the paper gives no value). Fresh runs allow up to 110 calls, and each policy gets the same 500 sets of fresh branches.
- Picking: like `M = 4`, the best replay score among the fixed policy and 3 random ones, on 3 trees, repeated 2,000 times.

![Two charts. Left: each of 300 random policies as a dot, replay score against the same score on fresh runs, rising together with rank correlation 0.85; the fixed starting policy sits near zero on both. Right: calls per success of the replay-picked policy divided by the fixed policy's. Easy target 2.61: 0.30 at ρ 0.5 and 0.38 at ρ 1. Medium target 2.62: 0.52 and 0.54. Hard target 2.628: 1.33 and 1.04.](/diagrams/n16-replay-vs-live.svg "Toy test, not a replication of Dream-RSI: random policies and no language model. Left: scores over 200 recorded trees. Right: median of 2,000 picks, bars cover the middle half.")

Replay did predict its own score. With only 3 recorded trees, the rank correlation between replay score and the same score on fresh runs was 0.83 (5th to 95th percentile over resampled trees, 0.77 to 0.88). One tree gave 0.81 (0.69 to 0.90) and all 200 gave 0.85. On this task, then, the paper's central idea holds.

Whether a good score means a better search depends on the target. "Calls per success" below is the mean number of calls per round divided by the share of rounds that reach the target. The hard target is the fixed policy's own median result, set before looking at the other policies. The others were added afterwards as a check, and so was ρ = 1.

| Target (sum of radii) | Fixed policy | Replay-picked, ρ = 0.5 | Replay-picked, ρ = 1 |
|---|---|---|---|
| 2.61 (easy) | 110 | 33, worse than fixed in 0% of picks | 42, worse in 0% |
| 2.62 (medium) | 112 | 58, worse in 0.4% | 61, worse in 2% |
| 2.628 (hard) | 219 | 292, worse in 76% | 228, worse in 52% |
| 2.635 (very hard) | about 7,900 | about 12,700, worse in 66% | about 7,700, worse in 49% |

Picked-policy entries are medians over the 2,000 picks. The last row is too noisy to lean on: the fixed policy got there in 7 of 500 runs.

On the easy and medium targets the picked policies needed roughly a third to a half of the calls, in the direction of the paper's efficiency claims. Part of that is built in, since the fixed policy never stops before 110 calls. On the hard target the picked policies were worse in about three of four picks at ρ = 0.5 and no better than a coin flip at ρ = 1. They averaged 35 calls a round at ρ = 0.5 and 48 at ρ = 1, so each round found less: 2.620 and 2.623 on average, against 2.628.

The first phase was the easy win the formula predicts. The fixed policy scored -0.005 in replay, which is zero area minus the penalty, and all 300 random policies beat it. When the current policy was itself a random one, 15% of the replacements chosen on one tree had a lower Eq. 1 score on fresh runs than the policy they replaced. With nine trees it was 13%. Under the rescored version described below, the shares were 24% and 17%.

A better policy did exist. The best of the 301 by calls per success on the hard target, chosen on half of the fresh runs, needed 162 calls on the other half, where the fixed policy needed 227. Finding it by running everything took 4.1 million simulated calls, which is why a cheap stand-in for online testing is worth having.

Eq. 1 divides by the best raw score, and here a first attempt already gets about 98% of it. Rescoring by the gain over a simple grid packing (2.5414) gave the same pattern: rank correlation 0.78 on 3 trees, and worse than fixed on the hard target in 73% of picks at ρ = 0.5 and 48% at ρ = 1.

The plain local search also reached 2.635983 in 43 of its 4,000 branches. That is the value Tab. 1 shows in bold for six systems, so a tie there says little about a search method.

All of it ran on a laptop CPU (AMD Ryzen 9 8945HS, 12 processes): about 9 minutes for the attempts and a few more for the rest. No API calls, no cost.

## What isn't shown yet

- Whether replay scores predict online results. The paper shows end results of whole runs and no comparison of the two.
- Run-to-run spread. No search is reported more than once, and no interval is given. Two headline gains come from one late jump, ConvMax and Lasso with Gemini 3.1 Pro: Gemini 3.1 Pro's Lasso runtime stayed above 5,000 ms for four rounds and fell to 2,931 ms in the fifth (Fig. 4b, chart).
- The total bill. Cost is counted in discovery-agent calls, which leaves out the calls that rewrite the policy. No token or dollar totals are given beyond the $100,000 estimate.
- The order effect. The exploration prompt tells the agent to read every sibling attempt first (Listing 1), so a different order could change what it writes. Replay returns the recorded attempt either way. The project page calls the simulator "exact over the search space that was realized," and adds that "a policy can only be dreamt where history actually went."
- A dreaming ablation on the harness task, and held-out tasks for it.
- Outside reproduction. The [code](https://github.com/google-research/dream-rsi) is public under Apache-2.0, with scripts for eight tasks. The harness experiment and the "Current History Only" ablation are not included, and the project's README still lists the discovered programs as being prepared, though the paper prints two of them in Appendix E. This article did not run that code.

## In the real world

Scoring a new policy on old logs is an established idea. In 2010 Li, Chu, Langford and Wang published a replay method for news recommendation, tested on Yahoo! front-page data, and proved its estimates unbiased. The proof leans on a condition Dream-RSI's logs don't meet: the logged choices were made uniformly at random. An exploration policy chooses on purpose, so its record is thick where it liked to go and empty elsewhere.

The "dreaming" name comes from World Models (Ha and Schmidhuber, 2018), where an agent trains inside a learned simulator. [Part 8](/blog/world-models-genie/) covers newer ones. Dream-RSI learns no simulator. It looks up recorded results, so it can't return an outcome the search never produced.

A close relative is EvoX (February 2026), which changes its search strategy while the search runs. Dream-RSI's answer is that online feedback about a strategy is slow and expensive. Table 1 compares the two on two math tasks, with different models.

Kernel speedups need one more check. [Part 12](/blog/agents-ml-engineering/) shows how far KernelBench numbers can shrink when the baseline and the tests are hardened.

If you run agent searches yourself, the cheap part of this is worth copying: save every attempt with its parent, score, cost and time. Then you can ask what an earlier stop would have lost. Before trusting the answer, keep a share of rounds on the old policy and compare.

## Common misconceptions

- **"The model improves itself."** The weights, the agent and the evaluator are fixed. A coding agent rewrites the policy that decides where the next attempts go.
- **"Dreaming made it 162 times cheaper."** The baseline without dreaming was already at 93 times fewer calls than SimpleTES, with a different model. Dreaming accounts for 1.7 times.
- **"It tests thousands of strategies."** It could. The reported runs scored four per phase, one of them the policy already in use.
- **"The new policy is never worse."** That holds for the average replay score on recorded trees. In the toy test, 13% to 24% of replacements had a lower score on fresh runs, depending on the number of trees and the scoring.
- **"The toy test shows Dream-RSI doesn't work."** It can't. It has no language model, no policy rewriting and no memory between rounds, and on easier targets the replay-picked policies came out well ahead.

## Key takeaways

- A finished agent search is a record you can replay, so a new search strategy can be scored on it without new agent calls.
- Against its own fixed-strategy baseline, Dream-RSI reports 1.7 to 2.4 times fewer calls on some tasks and better results on others, from single runs. The 162 times figure is against a different system with a different model.
- The score rewards stopping early, and a policy that spends the whole recorded budget gets zero area.
- In a small test here, which is not a replication and uses random strategies and no AI model, replay predicted its own score well, with a rank correlation of 0.83 from three trees.
- In that same test the picked strategies needed 33 to 42 calls where the fixed one used 110 on an easy target. On a hard target they were worse in 76% of picks at the middle setting and 52% at the highest.
- Replay can only judge where the old search went. Keep some live runs on the old strategy to check the new one.

## What's next

[Part 15](/blog/sleep-framework-continual-learning/) covers Google's sleep framework, which also uses the word dreaming, for something different: a model practicing on text it wrote so that new knowledge stays in its weights. For agents that rewrite their own prompts and harness code, read [Part 11](/blog/self-improving-agents/).

## Further reading

- [Dream-RSI: Recursive Self-Improvement through Evolving Worlds (Zheng et al.; arXiv 2609.14858v2, October 2026)](https://arxiv.org/abs/2609.14858): the paper; §3 has the method, Tab. 3 the budgets, Appendix D the prompts. [Version 1](https://arxiv.org/abs/2609.14858v1) has the earlier Eq. 1.
- [google-research/dream-rsi](https://github.com/google-research/dream-rsi): the released code, Apache-2.0; `dream_rsi/learning/heuristic_search/eval.py` computes the replay score.
- [dream-rsi.com](https://dream-rsi.com/): the authors' project page, with an animated walkthrough.
- [Unbiased Offline Evaluation of Contextual-bandit-based News Article Recommendation Algorithms (Li et al.; arXiv 1003.5956)](https://arxiv.org/abs/1003.5956): replay on logged data, and the conditions that make it unbiased.
- [World Models (Ha and Schmidhuber; arXiv 1803.10122)](https://arxiv.org/abs/1803.10122): training an agent inside its own learned simulator.
- [EvoX: Meta-Evolution for Automated Discovery (Liu et al.; arXiv 2602.23413)](https://arxiv.org/abs/2602.23413): changing the search strategy during the search.
- [Structured Scaling of AI Discovery Across Diverse Scientific Domains (Ye et al.; arXiv 2604.19341)](https://arxiv.org/abs/2604.19341): SimpleTES, the 51,200-call comparison; the Dream-RSI paper cites it under a different title.
- [Meta-Harness: End-to-End Optimization of Model Harnesses (Lee et al.; arXiv 2603.28052)](https://arxiv.org/abs/2603.28052): the harness search that Dream-RSI is compared with.
