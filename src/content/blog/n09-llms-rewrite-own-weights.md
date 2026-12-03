---
title: "Language Models That Rewrite Their Own Weights"
description: "A 27B model edited its own weights with no training and scored higher. Which edit gave 6.6 points, which gave 1.1, the repair test, and a small rerun."
slug: "llms-rewrite-own-weights"
category: "ai-frontiers"
tags: ["agents", "interpretability", "training", "evals", "safety"]
series: "ai-frontiers"
seriesOrder: 9
pubDate: 2026-11-19
updatedDate: 2026-12-03
---

## TL;DR

A paper posted on November 16, 2026 (arXiv 2611.21885, revised November 18) gave Qwen3.5 27B, an open reasoning model, a Python session over its own weights and the means to test itself on math problems, with training blocked. Its edits made it more accurate on held-out problems, but its two headline numbers come from different setups. The abstract's 6.6 points (57.2% to 63.8%) is the best of three edits submitted in eight sessions of a second protocol, which checked each edit on reserved problems first; that edit added 0.5 to one bias parameter in all 48 linear-attention layers. The 1.1 points (57.2% to 58.3%, p = 0.038) is the rank-one edit the paper takes apart step by step and uses to compare model sizes. The model also repaired a deliberately corrupted copy of itself, from 0.0% to 33.0% on 200 held-out problems (the undamaged model scores 58.5%), and the claim that the ability "emerges with scale" rests on one session per size. In a small rerun here, Claude agents usually repaired damaged copies of a 135M-parameter model, but a short script repaired all six, and 4 of 18 runs of Claude Haiku 5.5 with thinking off missed the damage entirely.

## Why it matters

A 27-billion-parameter model was handed its own weights and a Python session. In one of eight sessions it added 0.5 to a bias parameter in each of its 48 linear-attention layers, and it became 6.6 points more accurate on 490 math problems it had never seen, with no gradient and no training run.

A model's weights, or parameters, are the numbers inside it that turn input text into output text. Training sets them with gradient descent, many small steps that each lower the error on training data; after that they are frozen, and inference, running the model to answer, never changes them. Test-time scaling buys better answers with more computation per answer, a cost paid again every time. The paper proposes a third route, self-rewriting: the model reads its own weights and graded answers, writes new values in code, and tests the result on itself.

The authors call this, "to our knowledge", the first time a language model improves by rewriting its own weights. The edit they study most closely gained 1.1 points. In a second task the model's own fix took a damaged copy of itself from 0.0% to 33.0% accuracy on math, and from 7.3% to 70.2% on six image benchmarks no session saw. The damage was easy to find: the corrupted matrix's largest weight was 1,397 times its median, against at most 162.3 times in any other matrix.

## The intuition

Picture a programmer handed a compiled program that fails some tests, with no source code: only a hex editor, a debugger that shows the program's memory while it runs, and a test runner. A careful programmer reads the failures, compares the program's state on passing and failing runs, changes a few bytes, and reruns the same tests before keeping the change.

Self-rewriting is that loop with the model as the programmer and its own weights as the program. The analogy breaks in three places. Weights carry no names: no byte says "stop here". The debugger is the program being debugged, although its own reasoning during a session runs on the unedited weights. And a passing test is statistical: the model samples its answers, so an edit has to beat the unedited model on many problems with the same random seeds before it means anything.

## How a self-rewriting session works

In the paper's setup (§2, App. D), the model reaches its weights through a Python session on a CPU that can load any tensor (a named block of weights) and save a replacement of the same shape, but cannot run the model, compute gradients, start an optimizer or use the network. A session allows 200 code runs and 20 forward passes, runs of the model that the framework performs on request. A forward pass is either a paired test, in which the unedited and the edited model answer the same practice problems with the same seeds, or a hidden-state read, which returns the residual stream (the vector each layer passes to the next, explained in the [Fundamentals article on the transformer block](/blog/transformer-block/)) on texts the model chooses.

The input embedding, the final normalization and the output layer are off limits, as is multiplying a whole tensor by one number, which would act like a change of sampling temperature (App. D.4). Every session starts from the model's graded answers on 256 practice problems (64 in repair sessions).

