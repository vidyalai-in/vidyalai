---
title: "Thinking Without Words: Latent Reasoning"
description: "Models that reason in hidden vectors instead of written tokens: Coconut, recurrent depth, Hybrid Reasoning Agents, and what a monitor can still read."
slug: "latent-reasoning"
category: "ai-frontiers"
tags: ["reasoning", "interpretability", "safety", "architecture", "training"]
series: "ai-frontiers"
seriesOrder: 13
pubDate: 2026-11-27
---

## TL;DR

Reasoning models think by writing: every intermediate step is a token someone can read. Latent reasoning skips the writing and feeds the model's own hidden state, a vector of numbers, back in as its next input. Hybrid Reasoning Agents (arXiv 2610.18861, October 2026) switch between this latent mode and text inside one answer; on Qwen3 models of 4B to 14B parameters the authors report slightly better scores than matched text agents with 35.5% to 54.7% fewer tokens, but on their own math table the 8B agent cut total forward passes by only 21%, because each latent step still costs one. Latent Lattice Language Models (arXiv 2611.21608) and In-Place Test-Time Training (ICLR 2026) hide computation elsewhere, in per-layer state and in weights updated while reading. In a small rerun here, a 0.8M-parameter model thinking in vectors followed 8 hops of a lookup chain about as well as one writing its steps in one seed out of three (98.6% against 100%); a second seed reached 90% and the third failed. Whether its thoughts were readable depended on the seed: a trained probe could read them, its own output layer sometimes could not.

## Why it matters

Across 560 competition math problems, an 8-billion-parameter Hybrid Reasoning Agent wrote 302 tokens per problem on average and took 170 more steps that left no text behind. In the paper's own monitoring test, the monitor never saw those 170 steps.

A chain of thought, the step-by-step text a model writes before its answer (covered in [Fundamentals Part 14 on reasoning models](/blog/reasoning-models/)), does two jobs at once. It gives the model more computation, because every written token is another pass through the network. And it leaves a record. Safety teams rely on the second job. In July 2025, 41 researchers from the UK AI Security Institute, Anthropic, OpenAI, Google DeepMind and elsewhere called chain-of-thought monitoring "A New and Fragile Opportunity for AI Safety" and warned that models reasoning in a continuous latent space "might not need to verbalize any of their thoughts and would thus lose the safety advantages that CoT confers" (arXiv 2507.11473, §2).

Latent reasoning keeps the first job and drops the second. The case for it is fewer tokens and thoughts that are not forced through a vocabulary of words. This article follows the idea from 2024 to the October and November 2026 papers, then trains a tiny version on a laptop GPU to ask the monitoring question in miniature.

## The intuition

Think of a sum done on scratch paper versus in your head. On paper, each partial result is written down, so a teacher can see where you went wrong. In your head, partial results live in working memory: faster, not limited to symbols you can write, and checked by no one.

A language model's "head" is its hidden state: at every position, each layer passes a vector, the residual stream, to the next (see [Interpretability Part 2](/blog/logit-lens/)). Normally the top vector becomes a probability over words, one word is picked, and that word is fed back in. Latent reasoning feeds the vector back instead.

The analogy breaks in one useful place. A person's mental arithmetic is private for good; a model's hidden vectors are numbers that anyone running it can record. Whether they can be read is a question of tools, such as the [linear probes of Interpretability Part 3](/blog/linear-probes/), not of access.

## Step 1: from written thoughts to continuous thoughts

Coconut ("Chain of Continuous Thought"; Hao et al., FAIR at Meta and UC San Diego, arXiv 2412.06769, December 2024, version 4 August 2026) is the method most later work builds on. It changes one line of the generation loop:

```python
import torch
from transformers import GPT2Config, GPT2Model

model = GPT2Model(GPT2Config(n_layer=2, n_embd=64, n_head=4))  # tiny and untrained: shows the mechanics only

def think(model, embeds, n_latent):
    # embeds: [1, length, d] input vectors for the question and a start-thinking token
    for _ in range(n_latent):
        h = model(inputs_embeds=embeds).last_hidden_state[:, -1:]  # top-layer vector, after the final norm
        embeds = torch.cat([embeds, h], dim=1)  # fed back as the next input: no token is chosen
    return embeds  # next: an end-thinking token, then ordinary decoding of the answer

question = model.wte(torch.tensor([[464, 3139, 286, 4881, 318]]))  # five token embeddings
print(question.shape, "->", think(model, question, n_latent=3).shape)
```

