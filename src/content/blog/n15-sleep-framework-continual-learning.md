---
title: "Can a Model Learn Without Forgetting? Google's Sleep Framework"
description: "How Google's sleep framework writes new knowledge into an LLM's weights, what its numbers show and leave out, and a small test of what stops forgetting."
slug: "sleep-framework-continual-learning"
category: "ai-frontiers"
tags: ["training", "fine-tuning", "memory", "architecture", "evals"]
series: "ai-frontiers"
seriesOrder: 15
pubDate: 2026-12-01
updatedDate: 2026-12-03
---

## TL;DR

Google Research's sleep framework (blog post October 27, 2026; arXiv 2606.03979, first posted in June) gives a language model two phases: a wake phase that takes in new text, and a sleep phase that writes it into the weights. Sleep adds a small new block of parameters, trains only that block to imitate the model as it was, then has the model practice on text it wrote itself. The authors report that a model taught two languages in a row kept both, and that question answering about newly read passages rose from 31.9% to 48.9%. That second gain is 2.2 points over the closest earlier method, SEAL; on the 200-passage version of the test, SEAL's own revised paper reports a higher score than Sleep's, with a different training setup. No code or weights were found, and the results table gives no intervals. A small test here on a 135M-parameter model is not a replication: it has no router, the part of Google's design that picks which blocks handle each input, so every block affects every answer. In that simplified setup, new blocks alone kept 14% of older facts, and adding rehearsal on text the model wrote itself kept 77% to 99%, with twice as much text per training step.

## Why it matters

Teach a small model 40 made-up facts on Monday and 40 more on each of the next three days, and by Thursday it recalls 5% of Monday's, the score of a blind guess. That is the plain-training result in the test further down, and its name is catastrophic forgetting: learning something new overwrites something old.

Forgetting is one reason the model you talk to has a knowledge cutoff. Its weights, the numbers set during training, stay fixed after release. Anything you tell it lives in the context window, the text it can see at once, and is gone when the session ends. Assistants work around this by storing notes outside the model and pasting them back in, as in [long-term memory for an assistant](/blog/long-term-memory-assistant/).

[Part 9](/blog/llms-rewrite-own-weights/) covered a model that edited its own weights by writing code, with no training. The sleep framework trains, with gradients, distillation and reinforcement learning, and its goal is to keep learning new things for good without losing the old ones. [Part 11](/blog/self-improving-agents/) looked at the same problem for agents whose weights never change.

## The intuition

Think of a clerk with a small desk and a large filing room. During the day, papers pile up on the desk. At night the clerk opens a new drawer, writes a summary of the day into it, clears the desk, and then rehearses: pulls out old files, mixes them with the new ones and quizzes themselves.

The desk is the model's fast memory, the drawer is a block of new parameters, and the quiz is what the paper calls dreaming. The analogy breaks at the drawer. Filing a sheet in a new drawer can't change what the old drawers say. In a neural network, every active block adds to the same answer, so a new block can change the answer to an old question even when no old number moved.

## How a sleep cycle works

The paper builds on Nested Learning (arXiv 2512.24695, with Behrouz and Mirrokni among its four authors), which arranges a model's layers as a chain of memories that update at different speeds. Attention over the context is the fastest and forgets everything when the context ends. After it come MLP blocks (the per-token layers that hold much of a model's stored knowledge) that update often, rarely, or almost never. Hope is the architecture built that way.