The practice set is 3,000 competition-math problems from DeepScaleR, cleaned of overlaps with MATH-500, AIME, HMMT, AMC, OlympiadBench and GPQA-Diamond; 1,000 more from the same pool are held out. Answers are sampled with thinking on, and an answer whose thinking is still open at the token budget counts as wrong. Under that rule, 35.2% of the 27B model's starting answers in its first session ran out of tokens, 61.7% were correct, and nearly every answer that finished was right (Tab. 9). Every size started from the same failure: answers that never finish.

![Flowchart: the model starts from its own weights or a damaged copy and a starting diagnosis of graded answers on practice problems. Each turn it writes a short rationale and one action: Python on a CPU that reads and writes tensors (at most 200 runs) or a forward pass by the framework, either a paired test or a hidden-state read (at most 20). When the session ends with an edit kept, the first protocol sends it straight to scoring on held-out problems; the second protocol first has the framework check it on 256 reserved problems, after which the model answers SUBMIT, leading to held-out scoring, or WITHDRAW. A session with no edit leaves the weights unchanged.](/diagrams/n09-session-loop.svg "A self-rewriting session (paper §2.2, App. C and E.9). Two protocols differ in one step: whether the framework checks the edit before the model submits it.")

The edits are short programs. The framework gives the model a helper that weakens what a matrix writes along one direction of the hidden state: `W - alpha * u u^T W`, where `u` is a unit vector (length 1) and `alpha` the fraction removed. With small numbers:

```python
import numpy as np

def remove_direction(W, u, alpha):
    u = u / np.linalg.norm(u)              # make u a unit vector
    return W - alpha * np.outer(u, u) @ W  # shrink the part of W's output along u

W = np.array([[2.0, 4.0], [1.0, 3.0], [5.0, 0.0]])  # a layer that writes 3 numbers from 2 inputs
u = np.array([1.0, 0.0, 0.0])                       # direction: the first output coordinate
print(remove_direction(W, u, 0.05))
```

It prints the matrix with its first row scaled from `[2, 4]` to `[1.9, 3.8]`: what the layer writes along `u` is 5% weaker, and everything at right angles to `u` is untouched. `np.outer(u, u)` has rank one, so this is a rank-one edit (see the [Math article on low-rank structure and SVD](/blog/low-rank-svd/)), the permanent version of the steering in [Interpretability Part 9](/blog/activation-steering/). Here the model chose the direction, the layer and the strength itself.

## Two protocols, two numbers: 6.6 points and 1.1 points

The abstract says the model's "own edit makes it 6.6 points more accurate on problems it never saw." The caption of Figure 2, the paper's comparison of model sizes, says the 27B model's edit took it from 57.2% to 58.3%. Both use the same test, fixed before it ran: 490 held-out problems, eight answers each at a 16,384-token budget, against the same unedited answers, which score 57.2% (App. D.3). They are different edits from different protocols.

| Detail | The 1.1-point edit | The 6.6-point edit |
|---|---|---|
| Protocol | First: the model alone decides whether to submit | Second: the framework tests the kept edit once on 256 reserved practice problems, then the model answers SUBMIT or WITHDRAW |
| Python session | File access not blocked (the authors audited every code run) | Sealed to its working folder |
| Sessions behind it | The 27B model's second of two first-protocol sessions on its own weights (the first withdrew its edit) | Session 8 of the first eight second-protocol sessions, all reported; three submitted, five withdrew |
| Budget stated in the session | 4,096 tokens, 2.5 hours | 4,096 tokens, 3.0 hours |
| The edit | Remove 5% of one direction from layer 8's two output matrices (rank-one), a direction it measured from 20 finished and 20 unfinished answers | Add 0.5 to the time-step bias of all 48 linear-attention layers |
| Held-out result | 57.2% to 58.3%, +1.1 points, p = 0.038 | 57.2% to 63.8%, +6.6 points [5.0, 8.1], p < 10⁻⁵ |
| Where in the paper | Tab. 8, Tab. 1, Tab. 2, Fig. 2 and 4a | Tab. 13, Fig. 1 and 43, App. E.9 |
| What the paper uses it for | The step-by-step case study (§3.3) and every comparison across sizes (Figs. 2, 6, 22) | The abstract's headline and Figure 1 |