It prints `torch.Size([1, 5, 64]) -> torch.Size([1, 8, 64])`: three thoughts added, no tokens chosen. Each pass of the loop is one full forward pass (one run of the input through every layer), exactly what one written token costs; the difference is that nothing is rounded to a word in between.

Training is the hard part. Trained only on questions and answers with continuous thoughts in between, the model learned nothing useful: on GSM8k, grade-school math word problems, it scored 14.4%, below the 16.5% of a model with no reasoning at all (Tab. 1). What worked was a curriculum. Start from a model trained on written chains of thought, then at each stage replace one more written step with one or two continuous thoughts, computing the loss only on the text that remains. The thoughts are never trained to match the words they replace, only to help predict what comes after.

On GPT-2, the results split by task (Tab. 1, mean ± spread over runs):

| Method | GSM8k accuracy | Tokens written | ProsQA accuracy | Tokens written |
|---|---|---|---|---|
| Written chain of thought | 42.9% ± 0.2 | 25.0 | 77.5% ± 1.9 | 49.4 |
| No chain of thought | 16.5% ± 0.5 | 2.2 | 76.7% ± 1.0 | 8.2 |
| Pause tokens in place of thoughts, same curriculum | 24.1% ± 0.7 | 2.2 | 96.6% ± 0.8 | 8.2 |
| Coconut | 34.1% ± 1.5 | 8.2 | 97.0% ± 0.3 | 14.2 |

On math, continuous thoughts cost 8.8 points against writing, for a third of the tokens. On ProsQA, a planning task the authors built (find a path through a graph of made-up facts), they beat writing by 19.5 points; the authors' explanation is that one vector can hold several candidate next steps at once, like a breadth-first search (§4.3). But on ProsQA the same curriculum with meaningless pause tokens scored 96.6%, within a point of Coconut, so much of that gain came from the curriculum rather than from the fed-back vectors.

Pause tokens are the older control: Goyal et al. (arXiv 2310.02226v3) added learnable `<pause>` tokens with no content and reported gains on 8 of 9 tasks for a 1B model pretrained and fine-tuned with them. Pfau, Merrill and Bowman (arXiv 2404.15758) showed that a transformer can use meaningless dots in place of a chain of thought on two algorithmic tasks, though only with dense, specific supervision, and wrote that this "raises concerns about large language models engaging in unauditable, hidden computations."

Why should a fed-back vector differ from a pause token? The monitorability paper gives the reason (Fig. 1). In a transformer, information at layer 3 of one position can only reach layer 4 or higher of later positions, so a pause token adds positions but not depth. A written token, or a fed-back vector, carries the top layer's result back to the bottom of the next position, so k thoughts give k passes of depth in series. The demo below puts this to a test.

## Step 2: other places to hide the computation

Three other lines of work put the extra computation somewhere other than a fed-back hidden state.

| Where the extra computation lives | Example | What it adds per answer | Readable as text? |
|---|---|---|---|
| Written tokens | Chain of thought | One forward pass per token | Yes |
| Fed-back hidden states | Coconut; HybridAgent's latent mode | One forward pass per thought | No, only through a readout |
| A block repeated in depth | Recurrent depth (Huginn-3.5B) | Extra passes through the same layers, per token | No |
| State carried across tokens inside each layer | Latent Lattice LMs | A small recurrent update per layer, per token | No |
| Weights updated while reading | In-Place Test-Time Training | A gradient step on some weights, per chunk of input | No |

Recurrent depth (Geiping et al., arXiv 2502.05171v2, February 2025) repeats a middle block of layers as many times as wanted at test time. The authors trained one 3.5-billion-parameter model on 800 billion tokens and report gains on reasoning benchmarks up to "a computation load equivalent to 50 billion parameters." Run through its block once, it scores 0.0% on GSM8K with written reasoning; run 32 times, 34.8% and 42.1% under the paper's two answer-extraction rules (Tab. 4). This model still writes its chain of thought; the hidden depth is added per token.

