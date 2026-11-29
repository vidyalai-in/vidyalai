---
title: "Diffusion Language Models: Writing Text All at Once"
description: "How masked diffusion writes text by unmasking many tokens per pass, why it breaks the KV cache, what DiffusionGemma and Mercury claim, and a laptop test."
slug: "diffusion-language-models"
category: "ai-frontiers"
tags: ["diffusion", "architecture", "latency", "serving", "transformers"]
series: "ai-frontiers"
seriesOrder: 5
pubDate: 2026-11-11
updatedDate: 2026-11-29
---

## TL;DR

A diffusion language model starts from a reply made of blank mask tokens and fills it in over a set number of passes, most confident tokens first, instead of writing left to right one token at a time. In 2026 the idea reached open weights at scale (Google DeepMind's DiffusionGemma, inclusionAI's LLaDA2.x, NVIDIA's Nemotron-Labs-Diffusion), next to Inception's commercial Mercury. The speed claims are vendors' own, at small batch sizes, and quality drops: on Google's model card DiffusionGemma scores 69.1% on AIME 2026 against 88.3% for the autoregressive Gemma 4 it is built from. On a laptop GPU, a 0.6B diffusion conversion of Qwen3 solved 83 of 100 word problems at one token per pass (the original: 92) and 8 at eight per pass; with a confidence threshold it ran 1.28× faster than the original for one user (82 right against the original's 92) and about 6× slower for sixteen.

## Why it matters

Google's DiffusionGemma writes a 256-token paragraph 15 to 20 tokens at a time, in roughly 13 to 17 passes through the model, where an ordinary language model needs 256. Google says that makes it up to four times faster on one GPU, and its own model card shows the price: 69.1% on the AIME 2026 math exam, against 88.3% for the standard Gemma 4 it was built from.

Almost every chatbot is autoregressive: it writes one token (a word or part of one), appends it and runs the whole network again. For one user, each run reads every weight from memory for a single token while the arithmetic units mostly wait, the memory wall of [Inference Part 1](/blog/how-llm-inference-works/). A diffusion model fills many positions per run, so it gets more text out of each read.

The launch posts leave out what happens at each pass, why "faster" depends on batch size, and how much quality each saved pass costs. Those are the subject here.

## The intuition

Think of a crossword. Nobody solves it square by square from the top left: you write the answers you are sure of, and each letter becomes a clue for the squares that cross it. An autoregressive model writes like a typewriter instead, first word first, nothing taken back. A diffusion language model is the crossword solver: it looks at the whole blank reply, fills the squares it is surest of, and looks again.

The analogy breaks in three places. The model has no printed grid, so it gets a fixed-length canvas and pads the unused end with end-of-text tokens. It fills several squares in the same pass without letting them see each other, which is where its typical mistakes come from. And in the plain method, a written square is never erased.

## Step 1: for text, noise is a mask

An image diffusion model learns to remove Gaussian noise, random static added to pixels ([Beyond Text Part 5](/blog/diffusion-math/)). Text is made of tokens from a fixed vocabulary, and adding 0.3 to the word "marbles" means nothing. So text diffusion uses a different kind of noise: it replaces tokens with a special `[MASK]` token.

The forward process, the corrupting direction, picks a masking level `t` between 0 and 1 and hides each token independently with probability `t`. At `t = 0` the text is clean; at `t = 1` it is all masks. This is the process in LLaDA (Large Language Diffusion with mAsking), the 8-billion-parameter model from Renmin University and Ant Group whose 2025 paper reports that it scales about as well as autoregressive baselines ([arXiv 2502.09992](https://arxiv.org/abs/2502.09992), §2.1). Two training draws on a ten-token sentence:

| Masking level t | Expected masks | One possible input | Weight per masked token |
|---|---|---|---|
| 0.3 | 3 of 10 | `Leela has [M] marbles , buys [M] more [M] then` | 1/0.3 = 3.3 |
| 0.9 | 9 of 10 | `[M] [M] [M] [M] , [M] [M] [M] [M] [M]` | 1/0.9 = 1.1 |

The network is an ordinary Transformer without the causal mask, so every position attends to every other, left and right: the encoder-only, BERT-style setting of [Fundamentals Part 9](/blog/encoders-decoders-gpt/). It predicts all masked tokens at once and is scored with cross-entropy (the negative log of the probability it gave the right token) at the masked positions only:

```text
loss = − average over t and texts x of  (1/t) × Σ over masked positions i of log p(x_i | masked x)
```

In words: hide a random fraction of tokens, ask for each hidden one, and weight each mask more when there are fewer. That 1/t weight separates this from BERT's masked language modeling, which always hides 15%: it makes the loss an upper bound on the negative log-likelihood (LLaDA §2.1, Eq. 4), so minimizing it trains a generative model. Fine-tuning masks only the response (§2.3).

LLaDA 8B was trained from scratch on 2.3 trillion tokens, for 0.13 million H800 GPU-hours (§2.2). Most later models convert an autoregressive one instead. Dream 7B starts from Qwen2.5-7B and trains on 580 billion more tokens ([arXiv 2508.15487](https://arxiv.org/abs/2508.15487), §4.1, §4.3). LLaDA2.0 starts from inclusionAI's Ling models and widens two-way attention from blocks of 1 token (plain autoregression) through 4, 32 and 64 to the full 4,096, then shrinks back to 32 ([arXiv 2512.15745](https://arxiv.org/abs/2512.15745), §4.1). The demo's small model is such a conversion.

## Step 2: sampling by unmasking

Generation runs the process backwards. The model gets the prompt, a canvas of `L` mask tokens and a budget of `T` passes. Each pass predicts every masked position, keeps some predictions and leaves the rest masked; at the end, everything after the first end-of-text token is dropped.

With `L = 128` and `T = 32`, each pass commits 128 / 32 = 4 tokens; with `T = 128`, one; with `T = 16`, eight. The number of passes trades quality for speed, a dial autoregressive models don't have.

Which predictions to keep matters a lot. LLaDA calls the rule remasking: predict everything, then put some back. Random remasking keeps a random subset; low-confidence remasking keeps the most probable predictions, the idea MaskGIT used for image tokens. On LLaDA 8B Base, low-confidence remasking scored 70.0% on GSM8K (grade-school math word problems) against 21.3% for random (App. B.4, Tab. 9).

Here is the demo's 0.6B diffusion model mid-answer, on "Leela has 26 marbles, buys 30 more, then gives 9 to a friend. How many marbles does Leela have now?", one 128-token canvas, 32 passes, low-confidence commits. Each `_` is a still-masked token; `<end>` is the end-of-text token, placed early and never moved.

```text
after pass 8
Step 1: Leela has 26 marbles__ ______________________________________________________________________________________________<end>

after pass 16
Step 1: Leela has 26 marbles.
Step 2: She buys buys marbles, so she has 2____________________________________________________________ __ marbles.

Answer: __<end>

after pass 24
Step 1: Leela has 26 marbles.
Step 2: She buys buys marbles, so she has 26 + 30 = 56 marbles.
Step 3: She gives_______________________________,_ she has 56 - 9 = 47 marbles.

Answer: 47<end>

after pass 32
Step 1: Leela has 26 marbles.
Step 2: She buys buys marbles, so she has 26 + 30 = 56 marbles.
Step 3: She gives away marblesbles, so she has 56 - 0 = 56 marbles.
Step 4: She gives away more marbles, so she has 56 - 9 = 47 marbles.

Answer: 47<end>
```

By pass 24 the answer and the final subtraction were written while the middle of the working was still blank; the last passes filled the gap with an invented step, "56 - 0 = 56".

![Two panels of colored token boxes for one demo answer to the marbles problem. Top, pure diffusion over one 128-token canvas in 32 passes: Step 1 and Step 2 are lighter, committed in passes 4 to 20; the word "Answer" was committed at pass 14, the subtraction "56 - 9 = 47" and the answer's digits at passes 21 to 24; the rest of Step 3 and Step 4 are darkest, committed in passes 24 to 32; final answer 47, correct. Bottom, four blocks of 32 tokens filled left to right in 32 passes: color deepens steadily from top to bottom, words repeat ("buys buys", "marblesbles"), final answer 9, wrong.](/diagrams/n05-unmask.svg "Pass at which each token was committed, one demo answer, two schedules. Qwen3-0.6B diffusion conversion, greedy, low-confidence commits.")

With the whole canvas open, the model wrote its first line, then its answer, then the reasoning between; forced through blocks at four tokens per pass, it doubled words and got the answer wrong. These are single examples; "Try it small" has 100.

### Why several tokens per pass go wrong

Tokens committed in the same pass are chosen from each position's own guess and never see each other. Suppose two adjacent masks could be "New York" or "Los Angeles", each with probability one half. Each position's best guess is a coin flip, so a pass that commits both can write "New Angeles". Fast-dLLM names this the root cause of quality loss in parallel unmasking: sampling dependent tokens as if independent "disrupts critical token dependencies" ([arXiv 2505.22618](https://arxiv.org/abs/2505.22618), abstract). In text, a doubled word is the common symptom.

Better samplers soften it. A confidence threshold commits every masked token above, say, 0.9 probability (at least one per pass), so easy stretches go fast and hard ones slow (Fast-dLLM §3.3). DiffusionGemma's sampler commits low-entropy tokens only while a bound on how much they depend on each other stays small, and stops early once predictions settle, within 48 passes per canvas ([model card](https://huggingface.co/google/diffusiongemma-26B-A4B-it), "Best Practices"). LLaDA2.1 adds token editing, so a written token can be replaced later: the crossword's missing eraser ([arXiv 2602.08676](https://arxiv.org/abs/2602.08676)).

## Step 3: blocks, and the KV cache problem

An autoregressive model keeps a KV cache: the keys and values (the vectors attention compares against) of every earlier token, computed once and reused ([Inference Part 2](/blog/kv-cache/)). It works because a token only looks left, so its keys and values never change.

Two-way attention breaks that. Every token looks at every other, including masks that become words next pass, so every key and value can change and the plain method recomputes the whole prompt and canvas each pass. LLaDA's authors note it "is incompatible with KV caching" (§2.2). With an 894-token prompt (its GSM8K average, App. B.7), a 256-token canvas and 256 passes, that is about 1,150 × 256 ≈ 294,000 token positions, against about 1,150 for a cached autoregressive model.

Three fixes are in use:

1. Blocks plus an approximate cache. Fill the canvas in blocks of, say, 32 tokens, left to right, with diffusion inside each block (LLaDA's semi-autoregressive remasking). Finished blocks barely change, so Fast-dLLM reuses their keys and values for a whole block of passes, an approximation backed by step-to-step cosine similarities near 1 (§3.2, Fig. 3).
2. Train for blocks. Block diffusion (BD3-LM, [arXiv 2503.09573](https://arxiv.org/abs/2503.09573)) makes attention causal between blocks and two-way only inside the current one, so finished blocks are cached exactly. LLaDA2.0 runs with blocks of 32. DiffusionGemma pairs an autoregressive encoder, which reads the prompt and each finished 256-token canvas into a KV cache, with a two-way decoder over the current canvas that reads that cache through cross-attention (model card, "Model Overview").
3. Self-speculation. NVIDIA's Nemotron-Labs-Diffusion drafts a block by diffusion and verifies it autoregressively with the same weights and a shared KV cache ([model card](https://huggingface.co/nvidia/Nemotron-Labs-Diffusion-8B)): the speculative decoding of [Inference Part 9](/blog/speculative-decoding/), with diffusion as the drafter.

Blocks have a price: a block of 1 token is plain autoregression, and the canvas-wide view shrinks with the block. On LLaDA's Instruct model, blocks of 32 raised GSM8K from 69.4% to 77.5% but lowered HumanEval, a Python coding set, from 49.4% to 46.3% (App. B.4, Tab. 8); the authors trace the math gain to end-of-text padding in their fine-tuning data, which makes the one-canvas sampler stop early.

## Step 4: where the speed comes from

Two costs decide the speed: reading the weights and doing the arithmetic.

The demo's Qwen3-0.6B has 596 million weights, 1.19 GB in 16-bit form. The RTX 4060 Laptop GPU reads memory at a rated 256 GB/s, and [GPU Part 4](/blog/gpu-profiling-roofline/) measured 25.3 trillion 16-bit operations per second on it. An autoregressive step for one user reads all 1.19 GB for one token: 1.19 / 256 = 4.7 ms, a ceiling near 215 tokens per second, while the arithmetic takes about 0.05 ms. The arithmetic units sit idle about 99% of the time; the step is memory-bound.

A diffusion pass reads the same 1.19 GB once but pushes the prompt and canvas through it, about 80 + 128 = 208 positions here. At about 2 operations per weight per position that is 2 × 0.6 billion × 208 ≈ 0.25 trillion operations, roughly 10 ms. The pass is now limited by arithmetic and costs about two autoregressive steps. Committing 4 tokens halves the cost per token; committing 1 doubles it.

Sixteen users cost an autoregressive step almost nothing extra, since the weights are read once for all of them. A diffusion pass for sixteen users does sixteen times the arithmetic, and it was already arithmetic-bound. Hence Google's line that DiffusionGemma's speedup "is designed for local and low-concurrency inference", and NVIDIA's numbers at "concurrency 1".

## What the evidence shows

These are the sources' own numbers, not reproduced here.

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Masked diffusion matches autoregression at 8B | LLaDA 8B Base 70.3% GSM8K vs LLaMA3 8B 48.7%; MMLU 65.9 vs 65.4 | LLaDA, Tab. 1 | Different data (2.3T vs 15T tokens); LLaMA3 ahead on BBH, ARC-C, HellaSwag |
| Confident-first unmasking matters | 70.0% vs 21.3% GSM8K (random) | LLaDA, App. B.4, Tab. 9 | LLaDA 8B Base, 256 tokens, 256 passes |
| Diffusion handles reversal better | 45.6% vs GPT-4o 34.3% on reversed poem lines | LLaDA, Tab. 4 | 496 Chinese poem pairs; forward: 51.8% vs 82.7% |
| Unoptimized LLaDA can still be faster | 1.5× and 1.8× throughput vs LLaMA3 with KV cache at similar accuracy | LLaDA, App. B.7, Fig. 5 | A100, batch 1, GSM8K and Math; behind on MBPP |
| Caching plus thresholds speed LLaDA up | 27.6×: 0.7 to 19.3 tokens/s, 77.3% to 76.0% GSM8K | Fast-dLLM, Tab. 5 | Very slow baseline (1,024-token canvas, 8-shot); 9.4× at 256 tokens |
| Block diffusion narrows the likelihood gap | Perplexity ≤ 20.73 (blocks of 4) vs MDLM ≤ 22.98, AR 17.54 | BD3-LM, Tab. 4 | OpenWebText, 524B training tokens, small models |
| A converted 100B model outpaces AR peers | 535 vs 256 and 237 tokens/s | LLaDA2.0, §7.3, Fig. 3 | Different engines (dInfer vs SGLang); GPU and batch not stated |
| DiffusionGemma speed | 1,100+ tokens/s, 15 to 20 tokens per pass | Model card, "Core Capabilities" | Google's claim; H100, FP8, low batch |
| DiffusionGemma quality gap | AIME 2026 69.1% vs 88.3%; HLE (no tools) 11.0% vs 8.7% | Model card, "Benchmark Results" | Google's own evals; worse on 14 of the 15 rows listed |
| Mercury Coder speed | 1,109 and 737 tokens/s | Mercury report, Tab. 1 | Own engine on H100 vs provider medians for others |
| Nemotron self-speculation | 850 vs 253 tokens/s (AR) | Model card, "Highlights" | NVIDIA's claim; GB200; one user |
| Diffusion tolerates analog noise | GSM8K −10.5% (LLaDA) vs −31.6% (Llama-3) | arXiv 2611.32223, Tab. I | Posted after this article's date; two checkpoints, different prompts |

The papers show masked diffusion works for language and that its speed comes from engineering (caches, thresholds, blocks) as much as from the idea. Vendor speeds are all at one user or on the vendor's own engine.

## Try it small

The released models (7B to 100B parameters) don't fit an 8 GB laptop GPU, so this demo asks two toy-scale questions: how much accuracy each saved pass costs, and when fewer passes mean more tokens per second.

### Setup

- Diffusion: [dllm-hub/Qwen3-0.6B-diffusion-mdlm-v0.1](https://huggingface.co/dllm-hub/Qwen3-0.6B-diffusion-mdlm-v0.1) (Apache 2.0), Qwen3-0.6B converted with the dLLM framework ([arXiv 2602.22661](https://arxiv.org/abs/2602.22661)) and fine-tuned on public instruction data.
- Autoregressive: [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) (Apache 2.0), the original, thinking off.

Each has 596 million weights (1.5 GB download) and ran in bf16 on the RTX 4060 Laptop GPU with PyTorch 2.11 and transformers 5.24, in eager mode. The diffusion weights went into the stock Qwen3 class with a two-way attention mask instead of the repository's remote code; the mask changed the logits by up to 24.8, so it took effect.

The task is 100 two-step word problems like the marbles one, written for this article by the AI writing agent and graded by a script. Both models got the same chat template, greedy choices and a 128-token limit. The sampler in the lab module `difflm.py`, written for this article from the LLaDA and dLLM descriptions, fills blocks of 32 left to right, committing the most confident masked tokens each pass. The prompt asked for a last line "Answer: N", and the autoregressive model copied the "N" in all 100 replies (as in "Answer: N = 47"), the 128-pass diffusion run in 4; so the script takes the last number on the last line that mentions "answer", or else the last number in the reply, for every setting.

Run in Python from the folder that holds `lab/`:

```python
from lab import difflm as D

tok, model = D.load_mdlm()                     # Qwen3-0.6B diffusion conversion, bf16, GPU
item = D.make_easy_items(1)[0]                 # "Leela has 26 marbles, buys 30 more, ..."
ids, att = D.prompts(tok, [D.PROMPT.format(q=item["question"])])

for passes in (128, 32, 16):                   # 1, 4 and 8 tokens committed per pass
    out, n, _ = D.diffuse(model, tok.mask_token_id, ids, att,
                          gen_len=128, steps=passes, block=32)
    text, ntok = D.cut(tok, out[0].tolist())
    print(n, "passes:", D.score(text, item), repr(text[:60]))
```

```text
128 passes: {'parsed': True, 'pred': 47, 'correct': True} 'Step 1: Leela has 26 marbles.\nStep 2: Leela buys 30 more mar'
32 passes: {'parsed': True, 'pred': 9, 'correct': False} 'Step 1: Count the marblesbles Le has has.\nLeela has 26 marbl'
16 passes: {'parsed': True, 'pred': 1, 'correct': False} 'Step 1 problem: mar marblesbles mar marblesbles mar marbles '
```

### Quality against passes

| Sampler (128-token canvas) | Passes | Correct of 100 | 95% Wilson interval | Repeated words |
|---|---|---|---|---|
| Autoregressive Qwen3-0.6B | one per token (84 on average) | 92 | 85.0 to 95.9% | 0.13% |
| Diffusion, blocks of 32 | 128 | 83 | 74.5 to 89.1% | 1.16% |
| Diffusion, blocks of 32 | 64 | 65 | 55.3 to 73.6% | 1.04% |
| Diffusion, blocks of 32 | 32 | 36 | 27.3 to 45.8% | 5.76% |
| Diffusion, blocks of 32 | 16 | 8 | 4.1 to 15.0% | 24.6% |
| Diffusion, confidence above 0.9 | 76 per answer alone, 106 per batch of 25 | 82 | 73.3 to 88.3% | 1.15% |
| Diffusion, random commits | 128 | 38 | 29.1 to 47.8% | 0.49% |
| Diffusion, one 128-token block | 128 | 78 | 68.9 to 85.0% | 0.30% |
| Diffusion, one 128-token block | 32 | 45 | 35.6 to 54.8% | 1.36% |

"Repeated words" is the share of words identical to the word before them ("buys buys"), counted by the script.

At one token per pass the conversion came within 9 points of the original (paired difference, 0 to 18 points by bootstrap over items). Each halving of the passes then cost a lot: 83, 65, 36, 8. At eight tokens per pass a quarter of all words repeat their neighbor, and replies decay into "mar marblesbles mar marbles mar marbles mar mar marbles".

The confidence threshold matched one token per pass (82 against 83; difference 1 point, −3 to +5) with 41% fewer passes per answer. Random commits scored 38, the pattern of LLaDA's Tab. 9. One open canvas scored 78 at 128 passes and 45 at 32, but wrote replies less than half as long (46 tokens against 109) because it placed the end-of-text token early, as LLaDA's authors saw in their fine-tuned model.

### Speed against passes

Speed used 16 fresh problems answered one at a time (batch 1) and 48 in three batches of 16, after one untimed run per setting. Throughput counts answer tokens (up to the end-of-text token) per second; intervals are 95% t-intervals over requests or batches.

![Two-panel chart against passes for a 128-token canvas (16, 32, 64, 128). Top: accuracy of the diffusion conversion with blocks of 32 rises from 8% at 16 passes to 36%, 65% and 83% at 128, with 95% Wilson intervals; the confidence-threshold sampler scores 82% at about 76 passes; the autoregressive Qwen3-0.6B line sits at 92% (85 to 96%). Bottom: answer tokens per second. At batch 1 diffusion falls from 209 at 16 passes to 100, 49 and 24 at 128, the threshold sampler 42, against 33 for autoregressive. At batch 16 diffusion falls from 431 to 206, 101 and 50, the threshold sampler 60, against 360 (288 to 432) for autoregressive.](/diagrams/n05-steps.svg "Accuracy and speed against passes. Qwen3-0.6B diffusion conversion vs the original autoregressive Qwen3-0.6B, RTX 4060 Laptop GPU, eager PyTorch.")

At batch 1 the autoregressive model wrote 32.7 tokens per second (32.2 to 33.3). Diffusion at one token per pass was slower, 23.7 (22.7 to 24.7): each pass cost a little more, and it filled 128 positions to keep about 109. It pulled ahead only by committing more per pass: 41.7 (38.4 to 45.1) with the threshold at the same accuracy, 49.2 at 64 passes, 100 at 32.

At batch 16 the order flipped. The autoregressive model reached 360 tokens per second (288 to 432), eleven times its batch-1 speed, because sixteen answers shared each step. Diffusion at most doubled, to 50.2 at 128 passes and 59.7 with the threshold; a 128-pass batch took 272 ms per pass against 36 ms at batch 1, the arithmetic wall of Step 4. Only the 16-pass setting, with 8% right, beat autoregression.

Neither model came near the hardware limits. In eager PyTorch each pass cost 30 to 36 ms at batch 1, six to eight times the 4.7 ms weight-read time, so fixed overhead set the pace and pass counts predicted the result. That flatters diffusion: a tuned engine would shrink the autoregressive step most and could erase the threshold sampler's 1.28× lead.

### What this does and doesn't say

This is one third-party 0.6B conversion, 100 easy problems and a sampler written for this article. It shows that at this scale each saved pass costs accuracy fast, and that any speed gain depends on batch size and on how slow the autoregressive loop is. It says nothing direct about DiffusionGemma (25.2B parameters), LLaDA2.0-flash (100B) or Mercury (size unpublished), trained far longer and served by tuned engines. Decoding was greedy, so reruns repeat the text and the intervals cover only item-to-item variation. The items and answer key were written by the AI writing agent and graded by a script, with no human review.

## What isn't shown yet

- No like-for-like speed test across vendors exists, and none reports the batch sizes a busy server runs, where Google itself expects the advantage to fade. LLaDA2.0's text names neither GPU nor batch size.
- Quality at frontier scale is measured only by the labs. Google's card is frank about the gap to Gemma 4 (19.2 points on AIME 2026, 8.0 on LiveCodeBench v6), but no independent matched comparison exists, and Mercury 3's claim to beat GPT-6 Luna and Claude Haiku 5.5 rests on Inception's own choice of benchmarks.
- Gemini Diffusion and Mercury have no papers detailed enough to reproduce; Mercury's report gives its training only as "on the order of trillions of tokens" (§2.1).
- The approximate caches rest on similarity plots, and Fast-dLLM tests them on four benchmarks with no long or multi-turn work.
- The reversal and planning wins (LLaDA's 496 poem pairs, Dream's Sudoku) come from the papers' own small task sets and are not replicated here.

## In the real world

Every speed here is the vendor's or authors' own, not reproduced and not comparable across bullets.

- Gemini Diffusion (Google DeepMind, May 2025), an experimental demo: 1,479 tokens per second "excluding overhead" ([page](https://deepmind.google/models/gemini-diffusion/)); level with Gemini 2.0 Flash-Lite on HumanEval (89.6% vs 90.2%), behind on GPQA Diamond (40.4% vs 56.5%). No weights or paper.
- Mercury (Inception): 1,109 tokens per second for Mercury Coder Mini in the [2025 report](https://arxiv.org/abs/2506.17298), on Inception's own H100 engine against cloud-provider medians for other models (Tab. 1, §3.2); 1,009 for the reasoning model [Mercury 2](https://www.inceptionlabs.ai/blog/introducing-mercury-2) (February 2026, Blackwell GPUs); 1,068 for [Mercury 3](https://www.inceptionlabs.ai/blog/introducing-mercury-3) (October 19, 2026). Closed weights, self-graded.
- LLaDA2.0 and LLaDA2.1 (inclusionAI, Apache 2.0): 16B and 100B mixture-of-experts models (MoE: each token uses a few of many sub-networks). LLaDA2.0-flash reports 535 tokens per second against 256 and 237 for two autoregressive peers (§7.3); LLaDA2.1, 892 on HumanEval+ (Tab. 3).
- Dream 7B (University of Hong Kong and Huawei Noah's Ark Lab, Apache 2.0): 81.0% on Sudoku against 21.0% for Qwen2.5 7B, base models, 8-shot (Tab. 1).
- DiffusionGemma (Google DeepMind, June 10, 2026): a 25.2B MoE with 3.8B active, under Apache 2.0 (its license link opens the Apache text, not the older Gemma Terms of Use). The [launch post](https://blog.google/innovation-and-ai/technology/developers-tools/diffusion-gemma-faster-text-generation/) claims 1000+ tokens per second on an H100 and 700+ on an RTX 5090, says quality "is lower than standard Gemma 4", and warns that busy cloud serving "can result in higher serving costs."
- Nemotron-Labs-Diffusion (NVIDIA, 3B to 14B, early 2026, under NVIDIA's own open-model license): 850 tokens per second for the 8B model at one user on a GB200, against 253 in autoregressive mode and 360 with EAGLE-3 speculative decoding.

> **Update, November 29, 2026.** After this part's publication date, [arXiv 2611.32223](https://arxiv.org/abs/2611.32223) (v1, November 24; Beihang, Hong Kong and Peking universities; accepted at DATE 2027) found a use unrelated to speed: noisy analog in-memory chips. With linear layers on a 16-chip analog cluster, GSM8K fell from 0.748 to 0.512 for Llama-3-8B but only from 0.702 to 0.628 for LLaDA-8B at 256 passes (Tab. I), and LLaDA's loss shrank from 40.4% at 64 passes to 3.9% at 512 (Tab. II). The authors credit delayed commitment: an uncertain token stays masked until more context is fixed. It is one pair of checkpoints with different few-shot prompts.

## Common misconceptions

- **"Diffusion models write the whole answer in one step."** They write it in passes, from 15 to 20 tokens per pass for DiffusionGemma down to one per pass in LLaDA's best-quality setting, and fewer passes cost quality.
- **"Diffusion LMs are faster than autoregressive models."** They use a GPU better when it would sit idle waiting on memory: one user, small batches. Google says the advantage fades in busy serving, and every vendor speed above is at one user or on the vendor's own engine.
- **"A diffusion LM is just BERT."** Both predict masked tokens with two-way attention, but BERT hides a fixed 15% and can't write text. Masked diffusion trains on every masking level with a 1/t weight, which makes it a generative model that writes from a blank canvas.

## Key takeaways

- A diffusion language model fills a canvas of mask tokens over several passes, confident tokens first; for text, the noise is masking.
- Passes are a new dial. More tokens per pass means more errors from tokens chosen side by side; in the laptop demo, going from 1 to 8 tokens per pass took accuracy from 83 to 8 out of 100.
- Two-way attention breaks the KV cache, and blocks, approximate caches and self-speculation bring it back.
- The speed advantage is real when one user leaves the GPU idle and fades as the batch grows. On the laptop, the threshold sampler beat autoregression by 1.28× at one user, while scoring 82 against the original's 92, and lost by about 6× at sixteen.
- Every headline speed so far is a vendor's own number, and the one vendor with a matched quality table, Google, shows its diffusion model well behind its autoregressive one.

## What's next

Diffusion spreads one model's work across many tokens at once. Part 6 spreads work across many models: hundreds of AI agents writing code in one shared git repository, with branches, merges and conflicts, and the question of when more agents beat one.

## Further reading

- [Large Language Diffusion Models (Nie et al., arXiv 2502.09992, v3 2025)](https://arxiv.org/abs/2502.09992): LLaDA, the 8B masked diffusion model trained from scratch; objective, remasking ablations, speed and memory in App. B.
- [Simple and Effective Masked Diffusion Language Models (Sahoo et al., arXiv 2406.07524, v2 2024)](https://arxiv.org/abs/2406.07524): MDLM, the simplified masked objective most later models use.
- [Block Diffusion (Arriola et al., arXiv 2503.09573, v3 2025)](https://arxiv.org/abs/2503.09573): BD3-LM, causal between blocks and diffusion inside them, with an exact KV cache.
- [Fast-dLLM (Wu et al., arXiv 2505.22618, v3 2025)](https://arxiv.org/abs/2505.22618): approximate KV caches and confidence-threshold unmasking for LLaDA and Dream.
- [Dream 7B (Ye et al., arXiv 2508.15487, v1 2025)](https://arxiv.org/abs/2508.15487): converting an autoregressive model into a diffusion model.
- [LLaDA2.0 (arXiv 2512.15745, v2 2025)](https://arxiv.org/abs/2512.15745) and [LLaDA2.1 (arXiv 2602.08676, v3 2026)](https://arxiv.org/abs/2602.08676): scaling to 100B by conversion, then token editing.
- [DiffusionGemma model card](https://huggingface.co/google/diffusiongemma-26B-A4B-it) and [launch post (Google, June 2026)](https://blog.google/innovation-and-ai/technology/developers-tools/diffusion-gemma-faster-text-generation/): architecture, sampler settings and the quality gap to Gemma 4.
- [Gemini Diffusion (Google DeepMind)](https://deepmind.google/models/gemini-diffusion/) and [Mercury (Inception Labs, arXiv 2506.17298, v1 2025)](https://arxiv.org/abs/2506.17298): the two commercial diffusion LMs and how their speeds were measured.
- [Nemotron-Labs-Diffusion model card (NVIDIA)](https://huggingface.co/nvidia/Nemotron-Labs-Diffusion-8B): one model that runs as autoregressive, diffusion or self-speculative.
- [Beyond Autoregression: Diffusion Language Model is All Analog In-Memory Computing Need (Feng et al., arXiv 2611.32223, v1 2026)](https://arxiv.org/abs/2611.32223): diffusion LMs on noisy analog hardware.
- [dLLM: Simple Diffusion Language Modeling (Zhou et al., arXiv 2602.22661, v1 2026)](https://arxiv.org/abs/2602.22661): the open framework behind the small model used in the demo.