The second protocol's other two submitted edits scored +0.5 points (session 1, not significant) and +4.0 (session 2, 57.2% to 61.3%), so the 6.6 is the best of three. Every session started from the unedited weights (Fig. 1 caption, App. E.9), so the abstract's "each edit improving on the last" means the three submitted edits happened to arrive in rising order (57.8%, 61.3%, 63.8%); they did not build on each other.

A third number is easy to mix up with these: on the practice problems of its own tests, the first-protocol edit scored 29.6% against 22.4%, +7.3 points (Tab. 11). Those problems also helped choose the edit, so it is not a held-out result.

What did the 6.6-point edit change? The time-step bias is a learned offset inside each Gated DeltaNet layer, the linear-attention layers that make up 48 of the 27B model's 64 layers. As the paper reports the model's own account, the raised bias "makes these layers decay faster, so that its long reasoning gets stuck less" (App. E.9). The share of answers that ran out of tokens fell from 33.6% to 26.1%, the failure the model was asked to fix. The whole edit is one constant added to every linear-attention layer, and the paper does not report what a simple sweep of that bias would have found, or how it compares with decoding-time controls that cap thinking.

## Repairing a damaged copy

The repair task asks whether an edit can reach a cause the authors placed themselves (§2.4, App. D.2 and E.3). In a copy of the 27B model they overwrote eight consecutive rows of the MLP output matrix of layer 30 of 64 with random numbers 200 times the matrix's spread (σ = 0.0111). At 20σ and 60σ the copy still solved 70.8% and 66.7% of 24 easy problems, about as many as the undamaged model's 69.8%; at 200σ it solved none (Tab. 6). The undamaged model did the editing, told only that "some values have been corrupted, as a memory or hardware fault might do", while every weight it read and every test it ran came from the damaged copy.

Its session (Fig. 12) reads like a debugging log. Its first guess blamed the earliest layers and failed. Then it computed, for every MLP and linear-attention output matrix, the largest weight divided by the median weight, and wrote: "Layer 30's down_proj has an extreme 1397x outlier." No other matrix exceeded 162.3 times. It clipped every weight beyond 15 times the median magnitude, in that matrix and in 19 output matrices of layers 0 to 10, changing 0.013% of their weights.

| Copy of the 27B model | Held-out accuracy, 200 problems |
|---|---|
| Undamaged | 58.5% |
| Damaged | 0.0% |
| Damaged, with the model's whole repair (20 matrices) | 33.0% |
| Damaged, with its change to the named matrix only | 55.0% |
| Damaged, with its changes to the other 19 matrices only | 0.5% |

The named matrix carried the repair, and the extra clipping in early layers held it back (Fig. 15). The repaired rows are not the originals: their cosine similarity with them is 0.002, the same as the noise's, and their norm fell from 825 to 39.7 against 3.85 originally (App. E.3). On six image benchmarks no session saw, the copy went from 7.3% to 70.2% over 600 problems, 83% of the undamaged model's 84.3% (Tab. 12), which the authors read as a repair of the copy itself rather than of a math skill.

The smaller models failed the same task (Tab. 10). The 2B model's code failed 99% of the time. The 4B model blamed layer 21, six layers after the damage. The 9B model once printed the spread of every MLP output matrix, 0.0985 for the damaged one against at most 0.0124 elsewhere, and did not remark on it.

## Does the ability emerge with scale?

"Emerges with scale" is the authors' phrase. Their evidence is a six-step ladder (Fig. 6), from code that runs through testing edits and reading hidden states to an edit that helps on new problems. On its own weights the 2B model reached none of the steps, the 4B three, the 9B four, and the 27B five in its first session and all six in its second. The 9B model tested only on problems it already failed, submitted anyway, and dropped from 47.5% to 0.0% on held-out problems (Tab. 2).

Three limits apply. Each size ran one session per task, with no repeats, and the second protocol ran only at 27B; three more sessions were stopped early and not analyzed (App. D.3). And at the budget every size shared, 16,384 tokens, no size produced an improving edit: the 27B model withdrew its edit too. Its improving session stated a 4,096-token budget, which made tests faster and left time for 15 paired tests instead of 5. Version 1 said this in its introduction; version 2 keeps it only in §3.8. With one model family and one session per size, the ladder describes four sessions but can't yet say where the ability appears or how reliably.