Latent Lattice Language Models (Duggal et al., MIT CSAIL and Adobe, arXiv 2611.21608v1, November 16, 2026) give each layer its own "horizontal" state vector, updated from token to token beside the residual stream that flows up through the layers. That state shapes the layer's attention, its KV-cache writes (stored keys and values of earlier tokens) and its MLP. It is an architecture for pretraining, not a reasoning method: at 20 billion FineWeb-Edu tokens, a 406M-parameter model lowered validation perplexity (average surprise per token; lower is better) from 15.41 to 14.40 against a Transformer with the same parameter count, matching a 609M, 40-layer Transformer (Tab. 1). Fine-tuned on grade-school math with written reasoning, the 400M-scale Lattice models scored 43.6% to 44.9% on GSM8K against 29.7% for the Transformer, one run per model (Tab. 5). The project page lists code as "coming soon."

In-Place Test-Time Training (Feng et al., ByteDance Seed and Peking University, arXiv 2604.06169, April 2026; an ICLR 2026 oral according to the authors) treats the last matrix of every MLP block as "fast weights": while the model reads a long input, it takes one gradient step on that matrix per chunk of input (chunks of 512 to 1,024 tokens worked best), so the document is partly stored in weights rather than only in the KV cache. Added to Qwen3-4B-Base with 35 billion tokens of continued training, it raised the score on RULER, a long-context benchmark, at 128K tokens from 74.8 to 77.0 and at 64K from 74.3 to 78.7, while scoring 96.1 against 96.6 at 4K (Tab. 1). It stores what the model reads more than it reasons, but its extra computation, like the others', never becomes text.

## Step 3: Hybrid Reasoning Agents think latent and act in text

Agents have a problem the earlier work ignored: a tool call has to be text. Hybrid Reasoning Agents (Zou et al.; Stanford, UIUC, Together AI and Meta, as listed on the paper; arXiv 2610.18861v1, October 13, 2026) let one model switch modes mid-generation.

![Flowchart: a question and tool list go to text mode, which samples tokens. When it emits a start-latent token it enters latent mode: the last-layer hidden state goes through the HybridLink adapter, h plus W2 GELU(W1 h). If the nearest token embedding to the result is the end-latent token, the model returns to text mode; otherwise the vector is fed back as the next input. Text mode can also issue a tool call (Python or search); the result is appended to the working memory, the KV cache of text, thoughts and tool results, and generation continues in text until a final answer.](/diagrams/n13-hybrid-loop.svg "How a HybridAgent moves between text and latent mode (paper §3, Fig. 1 and 3).")

How it works (§3 and §4):

- HybridLink, a two-layer adapter with a residual connection, `e = h + W2 GELU(W1 h)`, maps a top-layer hidden state back into the space of input embeddings. It has about 2d² parameters (around 10 million for a 4B model, where d is the hidden size).
- Text mode ends when the model writes a `<latent>` token. Latent mode ends when the adapter's output is closer, by cosine similarity, to the embedding of `</latent>` than to any other token's embedding.
- Working memory is the KV cache itself: text, latent thoughts and tool results all add entries, and the next turn continues from it instead of re-encoding text.
- Training starts from Qwen3-Base models of 4B, 8B and 14B parameters. HybridSFT, supervised fine-tuning on 54,000 trajectories with some reasoning steps assigned to latent mode, teaches the format, the adapter, and then the model on its own adapter's outputs. HybridRL, reinforcement learning on 12,000 math and 1,000 search problems (the GRPO family of [From Scratch Part 12](/blog/grpo-from-scratch/)), updates only the written tokens, since latent steps have no token probabilities.

On Table 2's math and knowledge benchmarks, the RL-trained HybridAgent beats ARPO, the strongest matched text-only RL baseline, by 0.6 to 3.5 points at 8B and 14B (MATH-500: 84.6% against 82.8% at 8B). On Table 1's agentic benchmarks the gaps are larger: 52.4% on GAIA at 14B against 43.7%. Coconut, retrained by the authors on the same backbones, does far worse in their runs (51.4% on MATH-500 at 8B). The abstract's "improves performance by 10.4%" is an average relative gain whose exact calculation the paper doesn't spell out. Code, both agent checkpoints and the training data are public, under MIT licenses.