![Flowchart of one sleep cycle. Wake: fast memory takes in new input. Consolidate: unlock a new low-rank expert, distill into it while the rest is frozen, then apply the fast block's update and reset its experts. Dream: write practice text, then reward the dreams that help. An arrow labeled next cycle returns to wake.](/diagrams/n15-sleep-cycle.svg "One sleep cycle, drawn from §3 of the paper. Consolidation and dreaming are the two sleep stages.")

Consolidation runs just before a fast block is about to be overwritten, in three steps the paper calls compute, consolidate and update (§3.3):

1. Compute the fast block's next weights from its accumulated gradients, but don't apply them yet.
2. Add a low-rank expert to the next, slower block. It is a pair of thin matrices, like a [LoRA adapter](/blog/lora-fine-tuning-5k-examples/), that joins the block's [mixture of experts](/blog/mixture-of-experts/). Train only this expert, so that the updated model answers the way the model did before the update.
3. Apply the fast block's update, clear out the fast block's own temporary experts, and switch the new one on.

Existing weights are frozen during step 2, but the fast block's base weights do change in step 3. The new experts are allocated in advance and masked until needed, so the tensors never change shape. Google's post says the model "unlocks pre-allocated" blocks. The paper does not say what happens when they run out.

### Distilling into the new block

Step 2 is distillation, where a student model learns to match a teacher's predictions ([From Scratch Part 13](/blog/distillation-synthetic-data/) builds it). Here both are versions of the same model, and the student is the larger one, which the authors call Knowledge Seeding. The training text comes from the model itself, and part of it is written by the student, so it gets corrected on its own mistakes. A reinforcement learning reward is added: the student finishes a text the teacher started, and is rewarded for matching its meaning and for staying close to its wording.

### Dreaming

In the second stage the model writes practice text about what it read, with a randomly chosen extra expert switched on to mix in unrelated knowledge. It keeps the dreams with the highest gradient-based scores plus a few random ones, trains a separate copy of itself on each, and rewards those whose copy improved on the task. This loop follows SEAL (Self-Adapting Language Models, Zweiger et al., MIT), which has a model write its own training data.

## Why freezing old weights isn't enough

A two-number model shows the weak spot. The old branch learned on day 1 that input `[1, 0]` gives 1. On day 2 a new branch must learn that the similar input `[1, 1]` gives 0. The old branch is frozen, and the two branches' outputs are added.

```python
import numpy as np

old = np.array([1.0, 0.0])             # frozen: learned on day 1
x1, y1 = np.array([1.0, 0.0]), 1.0     # day-1 fact: this input should give 1
x2, y2 = np.array([1.0, 1.0]), 0.0     # day-2 fact: a similar input should give 0

def learn(pairs, steps=2000, lr=0.1):
    new = np.zeros(2)                  # a fresh branch, the only thing that trains
    for _ in range(steps):
        for x, y in pairs:
            new -= lr * ((old + new) @ x - y) * x
    return new

for name, pairs in [("day 2 only", [(x2, y2)]), ("with rehearsal", [(x1, y1), (x2, y2)])]:
    new = learn(pairs)
    print(name, "new branch:", new.round(2), "day-1 answer:", round((old + new) @ x1, 2))
```

Trained on day 2 alone, the new branch becomes `[-0.5, -0.5]`, and the day-1 answer drops from 1 to 0.5 although the old weights never moved. Trained on both, it becomes `[0, -1]`, and both answers are right. The solution that keeps the old fact was available to the new branch both times, and only the rehearsed training asked for it. A teacher that still remembers the old fact can ask for it too. A router that sends each input to the right expert could also help, by keeping the new branch out of old questions.

## What the evidence shows

Every number in this table is the authors' own, not reproduced here. Values marked "chart" were read off a figure.

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Two languages learned in a row, both kept | chrF 23.9 (Manchu) and 38.1 (Kalamang) with three sleep stages; in-context learning fell to 10.1 and 15.4 | Google post, results figure; paper Fig. 5 | At or above the model's own single-language scores, which is not explained |
| Better at learning classes in sequence | 97%, 92% and 89% on CLINC, Banking and DBpedia; Hope without sleep 93%, 84%, 82% | Google post, results figure; paper Fig. 3 | Larger of two Llama models; no intervals |
| Answers questions on passages it read | 31.9% to 48.9% (one passage), 46.2% (200 passages) | Tab. 3 | SEAL is listed at 46.7% and 43.2%; see below |
| Math after sleep, Qwen3-8B | AIME-24 79.2%, AIME-25 69.0%, HMMT-25 46.1% | Tab. 2 | Average over 16 samples per problem; best baseline 76.6%, 68.1%, 45.1%; no intervals |
| Few-shot puzzles (ARC subset) | 80% vs SEAL's 72.5% | Tab. 4, §B.3 | 8 held-out tasks, 5 dreams each |
| Long context up to 10M tokens (BABILong) | about 91% at 10M (chart) | Fig. 6, §B.2 | Fine-tuned; GPT-4 was tested without fine-tuning |
| Cost | Plain fine-tuning is 4x cheaper for the same number of steps, but needs 3.6x to 4.8x the time to reach the same score | §B.5 | No hardware or GPU-hours given |

The SEAL comparison depends on the version. SEAL's first version (June 2025) reported 43.8% on the 200-passage test, close to the 43.2% in the Sleep paper. Its second (September 2025) labels the test as full fine-tuning and reports 58.2% for 200 passages, and 50.6% for self-written text with no reinforcement learning at all. Both are above Sleep's 46.2%. The training setups differ, so this does not show SEAL is better. The Sleep paper, whose early version also dates from September 2025, does not mention the newer number in its July 2026 revision.

Dreaming carries most of the knowledge gain. In Tab. 3, removing dreaming drops the score from 48.9% to 35.7%. That is 13.2 of the 17.0 points gained over the base model.

The math lead is small. AIME-24 has 30 problems, so 2.6 points over the best baseline is less than one problem. The paper says every component helps, but in Tab. 1 removing the semantic reward raises AIME-25 slightly, from 69.0% to 69.2%.

The 10M-token claim names a rival the chart leaves out. Google's post says the method outperformed "strong baselines like GPT-4, and Titans". The text of §B.2 says Titans degrades sharply past 1M tokens, but Fig. 6 plots only Llama with retrieval, Llama 3.1 8B, GPT-4 and Llama with Sleep. The Nested Learning paper does plot Titans (its Fig. 9), and there Hope without any sleep stage is at about 94% at 10M tokens (chart). The two charts use different base models, so they can't be ranked against each other. But nothing in the paper shows that sleep is what makes 10M tokens work.

## Try it small

This test asks a narrower question than the paper's: when a model learns in daily batches, what stops it forgetting, new capacity or rehearsal? The AI writing agent designed, wrote and ran it, and a script scored it, with no human review. It is not a replication: there is no reinforcement learning, no router and no dreaming stage, and the blocks' outputs are summed.

- Model: [SmolLM2-135M](https://huggingface.co/HuggingFaceTB/SmolLM2-135M) (Apache-2.0), its own weights frozen. All learning goes into low-rank branches beside each of its 30 MLP layers.
- Facts: four days of 40 made-up facts each (20 invented people, a home city and a job), written for this article. Each fact appears in two wordings.
- Size: one shared branch of rank 32, or a new branch of rank 8 each day with the earlier ones frozen. By day 4 both hold 1.1 million parameters, 0.8% of the model's.
- Rehearsal: before each new day the model writes 3,072 short texts from three fixed openers such as "The home city of". No stored facts are used, but the openers match the facts' wording, which helps. Each training step then mixes 16 new lines with 16 rehearsal lines, so rehearsal arms see twice the text.
- Sleep-style: a temporary branch learns the day, then a new branch is trained to match the model's predictions on text the model wrote, and the temporary one is dropped. In the one-teacher version the teacher is the model with the temporary branch. In the other, the model from before that day teaches the old facts.
- Training: 300 steps per day per branch, AdamW, learning rate 2e-3. The settings came from one pilot seed that is not in the results, and the second sleep-style version was added after that pilot showed the first one forgetting.
- Score: share of facts whose value is the model's top choice at every token, asked in the question wording. Values come from lists of 20, so a blind guess from the right list gets 5%.

| Method | Days 1 to 3 facts recalled after day 4 | All 160 facts, new wording | Perplexity on web text |
|---|---|---|---|
| Untrained model | 0% | 0% | 22.1 |
| One branch, no rehearsal | 12.8% (5.8 to 17.5) | 24.8% | 46.9 |
| New branch each day, no rehearsal | 14.2% (9.2 to 17.5) | 15.6% | 39.5 |
| Sleep-style, one teacher | 14.2% (10.8 to 17.5) | 18.3% | 39.3 |
| New branch each day, with rehearsal | 77.2% (69.2 to 85.8) | 20.6% | 35.9 |
| Sleep-style, old facts taught by the earlier model | 80.6% (70.0 to 90.0) | 21.2% | 36.1 |
| One branch, with rehearsal | 98.6% (98.3 to 99.2) | 46.5% | 43.4 |
| All four days at once | 100% | 55.4% | 47.3 |

Means over three seeds, with the lowest and highest seed in brackets. Every trained method recalled all 40 day-4 facts. Perplexity (lower is better) is on 200 FineWeb passages of 256 tokens.

![Line chart of the share of 40 day-1 facts still recalled after training on days 1 to 4, mean of three seeds. One branch with rehearsal stays at 100% and ends at 97.5%. Sleep-style training with old facts taught by the pre-wake model falls from 87.5% to 70%, and a new branch with rehearsal from 92.5% to 61.7%. The three methods without rehearsal of old facts, one branch, a new branch each day, and sleep-style with one teacher, start between 90% and 100%, fall to between 12% and 19% on day 2 and end between 3% and 5%.](/diagrams/n15-forgetting.svg "Recall of day-1 facts as later days are learned. Bars show the lowest and highest of three seeds.")

With no router, adding a new branch each day kept no more old facts than training one branch over and over. Rehearsal made the difference in both designs, though those runs also saw twice the text per step, and no run here separates the two effects. Google's version routes each input to some of its experts, which could shield old facts in a way this test can't show.

The one-teacher version shows how consolidation can fail. Its temporary branch learned a new day with no rehearsal, and that alone wiped out the older facts, so the teacher had nothing left to pass on. On day 4, 90% of the texts it wrote were exact training sentences. They covered all 80 sentences of that day and at most 2 of the 240 from earlier days. Letting the model from before that day teach the old facts raised recall to 80.6%. The paper's fast memory works differently, so this says nothing about the paper's own teacher.

Two costs didn't go away. Every method hurt ordinary text, with perplexity rising from 22.1 to between 35.9 and 47.3, because rehearsing made-up facts protects only those facts. And recall in a wording never used in training averaged only 55.4% even for the model that saw everything at once, so much of this is memorized phrasing. The reported runs took about 85 minutes on an RTX 4060 Laptop GPU, with about 40 more for pilots, and no API calls.

## What isn't shown yet

- Google's post says new facts were added "without degrading existing model representations". The paper reports no test of general ability before and after sleep, such as a broad benchmark or perplexity on ordinary text.
- The expansion step is there to prevent forgetting, but the only ablation of it is on math, where removing it costs 1.0 to 1.2 points (Tab. 1). The forgetting benchmarks don't have one.
- The translation test covers two languages and up to three stages. The paper reports no test over dozens of sleeps, or what happens when the pre-allocated experts are used up.
- No table has an interval or a number of seeds. On ARC, 8 tasks with 5 dreams each make 40 attempts, so 80% against 72.5% is 32 against 29.
- Google's post describes a theoretical analysis. Version 2 of the paper contains no theorem or proof.
- No code or weights are linked from the arXiv page, the paper or Google's post as of December 3, 2026, and a web search that day found no outside reproduction.

## In the real world

Each ingredient has a history. Replaying old experience to protect memory goes back to the neuroscience the paper cites (McClelland, McNaughton and O'Reilly, 1995). Elastic weight consolidation (Kirkpatrick et al., 2016) slows down changes to weights that mattered for old tasks, and it is one of the baselines here: 80%, 75% and 71% on the three class tests, against Sleep's 97%, 92% and 89%. On-policy distillation comes from Agarwal et al. (2023). Self-Distillation Enables Continual Learning (Shenfeld et al., arXiv 2601.19897) uses a model shown demonstrations as its own teacher, with no extra parameters.

Most products that need fresh knowledge still keep it outside the weights, and [fine-tuning, RAG or prompting](/blog/fine-tuning-vs-rag-vs-prompting/) explains how to choose. A document in an index can be corrected or deleted in seconds. A fact distilled into an expert can't be easily found, and a wrong or malicious one would be learned the same way as a true one, which is the risk [Part 3](/blog/pretraining-poisoning-agent-backdoors/) looks at for training data. The paper does not discuss who decides what a deployed model should sleep on.

The test above suggests a check for any team that fine-tunes the same model repeatedly: after each round, rerun the evals from every earlier round, plus one for general text.

## Common misconceptions

- **"The model rewrites itself while you chat."** Sleep is an offline training cycle with gradients. Google's post says it works "entirely within a fixed model architecture and human-defined training rules".
- **"Old weights are never touched."** They are frozen while the new expert is trained. The fast block's base weights are updated right after.
- **"Freezing old weights prevents forgetting."** Frozen weights still share the answer with whatever is added to them. In the toy, which sums its branches and has no router, the model with all its earlier branches frozen kept 14.2% of older facts. A router may reduce this; the test doesn't measure it.
- **"Retention went from 31% to 48%."** Those are question-answering scores: 31.9% is the base model, which never trained on the passages, and 48.9% is the full method. SEAL scored 46.7% in the same table.
- **"It dreams like a brain."** The names come from neuroscience. The mechanism is generating text, filtering it and fine-tuning on it.

## Key takeaways

- The sleep framework moves new knowledge from fast memory into new low-rank experts by distillation, then practices on text the model wrote itself.
- Its best evidence is the two-language test, where scores held up after the second language while in-context learning collapsed.
- The lead over the closest earlier method is 2.2 points on one-passage questions, and on 200 passages SEAL's newer paper reports a higher score with a different setup.
- In a small test here with no router, which is not a replication of Google's method, new blocks alone kept 14% of older facts. Rehearsing on self-written text kept 77% to 99%, with twice as much text per training step.
- No code, weights, intervals or check of general abilities are published yet, so nobody outside can yet tell how a model holds up after many sleep cycles.

## What's next

[Part 14](/blog/frontier-models-november-2026/) closed the series' November run and recaps Parts 1 to 13. For another way to change a trained model, read [Part 9](/blog/llms-rewrite-own-weights/), where a model edits its weights with code. For keeping knowledge outside the weights instead, read [Part 10](/blog/long-context-vs-compaction/) on long context and compaction. [Part 16](/blog/dream-rsi-replay-exploration/) uses the word dreaming for something else: scoring an agent's search strategy on recorded runs.

## Further reading

- [Language Models Need Sleep: Learning to Self-Modify and Consolidate Memories (Behrouz, Hashemi, Javanmard, Mirrokni; arXiv 2606.03979v2, July 2026)](https://arxiv.org/abs/2606.03979): the paper; §3.3 has the consolidation steps, Tab. 1 to 4 the results. An earlier version has been on OpenReview since September 2025, according to its authors.
- [Do Language Models Need Sleep? Offline Recurrence for Improved Online Inference (Lee et al.; arXiv 2605.26099)](https://arxiv.org/abs/2605.26099): a different paper with nearly the same title, easy to confuse with this one.
- [The sleep framework: A new way for LLMs to retain knowledge in continual learning (Google Research, October 27, 2026)](https://research.google/blog/the-sleep-framework-a-new-way-for-llms-to-retain-knowledge-in-continual-learning/): the authors' summary, with the translation and class-incremental numbers printed on the chart.
- [Nested Learning: The Illusion of Deep Learning Architectures (Behrouz et al.; arXiv 2512.24695v1)](https://arxiv.org/abs/2512.24695): Hope and the chain of memories; Fig. 9 is the earlier BABILong chart.
- [Self-Adapting Language Models (Zweiger et al.; arXiv 2506.10943v2)](https://arxiv.org/abs/2506.10943): SEAL; compare Tab. 2 in [version 1](https://arxiv.org/abs/2506.10943v1) and version 2.
- [On-Policy Distillation of Language Models (Agarwal et al.; arXiv 2306.13649v3)](https://arxiv.org/abs/2306.13649): the distillation method Knowledge Seeding extends.
- [Overcoming catastrophic forgetting in neural networks (Kirkpatrick et al.; arXiv 1612.00796v2)](https://arxiv.org/abs/1612.00796): elastic weight consolidation.
- [Self-Distillation Enables Continual Learning (Shenfeld et al.; arXiv 2601.19897v2)](https://arxiv.org/abs/2601.19897): a related method without added parameters.