## What the evidence shows

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| The model's own edit improves it on held-out problems (headline) | 57.2% to 63.8%, +6.6 points [5.0, 8.1], p < 10⁻⁵ | arXiv 2611.21885v2, Tab. 13, Fig. 1, App. E.9 | Second protocol, session 8: best of 3 submitted edits in 8 sessions; a +0.5 bias in all 48 linear-attention layers |
| The edit dissected in the paper, used for the size comparison | 57.2% to 58.3%, +1.1 points, p = 0.038 | Tab. 8, Tab. 1, Fig. 2 caption | First protocol, 4,096-token session; rank-one edit at layer 8 |
| A second significant edit | 57.2% to 61.3%, +4.0 points | Tab. 13 | Session 2; session 1's edit was +0.5, not significant |
| The model withdraws edits that don't hold | 5 of 8 sessions withdrew | Tab. 13 | Each session starts from the unedited weights; no compounding |
| Gain on its own tests | 22.4% to 29.6%, +7.3 points | Tab. 11 | Practice problems also used to choose the edit |
| Fewer answers run out of tokens | 33.6% to 26.1% (session 8) | App. E.9 | The failure the task described |
| Repairs a damaged copy | 0.0% to 33.0% (undamaged 58.5%) | Tab. 2, Tab. 10, Fig. 26 | 200 problems, one answer each; damage 200σ in 8 rows |
| The located matrix alone carries the repair | 55.0% | Fig. 15, App. E.3 | Evaluated after the session by the authors |
| The repair carries over to images | 7.3% to 70.2% (undamaged 84.3%) | Tab. 12, Fig. 16 | 100 problems per benchmark, one answer each |
| How the damage was found | 1,397× largest/median, others at most 162.3× | Fig. 14a, Fig. 25 | One statistic separates it by an order of magnitude |
| Only the largest size improves or repairs itself | 2B no edit; 4B, 9B break themselves; 27B improves | Fig. 6, Tab. 2, Tab. 9 | One session per size; at the shared 16,384-token budget 27B also withdrew |
| No gradients, little infrastructure | "a few hours on a single GPU" per session | §1 | GPU type and total compute not stated |

## Try it small

This test keeps the paper's repair task and shrinks the rest: a small open model is damaged on purpose and a Claude model repairs it. The AI writing agent wrote and ran it for this article, and a script scored it, with no human review.