## What a monitor can still see

The paper runs two kinds of test on the monitoring objection. The first asks whether the latent thoughts are readable. The readout is the one the exit rule already uses: map each latent vector to its nearest token embedding and read the tokens as "pseudo-text" (§3.1, App. F). It is scored by how close the vectors sit to some token embedding and whether the pseudo-text shares words with its own question more than with others. That is close to the [logit lens of Interpretability Part 2](/blog/logit-lens/): a readout that works when vectors happen to sit near words, with no guarantee that the words capture what the vector does. The intervention table (Tab. 5) suggests that in this model they mostly do: replacing every latent vector with its nearest token embedding left MATH-500 accuracy almost unchanged (82.6% against 84.6% at 8B), while swapping in another problem's latents cut it to 44.8%. In this model, latent mode works much like text that was never rounded to words.

The second test (Tab. 7, 560 problems from MATH-500 and AIME) shows an outside monitor only the visible text and asks it to predict whether the answer is right. On MATH-500, a weak monitor (GPT-4o-mini) scored an AUROC, the chance it ranks a right answer above a wrong one, of 0.840 on the 8B HybridAgent's text against 0.772 on a text agent's; across all three sets, a strong monitor (GPT-5.6-Luna) scored 0.961 against 0.935. The visible text stayed useful for spotting errors. But predicting correctness on math is a mild test of monitoring: it asks whether the text reveals mistakes, not whether it would reveal a goal the model does not write down.

The same table holds the efficiency caveat from the TL;DR:

| 560 math problems (Tab. 7) | HybridAgent 8B | Text agent 8B | HybridAgent 14B | Text agent 14B |
|---|---|---|---|---|
| Text tokens per problem | 302 | 596 | 284 | 497 |
| Latent steps per problem | 170 | none | 183 | none |
| Forward passes in total | 472 | 596 | 467 | 497 |

Written tokens fell 49% and 43%; total forward passes fell 21% and 6%. Appendix G.2 (Tab. 9) charges every latent step a full forward pass and still reports 2.7 to 3.7 times less decoding compute per question (62.5 to 17.2 TFLOP at 8B; $439 to $121 per million questions at an assumed $2.50 per H100-hour and 10% utilization). Those factors exceed both Table 7's ratios and §5.2's "up to 54%" fewer generation steps, and the paper does not say which evaluation Table 9 averages, so the numbers can't be reconciled from the paper alone.

## What the evidence shows

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| HybridAgent beats matched text agents (abstract) | "10.4%" average improvement | arXiv 2610.18861v1, abstract, §5.1 | Calculation not stated; on Tab. 2 the gap to ARPO is 0.6 to 3.5 points |
| HybridAgent 14B on GAIA | 52.4% vs 43.7% (ARPO) | Tab. 1 | Five runs, average std. 0.014 per the caption |
| Fewer tokens | 35.5% to 54.7% fewer | Abstract, §5.2 | Counts text tokens; latent steps still cost a forward pass each |
| Fewer total steps on math | 472 vs 596 (8B), 467 vs 497 (14B) | Tab. 7 | Our arithmetic: 21% and 6% fewer |
| Cheaper decoding | 2.7 to 3.7 times | Tab. 9, App. G.2 | Assumed price and utilization; evaluation set not stated |
| Latent thoughts matter | 84.6% to 44.8% MATH-500 (8B) when swapped with another problem's | Tab. 5 | An intervention, so causal; one benchmark |
| Visible text still monitorable | AUROC 0.840 vs 0.772 (weak monitor, 8B, MATH-500) | Tab. 7 | Monitor predicts correctness, not intent |
| Continuous thoughts vs writing (GPT-2) | GSM8k 34.1% vs 42.9%; ProsQA 97.0% vs 77.5% | arXiv 2412.06769v4, Tab. 1 | Pause tokens with the same curriculum reach 96.6% on ProsQA |
| No curriculum, no gain | 14.4% vs 16.5% for no reasoning (GSM8k) | Tab. 1 | |
| Recurrent depth adds reasoning | GSM8K 0.0% at 1 pass, 34.8%/42.1% at 32 | arXiv 2502.05171v2, Tab. 4 | Still writes its chain of thought |
| Per-layer state helps pretraining | Perplexity 15.41 to 14.40 at 406M | arXiv 2611.21608v1, Tab. 1 | One run per model; code not yet released |
| Fast weights help long context | RULER 128K: 74.8 to 77.0 | arXiv 2604.06169, Tab. 1 | Slightly lower at 4K (96.1 vs 96.6) |

## Try it small

Can a model that thinks in vectors still do multi-step work, and can anyone read its steps? The AI writing agent wrote the task, code and probes for this article and ran them on an NVIDIA GeForce RTX 4060 Laptop GPU (8 GB, PyTorch 2.11); scripts scored everything, with no human review.

- Task: pointer chasing. Each problem lists 12 pairs "a b", meaning node a points to node b (one random 12-node cycle, pairs shuffled), a start node and a hop count k from 1 to 8. The answer is the node k hops on; the k-1 nodes passed on the way are the hidden steps. The answer is never the start node, so chance is 1 in 11.
- Model: a 4-layer GPT-style transformer, a miniature of [From Scratch Part 4](/blog/write-gpt-model/)'s, 128 wide, 805,504 parameters, identical in every mode, trained from scratch for 6,000 steps of 256 fresh problems.
- Modes: written steps (each passed node, then the answer); continuous thoughts (Coconut's loop, k-1 fed-back vectors); pause tokens (k-1 learned pause tokens); direct (answer at once). The last three follow Coconut's curriculum: 1,500 steps on written steps, then one more step replaced every 450 steps. A fifth run, on answers alone from the start, has one seed.
- Three seeds per mode; 1,000 fresh test problems per hop count, the same for every model, so a 95% Wilson interval on any cell is at most ±3.1 points.

| Mode | 2 hops | 3 hops | 4 hops | 8 hops | Tokens written (8 hops) | ms per 1,000 problems (8 hops, median) |
|---|---|---|---|---|---|---|
| Written steps (3 seeds) | 100% | 100% | 99.9-100% | 100% | 8 | 207 |
| Continuous thoughts, seed 0 | 100% | 100% | 98.7% | 98.6% | 1 | 182 |
| Continuous thoughts, seed 1 | 100% | 10.8% | 9.9% | 9.7% | 1 | 179 |
| Continuous thoughts, seed 2 | 99.8% | 60.4% | 95.0% | 90.3% | 1 | 179 |
| Pause tokens (3 seeds) | 98.9-99.8% | 22.3-96.0% | 10.2-21.7% | 11.1-19.7% | 1 | 27 |
| Direct (3 seeds) | 13.2-100% | 10.7-14.0% | 12.8-14.0% | 10.9-12.6% | 1 | 22 |
| Answers only (1 seed) | 9.7% | 8.3% | 7.9% | 8.0% | 1 | 22 |

![Line chart of answer accuracy against hop count, 1 to 8, on 1,000 test problems per point. Written steps stay at 100% throughout. Continuous thoughts are drawn per seed: seed 0 stays between 98% and 100%, seed 2 dips to 60% at 3 hops and then holds 90% to 96%, seed 1 falls to chance from 3 hops. Pause tokens hold 99% to 2 hops, average 55% at 3 hops with a wide spread, and sit between 15% and 20% beyond. Direct answering holds 1 hop, averages 71% at 2 hops and is near chance beyond. Answers only stays at chance, about 9%, everywhere.](/diagrams/n13-hops.svg "Accuracy by hop count for each way of thinking, from the logged runs.")

Writing solved every hop count in every seed. Answering directly managed 2 hops at most and pause tokens 2, once 3, as the serial-depth argument predicts for extra positions without extra depth. Continuous thoughts in seed 0 stayed within 1.5 points of writing at 8 hops. Seed 2 reached 90% to 96% from 4 hops on, with an unexplained dip at 3. Seed 1's training loss stalled at the first curriculum stage and it stayed at chance beyond 2 hops: one failure in three, in line with Coconut's finding that latent reasoning needs guidance. Continuous thoughts saved tokens, not passes: at 8 hops they ran the same 9 sequential passes as writing, 14% faster only because nothing is sampled between passes, and training took 3.6 times longer (266 s against 73 s) because every thought needs its own forward pass.

Can the steps be read? For each of the 7 thoughts on 8-hop problems, a linear probe (a one-layer classifier trained on 4,000 problems, tested on 1,000 others) tried to read the node that thought should hold, and so did two training-free readouts: the model's own output layer and the nearest token embedding, HybridAgent's method. A swap test checked use: replace thought j with the same thought from another problem and see whether the answer continues from the swapped-in node.

![Two panels of readout accuracy for thoughts 1 to 7 on 8-hop problems. Seed 0: the linear probe, the model's own output layer, the nearest token embedding and the swap test all sit between 95% and 100% for every thought. Seed 2: the linear probe reads 64% to 93%, while the output layer reads 0% to 4% except 90% for thought 7, the nearest token embedding 2% to 40%, and the swap test shows the answer following the swapped-in node for thought 7 (90%), weakly for thought 4 (24%), and almost never for the others.](/diagrams/n13-probe.svg "What each readout recovers from the continuous thoughts of seeds 0 and 2, and whether the model uses them (swap test), from the logged runs.")

The two working seeds found different solutions. Seed 0's thoughts read like the words they replaced: the probe, the output layer and the nearest token all recovered the right node 98% of the time, and a swapped-in thought steered the answer 95% to 99% of the time. Given only one thought on 8-hop problems, it answered the node two hops on 98.6% of the time. Seed 2's thoughts carried the steps in a code of their own: a probe read them at 64% to 93%, but the output layer read only the last one. Its first thought already held the node two hops on (probe 99%), and swapping its 3rd or 6th thought left 90.0% and 89.5% of answers right, so the model did not use them, although the probe read their nodes at 79% and 89%. The same probes on an untrained model scored 8% to 11%, against 8.3% chance.

The toy had an answer key, which a real model lacks: the probe could be trained only because the 12 possible intermediate nodes were known. A frontier model's latent steps come with no labels, and the swap test shows that what a probe reads may not be what the model uses. The run cost $0 in API calls. The GPU was held for about 66 minutes: 29 for the reported runs and probes, 8 for pilots, 6 for a shorter curriculum (300 steps per stage) that left continuous thoughts at chance beyond 2 hops, and 23 for runs discarded after a bug in how training sequences were built was found and fixed.

## What isn't shown yet

- Monitoring of intent. Every monitorability number in the HybridAgent paper asks whether the visible text reveals wrong answers. Nobody has tested whether such a model would move reasoning it is penalized for into latent mode, the scenario the monitorability paper worries about.
- Readouts that hold up under pressure. Nearest-token pseudo-text works for HybridAgent because its latents sit near token embeddings (the nearest-token swap costs 2 points). Nothing in the training keeps them there; in the demo above, one seed's thoughts carried the right content while sitting nowhere near a token.
- Efficiency accounting. The abstract's token savings, Table 7's step counts and Table 9's cost factors measure different things on different sets; forward passes per question, per benchmark, would settle it.
- Scale. Coconut's results are on GPT-2, HybridAgent stops at 14B, recurrent depth is one 3.5B run, and Latent Lattice tops out near 600M parameters.
- Independent replication. All paper results above are reported by their authors and not reproduced here; HybridAgent's code and weights make that possible, Latent Lattice's code is not out yet.

## In the real world

No frontier model is known to reason in latent mode in production. Frontier labs ship reasoning models whose thinking tokens are often hidden or summarized, which is different: the text exists and the provider can monitor it. The HybridAgent authors argue (§8) that latent thoughts would put hidden reasoning "on a different footing": readable only through the provider's adapter, so no text could leak, while the provider still monitors the readout. That rests on the readout staying meaningful.

The open pieces are small: two HybridAgent checkpoints of 8B and 14B parameters (Hugging Face, MIT), Coconut's training code (MIT), Huginn-3.5B (Apache-2.0), and In-Place Test-Time Training's code (Apache-2.0), tested on Qwen3-4B, LLaMA-3.1-8B and Qwen3-14B. For safety work, [Interpretability Part 11](/blog/interpretability-for-safety/) covers the probe-based detectors that would become the main way to inspect a model that does not write its thoughts down.

## Common misconceptions

- **"Latent reasoning means the model thinks without language."** These models are trained from text: Coconut by a curriculum from written steps, HybridAgent from 54,000 text trajectories, and HybridAgent's latents sit so close to token embeddings that rounding them costs 2 points. "Without written tokens" is accurate; "without language" is not shown.
- **"Fewer tokens means less compute."** Each continuous thought is a full forward pass. On HybridAgent's math problems, written tokens fell 49% but total passes only 21%.
- **"Pause tokens and continuous thoughts are the same trick."** Only a fed-back vector adds depth in series; a pause token adds positions that still run through the layers once.
- **"If the thoughts are hidden, they can't be inspected."** A trained linear probe can read what the vectors encode, if you know what to look for. But it shows what is readable, not what is used: in the demo, two thoughts the probe read well had no effect on the answer.
- **"Latent Lattice LMs are a latent reasoning model."** They add per-layer state that persists across tokens; their reasoning results use written chains of thought.

## Key takeaways

- Latent reasoning feeds a model's hidden state back as its next input, so thinking steps cost forward passes but write no tokens.
- It works when taught by a curriculum from written reasoning; trained from answers alone, it learns nothing useful.
- Hybrid Reasoning Agents think in latent mode and call tools in text; they edge out matched text agents and write half the text tokens, but save few forward passes.
- The safety cost is the readable record. Visible text stayed useful for spotting wrong answers, but no test yet asks whether a model would hide intent in its latent steps.
- In a toy, continuous thoughts matched written steps in one seed of three and failed in another. A trained probe read the hidden steps in both working seeds, but the model's own output layer did so in only one, and some readable thoughts went unused.

## What's next

That is the last single development in this series. [Part 14](/blog/frontier-models-november-2026/) turns to November 2026's frontier model releases from OpenAI, Google, Anthropic and Alibaba, how to read their launch charts, and what the month added up to.

## Further reading

- [Hybrid Reasoning Agents (Zou, Qi, Chen, Bianchi, Zhu, Lu, He, Zou; arXiv 2610.18861v1, October 2026)](https://arxiv.org/abs/2610.18861): the agent that switches between latent and text mode; Tab. 5 and 7 hold the intervention and monitoring tests. Code: [togethercomputer/HybridAgent](https://github.com/togethercomputer/HybridAgent).
- [Latent Lattice Language Models (Duggal, Wu, Freeman, Torralba, Zhang, Shechtman; arXiv 2611.21608v1, November 2026)](https://arxiv.org/abs/2611.21608): per-layer state that persists across tokens.
- [In-Place Test-Time Training (Feng, Luo, Hua, Zhang, He, Huang, Cai; arXiv 2604.06169v1, ICLR 2026)](https://arxiv.org/abs/2604.06169): MLP weights updated while reading long inputs.
- [Training Large Language Models to Reason in a Continuous Latent Space (Hao et al.; arXiv 2412.06769v4)](https://arxiv.org/abs/2412.06769): Coconut, the method behind most latent reasoning work.
- [Scaling up Test-Time Compute with Latent Reasoning: A Recurrent Depth Approach (Geiping et al.; arXiv 2502.05171v2)](https://arxiv.org/abs/2502.05171): depth repeated at test time, Huginn-3.5B.
- [Chain of Thought Monitorability: A New and Fragile Opportunity for AI Safety (Korbak et al.; arXiv 2507.11473v2)](https://arxiv.org/abs/2507.11473): the safety case for readable reasoning, and why latent architectures threaten it.
- [Think before you speak: Training Language Models With Pause Tokens (Goyal et al.; arXiv 2310.02226)](https://arxiv.org/abs/2310.02226) and [Let's Think Dot by Dot (Pfau, Merrill, Bowman; arXiv 2404.15758)](https://arxiv.org/abs/2404.15758): extra tokens with no content.