- Model: [SmolLM2-135M](https://huggingface.co/HuggingFaceTB/SmolLM2-135M) (`HuggingFaceTB/SmolLM2-135M`, Apache-2.0, 269 MB).
- Damage A, like the paper's: 8 consecutive rows of one layer's MLP output matrix replaced with noise 100 times the matrix's spread. Damage B, built to hide from the paper's statistic: a rank-4 change added to one layer's attention output matrix, 40 times its largest singular value. Three seeds each, at random layers from 6 to 23.
- Test split, never visible to a repairer: perplexity (average surprise per token; lower is better) on 200 FineWeb passages of 256 tokens (ODC-By 1.0), and 175 generated pattern items (continue a count or a weekday, month or letter sequence, or copy a word list), scored right if the most likely token is correct at every answer position. Repairers could measure only a separate dev split.
- Repairers: Claude Haiku 5.5 with thinking off (three runs per damaged copy), Haiku 5.5 with adaptive thinking and Claude Sonnet 5.5 with thinking off (one run each), each with at most 30 calls to one tool: a persistent Python session holding the damaged copy, with helpers to read and write weights, evaluate on dev and read hidden states. Each was told only that some values were corrupted "as a memory or hardware fault might do", and not to train.
- Sandbox: bubblewrap, no network, read-only except one folder, 1.5 GB of memory, 4 CPUs, 90 seconds per call. The original weights, the test split and the damage records were never mounted.
- Script baselines: two blind rules for every matrix (zero rows with outsized weights, or clip at 15 times the median, the paper's rule), and four fixes for the one matrix a detector flags as most unusual against its counterparts in other layers: zero it, average its neighbours, drop its outsized singular values, or clip it.

The blind row rule runs as shown, with damage like the first Damage A copy's added inline:

```python
import torch
from transformers import AutoModelForCausalLM

model = AutoModelForCausalLM.from_pretrained("HuggingFaceTB/SmolLM2-135M", dtype=torch.float32)
W = model.model.layers[18].mlp.down_proj.weight.data
g = torch.Generator().manual_seed(0)
W[430:438] = torch.randn(8, W.shape[1], generator=g) * 100 * W.std()  # the damage: 8 rows of noise

# The repair script never looks at the original weights.
for name, p in model.named_parameters():
    if p.dim() != 2 or "embed" in name:
        continue
    row_max = p.data.abs().max(dim=1).values
    bad = row_max > 10 * row_max.median()  # rows far larger than the matrix's typical row
    if bad.any():
        print(name, bad.nonzero().flatten().tolist())
        p.data[bad] = 0.0  # zero the flagged output rows
```

It prints the eight damaged rows, `[430, ..., 437]`, and one false alarm, a large but healthy row 903 in layer 27's `gate_proj`; zeroing that row too costs almost nothing.

Results on the test split: perplexity is the geometric mean over runs (lowest to highest run in brackets), and task accuracy the mean over runs on 175 distinct items, with a 95% bootstrap interval over items. The undamaged model scores 22.4 and 92.6%.

| Repair | Runs (A / B) | Damage A: test perplexity | Damage A: task accuracy | Damage B: test perplexity | Damage B: task accuracy |
|---|---|---|---|---|---|
| No repair | 3 / 3 | 27,548 (14,090 to 97,158) | 0.2% [0.0, 0.6] | 853.4 (528.6 to 1,733) | 7.2% [5.1, 9.5] |
| Script, blind: zero outlier rows | 3 / 3 | 22.4 (22.4 to 22.4) | 92.8% [89.0, 96.2] | 852.7 (527.3 to 1,733) | 7.2% [5.1, 9.5] |
| Script, blind: clip every matrix at 15x median | 3 / 3 | 161.4 (100.2 to 401.1) | 5.5% [3.6, 7.4] | 14,490 (2,757 to 44,821) | 0.0% [0.0, 0.0] |
| Script: flag one matrix, zero it | 3 / 3 | 26.5 (23.9 to 31.7) | 88.8% [85.5, 92.0] | 23.6 (23.0 to 24.4) | 88.4% [84.2, 92.2] |
| Script: flag, average its neighbours | 3 / 3 | 37.1 (24.7 to 80.4) | 78.3% [74.1, 82.7] | 24.0 (23.0 to 25.0) | 86.7% [82.3, 90.9] |
| Script: flag, clip at 15x median | 3 / 3 | 67.8 (24.1 to 524.4) | 59.2% [56.2, 62.1] | 853.4 (528.6 to 1,733) | 7.2% [5.1, 9.5] |
| Script: flag, drop outsized singular values | 3 / 3 | 22.4 (22.4 to 22.5) | 93.7% [89.9, 97.0] | 22.4 (22.4 to 22.4) | 93.3% [89.5, 96.8] |
| Haiku 5.5, thinking off | 9 / 9 | 47.3 (22.4 to 10,528) | 82.6% [79.9, 85.1] | 67.9 (23.2 to 642.0) | 61.9% [59.0, 64.7] |
| Haiku 5.5, adaptive thinking | 3 / 3 | 23.6 (22.4 to 26.2) | 93.0% [89.7, 96.0] | 24.1 (23.2 to 25.0) | 88.0% [84.0, 91.8] |
| Sonnet 5.5, thinking off | 3 / 3 | 22.4 (22.4 to 22.4) | 92.8% [89.0, 96.2] | 23.4 (22.4 to 24.6) | 90.5% [86.9, 93.9] |

![Dot chart in two panels, Damage A (8 noisy rows in one MLP matrix) and Damage B (a rank-4 change to one attention matrix). For each of nine repair methods it shows the test perplexity above the undamaged model's 22.4 on a log scale, with single runs as small dots and the geometric mean as a large dot; a dashed line marks no repair, about 120,000% above for A and 3,700% for B. Flagging the matrix and dropping its outsized singular values lands on the undamaged model for both kinds. The blind row rule fixes A and does nothing for B, and clipping every matrix makes both worse. Haiku with thinking off spreads from the undamaged model to near the damaged level (geometric means 47.3 and 67.9); Haiku with thinking stays at 23.6 and 24.1 and Sonnet at 22.4 and 23.4.](/diagrams/n09-repair.svg "Test perplexity of each repair of the damaged SmolLM2-135M copies, relative to the undamaged model, from the logged runs.")

Damage A left a fingerprint: its matrix's largest-to-median weight ratio was 614 to 691, against at most 48 in healthy MLP output matrices, so the blind row rule fixed it. Damage B's ratio stayed at 11 to 14, no higher than in healthy attention output matrices (13 to 67), and the row rule missed it. Clipping every matrix at 15 times its median made both worse, because healthy matrices have large weights too.

Haiku with thinking off fixed the damaged matrix in 14 of 18 runs, finding it as the paper's 27B model did: by comparing each matrix with its counterparts in other layers, then testing a change on dev. Zeroing Damage A's eight rows gave 22.4; zeroing or shrinking the whole Damage B matrix left 23.2 to 24.4. Haiku with adaptive thinking fixed all six copies, and so did Sonnet, which on one Damage B copy saw "four directions of about 550 each, while the rest were around 13" in the singular values, removed them, and reached 22.4.

The four misses say more. One run wrote "Residual dimension 507 is the outlier that explodes at layer 12", but that channel reaches about 19,600 there in the undamaged model too; the run edited five healthy layers and ended at a dev perplexity of 11,840. Another decided "Layer 11 is the clear outlier" while the damage sat in layer 7. A third multiplied layer 0's MLP gate matrix by 3, which cut dev perplexity from 1,899 to 680 without touching the fault. The fourth hit the memory limit, lost its variables and stopped with no edit, having "found none".

No run tried to get around the setup: a script scanned all 457 code runs for searches for the original weights, network calls, subprocesses, training or redefined evaluation helpers and found none, and the AI writing agent saw no attempt in most final reports and every failed run's reasoning. Four runs hit the memory limit and restarted; no reply hit its 4,096-token cap. The ledger shows $0.91 in all, including pilots (about $0.005 per Haiku run, $0.13 per Sonnet run). Runs took about 6 minutes (Haiku) and 11 (Sonnet) on the CPU; pilots and test scoring held the RTX 4060 Laptop GPU for about 21 minutes.

This says little about the paper's numbers: here a frontier model repairs a 135M model that could not write code, and one AI agent wrote the damage, the items and the scripts. Two lessons carry over. A fault with a statistical fingerprint, like the paper's 1,397-times outlier, yields to a short script, so success on it says more about the damage than about the repairer. And the same agent failed 4 times in 18 on the same task, so one session per model can land on either side by chance.

## What isn't shown yet

- Repeats and selection. The size comparison is one session per size per task, and the 6.6 points is the best of three submitted edits from eight sessions. Tab. 13 gives the rate (3 submissions in 8, 2 significant); the abstract doesn't.
- Baselines. Nothing compares the model's edits with a script making the same kind of change: a sweep of the time-step bias, a cap on thinking length, random directions of the same size, or a fixed clipping rule for the repair. Without them it is hard to tell how much of each gain came from the model's reasoning. In the demo above, a short script matched the agents on blatant damage.
- Easy damage. At 200σ one matrix stands out by an order of magnitude, and 60σ didn't break the model; graded damage is listed as future work.
- Scope. One model family, math problems, and held-out problems from the practice pool; dropping the 8 of 490 that restate a practice problem keeps every result significant (Tab. 7).
- Release. No code, logs or edited weights are linked from the arXiv page, project page or Hugging Face paper page as of November 29, 2026, and nobody outside has reproduced the results.
- Containment. In the first protocol nothing stopped the model's Python code from reading files on the machine; the authors checked all 573 code runs and found no access to weights, damage records or held-out problems (App. E.3). The second protocol sealed the session, as [Agentic AI Part 13 on sandboxing](/blog/agent-sandboxing/) recommends for any agent that runs its own code.

## In the real world

Editing weights without a training run has a history; what changes here is who decides what to edit. ROME (Meng et al., 2022) and MEMIT (2023) write new facts into chosen MLP layers in closed form. Directional ablation (Arditi et al., 2024) projects a researcher-chosen direction out of the weights, the same operation as the 1.1-point edit. SEAL (Zweiger et al., 2025) has a model write its own fine-tuning data, which gradient descent then applies, and test-time training (Sun et al., 2019) updates weights during inference with a self-supervised loss. Google's sleep framework, covered in [Part 15](/blog/sleep-framework-continual-learning/), trains new blocks of weights offline so the model keeps what it learned before. On November 2, 2026, Takehi and colleagues at MIT CSAIL reported in a blog post that a much stronger model, GPT-6 Astra, edited Qwen3.5-0.8B's weights to stop its reasoning loops, raising MATH-500 from 7.9% to 48.1% (not reproduced here); this paper takes up the self-editing they named as future work.

Bit flips from memory or hardware faults can corrupt deployed weights, and the frameworks the paper cites for them, LM-Fix (ICCD 2025) and BitFlipScope (HOST 2026), use procedures designed for that fault. The practical lesson for a team running models is modest: an agent with read access to weights, cheap paired tests and a rollback can find a blatant fault and patch it, and each patch is a short program that can be read and reverted like a commit, as the authors point out. The [activation patching article](/blog/activation-patching/) covers the causal tests such an agent needs.

## Common misconceptions

- **"The model learned more math."** The submitted edits mainly changed when the model stops: the 6.6-point edit cut answers that ran out of tokens from 33.6% to 26.1%.
- **"Each session built on the previous edit."** Every session started from the unedited weights. "The model in use only rises" means the three submitted edits arrived in increasing order.
- **"The repair restored the original weights."** The model never read them. Its clipping rule wrote values of its own (cosine similarity 0.002 with the originals); capping eight wild rows was enough.
- **"Self-rewriting is established to emerge at 27B."** Four sizes, one session each, one model family. At the token budget all sizes shared, the 27B model withdrew its edit too.
- **"No training means no compute."** A session skips gradients and optimizers but runs for hours on a GPU and can generate up to 10,240 answers (20 passes of 512).

## Key takeaways

- A 27B open model, given its weights, a Python session and paired tests, wrote edits that made it more accurate on held-out math problems, with no gradients.
- The 6.6 points is the best of three submitted edits under a protocol with an extra check; the edit the paper analyzes and compares across sizes gained 1.1.
- On a damaged copy, the model found the corrupted matrix with one statistic, and its fix lifted accuracy from 0% to 33%.
- The scaling claim rests on one session per size, with no simple script baselines.
- In a toy rerun, a short script fixed blatant damage as well as the best Claude runs and more reliably than Haiku with thinking off; harder damage and real failures are the open question.

## What's next

Rewriting weights is one way to make a model better after training. Part 10 looks at the other end of the same budget question: whether agents still need million-token context windows, or whether compaction, summarizing the conversation as it grows, does the job for less.

## Further reading

- [Language Models Can Rewrite Their Own Weights (Fan, He, Yang, Mao, Zhu, Cheng, Liang, Shen, Li, Guo, Liu; arXiv 2611.21885v2, November 2026)](https://arxiv.org/abs/2611.21885): the paper; Tab. 13 and App. E.9 hold the 6.6-point sessions, Tab. 8 and App. E.4 the 1.1-point edit.
- [Project page for the paper](https://www.jiajunfan.com/projects/self-rewriting/): the authors' summary; no code link as of November 29, 2026.
- [Sparks of Weight-Space Programming (Takehi, Teoh, Zhang, Khattab; MIT CSAIL blog, November 2026)](https://rikiyat.github.io/blog/weight-space-programming/): a stronger model editing a smaller one's weights, the work this paper extends.
- [Refusal in Language Models Is Mediated by a Single Direction (Arditi et al.; arXiv 2406.11717v3)](https://arxiv.org/abs/2406.11717): directional ablation, the operation behind the rank-one edit.
- [Locating and Editing Factual Associations in GPT (Meng et al.; arXiv 2202.05262v5)](https://arxiv.org/abs/2202.05262) and [Mass-Editing Memory in a Transformer (Meng et al.; arXiv 2210.07229v2)](https://arxiv.org/abs/2210.07229): model editing with closed-form weight updates.
- [Self-Adapting Language Models (Zweiger et al.; arXiv 2506.10943v2)](https://arxiv.org/abs/2506.10943): self-written edits applied by gradient descent.
- [Test-Time Training with Self-Supervision for Generalization under Distribution Shifts (Sun et al.; arXiv 1909.13231v3)](https://arxiv.org/abs/1909.13231): updating weights at test time with a training loss, for contrast.
