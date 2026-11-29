---
title: "The Open-Weight Frontier, Autumn 2026"
description: "Six big open-weight releases from Sep-Oct 2026, read from their model cards and licenses: what 'open' allows, how far behind they are, what fits a laptop."
slug: "open-weight-frontier-2026"
category: "ai-frontiers"
tags: ["open-weights", "evals", "benchmarks", "architecture", "quantization"]
series: "ai-frontiers"
seriesOrder: 2
pubDate: 2026-11-04
updatedDate: 2026-11-29
---

## TL;DR

Between September 10 and November 2, 2026, six labs published the weights of models with 500 billion to 2.8 trillion parameters: DeepSeek V4.1 Flash, Xiaomi MiMo-V2.6-Pro, Reflection's Beam 1.0, Meta's Muse Spark Open, Mistral Large 4 and Moonshot's Kimi K3.1 Pro. Read from their own model cards and license files, only three of the six use a standard permissive license; the rest add revenue thresholds, attribution rules or a usage policy. Epoch AI measured open models four months behind closed ones in May, Artificial Analysis says the gap widened in its new index on October 27, and Epoch's data, replotted here, puts the newest open leader about six months behind on point estimates. The flagships need hundreds of gigabytes of GPU memory; in the demo, a 2-billion-parameter relative runs in 3.8 GB on a laptop GPU and solves 37% of fresh arithmetic word problems.

## Why it matters

Meta's Muse Spark Open is a 1,644 GB download. Anyone can fetch it after Meta approves a form, and anyone can build a product on it, but a company that sells access to it through an API and earns more than $20 million a year has to sign a separate deal with Meta first.

Three questions follow. What did the labs release, and on what terms? How good are these models next to the closed ones reachable only through an API? And what does "run it yourself" mean when the file is larger than most servers' memory? They matter to anyone choosing a model to build on: an open-weight model can be hosted, inspected, fine-tuned and kept, and no vendor can change or withdraw it.

## The intuition

Open weights are like a program shipped as a compiled binary with a license that lets you run it, patch it and resell it. You get the thing that does the work. You do not get the source code, the build scripts or the data that went in, so you cannot rebuild it from scratch or check exactly how it was made.

The analogy breaks in a way that favors the weights. A binary is hard to change, but weights can be fine-tuned, quantized, distilled and merged with ordinary tools, so "patching" a model is routine. And for models this size, the source data could not be redistributed even if a lab wanted to: it runs to tens of trillions of tokens, some of it obtained under commercial agreements.

## What shipped in September and October

A model's parameters are the numbers it learned in training; its weights are the files that hold them. All six are mixture-of-experts (MoE) models: each layer has many small "expert" networks and a router that sends each token to a few, so only the active parameters work on any one token ([Fundamentals Part 11](/blog/mixture-of-experts/)). Dates are each Hugging Face repository's first commit.

| Model (lab) | Weights out | Total / active parameters | Context | License |
|---|---|---|---|---|
| DeepSeek V4.1 Flash (DeepSeek) | Sep 10; update "1017" on Oct 17 | 552B backbone plus a 196B memory table / 8B prefill, 16B decode | 1M | MIT |
| MiMo-V2.6-Pro (Xiaomi) | Sep 21 | 1.02T / 42B | 1M | MIT |
| Beam 1.0 (Reflection) | Oct 16 (announced Oct 5) | 501.3B / 23.4B | 1M | Apache-2.0 |
| Muse Spark Open (Meta) | Oct 15 | 816B / 42B | 1M | Muse Model License |
| Mistral Large 4 (Mistral) | Oct 29 (preview earlier in October) | about 1T / 49B (52B with embeddings) | 1M | Mistral Ecosystem Open-Weight License |
| Kimi K3.1 Pro (Moonshot) | Nov 2 (promised "by Nov 4") | 2.8T / 104B | 1M | Kimi K3.1-Pro License |

Every number comes from the model's own card or launch post. Notes from the cards:

- DeepSeek calls V4.1 Flash a "Causal Encoder-Decoder" that uses 8B parameters per token while reading a prompt and 16B while writing. A separate memory table, "196B parameters, sparsely accessed via token-based lookup," is why Hugging Face counts 763B in total.
- MiMo-V2.6-Pro takes text, images, video and audio; Beam takes text only.
- Reflection, a US startup, says Beam was "pretrained end-to-end in under four weeks on a cluster of 6,144 NVIDIA GB300 NVL72 GPUs." Mistral says Large 4 was "trained from scratch on 3,800 NVIDIA Grace Blackwell GPUs" in Europe.
- Mistral's October 29 post says "Today, we're releasing the weights," matching the repository's first commit. Epoch AI's database also lists an October 6 preview as open weights; this article follows Mistral.
- Kimi K3.1 Pro is post-trained from Kimi K3, released in July. Its weights are stored in MXFP4, a 4-bit format the model was trained to tolerate ("quantization-aware training").

Two August releases frame the autumn: Z.ai's GLM-5.3, which led open models on Epoch AI's cyber index, and Alibaba's Qwen3.8-2.4T-A95B, "built on the architectural foundation of Qwen3.5," the family whose small models run in the demo below.

What else each lab published, as of November 4:

| Model | Tech report | Code from the lab | Training data |
|---|---|---|---|
| DeepSeek V4.1 Flash | PDF in the repository | Inference code, prompt toolkit, kernels | No |
| MiMo-V2.6-Pro | PDF in the repository | Agent and RL training frameworks | No |
| Beam 1.0 | Promised (arXiv 2611.26358 came on Nov 19) | Coding harness, endpoint verifier (Apache-2.0) | No |
| Muse Spark Open | "Full evaluation report" promised | Kernels and a Mac adapter | No |
| Mistral Large 4 | PDF in the repository | Serving recipes | No |
| Kimi K3.1 Pro | Tech blog | Serving recipes | No |

None of the six released its training data or its full pretraining code.

## What the licenses actually say

MIT (DeepSeek, Xiaomi) and Apache-2.0 (Reflection) are standard open-source licenses: use, change and sell the model for any purpose, keeping an attribution notice, with a patent grant added by Apache-2.0. Reflection's card adds that it "does not prohibit distillation, use of outputs to train other models, fine-tuning," and similar uses.

The other three, like GLM-5.3 and Qwen3.8 in August, start from MIT-style wording and add conditions, mostly on "Model as a Service": selling others direct API access to the model, where they control the inputs. Building the model into your own app usually doesn't count.

| License | Model-as-a-Service condition | Other conditions |
|---|---|---|
| Muse Model License (Meta) | Over $20M revenue in any 12 months: notify Meta and sign a separate agreement | Show "Built with Muse Spark Open"; follow a usage policy; not for under-18s; access gated |
| Mistral Ecosystem Open-Weight License | Any MaaS business needs a commercial license before commercial use | Internal use exempt |
| Kimi K3.1-Pro License (Moonshot) | Over $20M revenue in 12 months: separate agreement | Display "Kimi K3.1-Pro" above 100M monthly users or $20M monthly revenue |
| GLM-5.3 License (Z.ai) | Over $10 billion revenue in 12 months: pass Z.ai's "security review" | Attribution notice only |
| Qwen3.8-Max License (Alibaba) | Over $50M revenue in 12 months, for MaaS or coding and office assistants: separate license | Display the model name above 100M monthly users or $20M monthly revenue |

Meta's terms reach furthest. Its usage policy, part of the license, rules out uses related to "Military, warfare, nuclear industries or applications" and "Operation of critical infrastructure, transportation technologies, or heavy machinery," and says the model "is not intended for individuals under the age of 18." These are field-of-use restrictions, limits on what the model may be used for. They also bind models built from it: the license's definition covers any model "trained, modified (including fine-tuned), distilled, or otherwise improved using the Software or any outputs or results thereof," so a model trained on Muse Spark Open's answers inherits them.

### Open weights are not open source

The Open Source Initiative's Open Source AI Definition, version 1.0, asks for more than weights. An open-source AI system must grant the freedoms to "use the system for any purpose and without having to ask for permission," to study, to modify and to share it. To make modification real, it must come with "sufficiently detailed information about the data used to train the system," "the complete source code used to train and run the system," and the parameters.

By that definition none of the six is open source, since none ships its training code or a full account of its data. Meta's usage policy would also fail the "any purpose" test, as would Mistral's permission rule for hosting businesses. "Open weights" is the accurate term, and the license decides how open.

Database labels don't always match the license files. Epoch AI lists Kimi K3 as "Open weights (non-commercial)," but its license on Hugging Face permits commercial use, with conditions only for hosting businesses above $20 million in revenue and display rules for very large products.

## How far behind is open?

Comparing models across years needs a scale that outlives any single test, because benchmarks saturate: models score near 100% and stop separating. The Epoch Capabilities Index (ECI) "combines scores from many different AI benchmarks into a single 'general capability' scale." It uses over 50 benchmarks, infers how hard each one is from models that took several of them, and is pinned so that Claude 3.5 Sonnet scores 130 and GPT-5 scores 150.

Epoch AI has measured the open-closed gap on this scale three times:

| Epoch analysis | Date | Gap |
|---|---|---|
| Open-weight models lag state-of-the-art by around 3 months on average | Oct 30, 2025 | 3.5 months (90% CI 1.1 to 5.3); 7 ECI points |
| Open models lag state-of-the-art closed models by 4 months | May 29, 2026 | Four months since January 2026; 8 ECI points (90% CI 7 to 11) |
| Open-weight models trail closed models in cyber capabilities by 6-7 months | Oct 16, 2026 | 6 to 7 months on its separate Cyber ECI, with GLM-5.3 as the top open model |

For each day, Epoch takes the best open model and finds the last date on which the best closed model was "not significantly better," judged by bootstrap resampling (refitting the index many times on resampled benchmark scores). The estimate "would grow to six months" if the open model had to beat the closed model's point estimate outright, and Epoch warns the true gap may be larger, since only models with enough public benchmark results get a score.

Artificial Analysis, another independent evaluator, launched version 5 of its Intelligence Index on October 27, built 60% on "evaluations with private test sets or held-out answers," and under it, "the open weights gap widens from 3 points to 12." The top open model, Kimi K3.1 Pro, scored 46 against Claude Opus 5.5's 58, but Artificial Analysis noted its weights were "not yet released" at the time. Among models whose weights were out, DeepSeek V4.1 Flash 1017 and GLM-5.3 led at 32, 26 points behind and below Claude Haiku 5.5's 36.

### Why the measures disagree

The same models can look four months, six months or 26 points behind. The measures differ in four ways:

1. Which version of the index. Artificial Analysis's v4.3 gap was 3 points and its v5 gap is 12, with the same models, because the benchmarks changed. Epoch also refits ECI as data arrives, so a model's score in November is not the score it had in May.
2. Public or private tests. Public benchmark questions can leak into training data (contamination, covered in [Measuring LLMs Part 11](/blog/reading-model-cards/)), and models can be tuned toward them. Epoch notes that open models "tend to perform worse on private benchmarks," and the Artificial Analysis gap grew when its index moved to mostly private tests.
3. Which models count as open. Kimi K3.1 Pro tops the open list on both trackers, but it was announced with its weights still to come. Counting only released weights more than doubles the Artificial Analysis gap.
4. Settings. Claude Opus 5.5 scores 35 at low reasoning effort and 58 at max on Artificial Analysis's index, so mismatched settings can swamp the gap.

Vendor tables add a fifth problem: each lab picks the benchmarks it reports. Kimi K3.1 Pro's own card shows it at 94.2% on GPQA-Diamond, a graduate-level science quiz, next to Claude Opus 5.5 at 93.9% and GPT-6 Astra at 96.1%. On HLE-Diamond, a harder exam that has not saturated, the same table shows 39.4% against 60.9% and 65.8%. Pairwise vote leaderboards ([Measuring LLMs Part 7](/blog/chatbot-arena-elo/)) measure something else again: which answer people prefer.

## From 800 billion parameters to a laptop

Running a model means holding all of its weights in fast memory, even the experts a given token doesn't use, because the next token may need them. The arithmetic is one line: parameters times bytes per parameter. BF16, the 16-bit format models are trained in, takes 2 bytes; FP8 takes 1; 4-bit formats take about half a byte plus small per-block scales ([Inference Part 8](/blog/quantization/) covers how quantization works).

| Model and format | Arithmetic | Repository size on Hugging Face | 80 GB GPUs just for the weights |
|---|---|---|---|
| Muse Spark Open, BF16 | 816B x 2 = 1,632 GB | 1,644 GB | 21 |
| Muse Spark Open, NVFP4 | 816B x ~0.5 = ~408 GB plus BF16 parts | 533 GB | 7 |
| Beam 1.0, BF16 | 501B x 2 = 1,003 GB | 1,003 GB | 13 |
| Beam 1.0, FP8 | 501B x 1 = 501 GB | 503 GB | 7 |
| Beam 1.0, NVFP4 | 501B x ~0.5 = ~251 GB plus BF16 parts | 294 GB | 4 |
| Kimi K3.1 Pro, MXFP4 | 2.8T x ~0.5 = ~1,400 GB | 1,561 GB | 20 |
| Qwen3.5-2B, BF16 (demo below) | 2.27B x 2 = 4.5 GB | 4.6 GB | a laptop GPU |

Sizes come from Hugging Face's file listings. The 4-bit checkpoints exceed half a byte per parameter because some layers stay in BF16 and every small block of 4-bit values carries a scale. The GPU column divides size by 80 GB and rounds up; serving needs more, for the key-value cache (the per-token memory of the prompt) and activations.

The active parameter count sets the work per token, not the memory. Muse Spark Open reads about 42B parameters per token, a twentieth of its weights, which is what makes it fast on a server that already holds all 816B. [Inference Part 13](/blog/local-llm-inference/) shows the other route on a desktop: keep the experts in cheap system RAM and stream the few each token needs.

None of the six fits one consumer machine without heavy compression. Their small relatives do, and Epoch's August 2025 analysis found that models able to run on one consumer GPU matched frontier scores after 6 to 12 months.

## What the evidence shows

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| Open models lag closed ones (general) | 4 months, 8 ECI points (90% CI 7 to 11) | Epoch AI data insight, May 29, 2026 | Jan to May 2026; "six months" on point estimates |
| Same, a year earlier | 3.5 months (90% CI 1.1 to 5.3) | Epoch AI data insight, Oct 30, 2025 | Fewer recent open models scored |
| Open models lag on cyber tasks | 6 to 7 months | Epoch AI data insight, Oct 16, 2026 | GLM-5.3's score rests on three results |
| Open gap in AA Intelligence Index v5 | 12 points (46 vs 58); 26 points for released weights | Artificial Analysis v5 announcement, Oct 27, 2026 | Top open model's weights not yet released |
| Same gap in v4.3 | 3 points | Same announcement | Different benchmarks, not comparable |
| Beam 1.0 size and license | 501.3B total, 23.4B active; Apache-2.0 | Beam model card, Model Overview | Vendor post claims "3-4x less inference compute" than GLM-5.2, estimated, not measured |
| Muse Spark Open size and terms | 816B / 42B; $20M MaaS threshold | Meta blog, Oct 15; license in the gated repository | Meta's full evaluation report not yet published |
| Kimi K3.1 Pro size | 2.8T / 104B, MXFP4 weights | Model card, §2 Model Summary | Its benchmark table is Moonshot's own |
| Mistral Large 4 on AA v5 | 26, "highest among western open-weight models" | Model card, Global Intelligence | Mistral's claim citing Artificial Analysis |
| DeepSeek V4.1 Flash memory per token of context | 890 bytes | Model card, Introduction | DeepSeek's measurement |

Every number above is reported by its source and not reproduced here, except where the next section says so.

## Try it small

### Part 1: the gap, replotted

Epoch publishes its ECI scores as a CSV file under a Creative Commons Attribution license. The chart uses the file as retrieved on November 29, 2026, keeps models released up to November 4, and draws the best open and the best closed score reached so far.

![Step chart of the Epoch Capabilities Index from January 2025 to November 2026. The orange line, the best closed-weight model so far, rises from 141 (o1) to 169.1 (GPT-6 Astra, September 3, 2026). The blue line, the best open-weight model so far, rises from 138.6 (DeepSeek-R1) to 161.1 (Kimi K3.1 Pro, October 23, 2026). A dashed line at 161.1 marks that the closed line first passed that level on April 23, 2026, about six months earlier. Hollow circles with Epoch's credible intervals mark five autumn releases: DeepSeek V4.1 Flash 157.0, Beam 1.0 150.9, Muse Spark Open 155.5, Kimi K3.1 Pro 161.1 and Mistral Large 4 154.6.](/diagrams/n02-open-closed-gap.svg "Best open and closed models on Epoch AI's ECI, models released up to November 4, 2026. Data: Epoch AI eci_scores.csv, retrieved November 29, 2026 (CC BY 4.0).")

The closed frontier first passed Kimi K3.1 Pro's 161.1 with GPT-5.5 Pro on April 23, six months before Kimi's announcement. The credible intervals Epoch gives for Beam, Muse Spark Open and Mistral Large 4 overlap, so their order is not settled.

A simple version of Epoch's lag, using point estimates only, averages 6.8 months over January 1 to May 28, 2026 and 6.5 months over January 1 to November 4. Those match Epoch's remark that its four months "would grow to six months" without the significance test, and the average ECI gap over 2026 was 9.7 points. The replot uses Epoch's latest refit, so it can differ from the May page. Four of the five autumn releases score below Kimi K3 from July: the open frontier moved only at the very top.

### Part 2: a small sibling on a laptop

The demo uses the smallest members of the Qwen3.5 family, on which Qwen3.8's flagship builds: [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) (2.27B parameters, 4,571 MB download) and [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) (0.87B, 1,770 MB), both Apache-2.0 per their model cards. Both load here as text-only models, without the vision encoder. The 2B also ran in NF4, a 4-bit format with 16 levels spaced for bell-shaped weight distributions, quantized on load by bitsandbytes 0.50.2 (installed for this test, with flash-linear-attention 0.6.0).

The test machine is an NVIDIA GeForce RTX 4060 Laptop GPU with 8 GB, running PyTorch 2.11 and Transformers 5.24.1 under WSL2. Speed is batch size 1, greedy decoding, 256 new tokens after a 90-token prompt, one untimed run first, then five timed runs.

The quick check is 30 multi-step arithmetic word problems (change after a discount, machine output, bus timetables, teams, floor tiles) from a seeded generator written for this article by the AI writing agent. Fresh problems can't be in any training set. Each model answered each problem three times in non-thinking mode with the Qwen3.5 card's sampling settings (temperature 1.0, top-p 1.0, top-k 20; its presence penalty has no Transformers equivalent and was left out) and up to 768 new tokens. A script graded the final "Answer:" line, and a reply cut off before it counts as wrong. As a hosted reference, `claude-haiku-5-5` answered the same 90 prompts with thinking disabled and effort `medium`, through the Message Batches API.

```python
from lab import openweights as O  # run from the folder that holds lab/

item = O.make_items()[0]
print(item["question"], "->", item["answer"])
# end of Qwen3.5-2B's first reply to this item (runs/Qwen3.5-2B_bf16_eval.jsonl)
reply = "4. Calculate the change returned: 500 - 270 = 230 rupees.\n\nAnswer: 230\n"
print(O.score(reply, item))

for name, params in [("Muse Spark Open", 816e9), ("Qwen3.5-2B", 2.27e9)]:
    print(name, {f: round(O.weights_gb(params, f), 1) for f in ("bf16", "fp8", "int4")})
print("Qwen3.5-2B, 33 of 90 correct: %.3f (95%% CI %.3f to %.3f)" % O.wilson(33, 90))
```

```text
Tara buys 12 mangoes at 25 rupees each. The shop gives 10% off the total. Tara pays with a 500-rupee note. How much change, in rupees, comes back? -> 230
{'parsed': True, 'pred': 230, 'correct': True}
Muse Spark Open {'bf16': 1632.0, 'fp8': 816.0, 'int4': 408.0}
Qwen3.5-2B {'bf16': 4.5, 'fp8': 2.3, 'int4': 1.1}
Qwen3.5-2B, 33 of 90 correct: 0.367 (95% CI 0.274 to 0.470)
```

### Results

| Setup | Weights in GPU memory | Peak GPU memory | Tokens/s, plain `generate` | Tokens/s, static cache + `torch.compile` | Correct of 90 replies (95% CI) |
|---|---|---|---|---|---|
| Qwen3.5-0.8B, BF16 | 1,505 MB | 1,545 MB | 21.6 (20.9 to 23.1) | 100.1 (96.5 to 162.7) | 15 (17%, 10 to 26%) |
| Qwen3.5-2B, BF16 | 3,764 MB | 3,804 MB | 22.1 (19.7 to 25.3) | 47.5 (46.5 to 56.9) | 33 (37%, 27 to 47%) |
| Qwen3.5-2B, NF4 | 1,705 MB | 1,832 MB | 19.8 (19.0 to 21.2) | not run | 26 (29%, 21 to 39%) |
| Claude Haiku 5.5, API | hosted | hosted | not measured | not measured | 90 (100%, 96 to 100%) |

Speeds are medians of five runs, range in brackets. As a text-only model the 2B holds 1.88 billion parameters, and 1.88B x 2 bytes = 3.76 GB, matching the 3,764 MB the loaded model occupies. NF4 cut that to 1,705 MB, not a quarter, because bitsandbytes quantizes only the linear layers and the large embedding table stays in BF16.

Plain Transformers decoding ran every setup at about 20 tokens per second whatever its size, so per-token overhead set the pace: hundreds of small GPU operations launched from Python, plus a slow fallback for Qwen3.5's convolution layers, whose fast kernel was not installed. With a fixed-size cache and `torch.compile`, which fuses those operations, the 2B reached 47.5 tokens per second. That is 3.76 GB x 47.5 = 179 GB/s of weights read, about 70% of the 256 GB/s that [Inference Part 13](/blog/local-llm-inference/) worked out for this laptop's GPU. NF4 was the slowest in plain mode, probably because unpacking 4-bit values costs time in this library.

Qwen3.5-2B got 33 of 90 replies right. Resampling the 30 problems instead of the replies gives a wider interval, 23% to 50%, because replies to one problem tend to succeed or fail together. It did well on shopping change and floor tiles (13 of 18 each) and badly on the problems with a twist: complete batches only (2 of 18), leftover students who don't play (2 of 18) and timetables (3 of 18). Thirteen replies had no final answer, twelve of them because they ran past 768 tokens. All three replies to 161 students in teams of 8, with five teams leaving, answered 121; one computed the right 120 and then added the student it had just labeled "leftover, not playing in a team."

Qwen3.5-0.8B got 15 of 90 (17%), 20 points below the 2B (paired over problems, 8 to 32 points), and 25 of its replies ran out of tokens before answering. Its slips were basic: on the first shopping problem one reply added the discount instead of subtracting it, "500 - (300 + 30) = 500 - 330 = 170." The 2B in NF4 got 26 of 90 (29%), 8 points below BF16, but the paired interval runs from 4 points better to 20 points worse, so 90 replies cannot tell whether 4-bit cost accuracy here; 21 of its replies ran out of tokens.

Claude Haiku 5.5 answered all 90 correctly, an independent check on the generator's answer key. The 95 Haiku calls (5 pilot calls plus a 90-request batch) cost $0.0041 from the ledger, and no reply was cut off. The local runs used about 80 minutes of GPU time, 135 minutes counting waits for the GPU shared with another article's experiment.

### What this does and doesn't say

The chart is Epoch's data with a simpler lag rule than Epoch's, so it shows the shape of the gap, not a better estimate of it. The laptop test covers one task, 30 simple fresh problems and one prompt format; it says nothing about the flagships, which were not run here, or about coding, agents or long context, where the vendor tables and the indexes above put the gaps.

## What isn't shown yet

- No independent evaluation of all six on one harness at matched settings; Epoch and Artificial Analysis each miss some, and both change versions.
- Training data. None of the six describes its data well enough for the Open Source AI Definition, so contamination can't be checked from outside, and the private-test gap is the only hint.
- Kimi K3.1 Pro was scored before its weights were public; whether the download matches the scored model is not stated.
- How the custom licenses work in practice: no lab has published how many "Model as a Service" agreements it signed or what Z.ai's "security review" involves.
- Meta's promised "full evaluation report" for Muse Spark Open, and Reflection's technical report (see the update below).
- Most benchmark tables on the model cards are run by the lab that built the model, against competitors' self-reported scores.

Update, November 29, 2026: Reflection posted the Beam Model Technical Report on arXiv on November 19 (2611.26358, v1). The ECI scores in the chart come from Epoch's file as retrieved on November 29, which includes refits made after November 4.

## In the real world

- Meta lists Muse Spark Open on Amazon SageMaker AI, Google Cloud Model Garden and Microsoft Foundry, so many users will still reach it through a cloud API.
- Mistral, Reflection and Meta all ship NVFP4 checkpoints, a 4-bit format that NVIDIA's Blackwell GPUs run natively. Meta's blog says two Mac Studios with 512 GB each hold the whole model.
- NVIDIA released its Nemotron 3.5 models in October under OpenMDW-1.1, a short license that lets anyone "deal in the Model Materials without restriction" and ends those rights only for someone who sues over patents or copyright in the model.
- Cyber capability now shapes release decisions. Moonshot says that "for the open-weight release of K3.1 Pro, we identified and removed cyber-related data from both training stages" and aims "not to release open weights that would extend the absolute frontier of cyber capability." Mistral says that after its preview it saw "a potential for uplift to conduct real attacks" and is changing its guardrails. Part 4 covers why this capability matters.

## Common misconceptions

- **"Open weights means open source."** None of these six ships training code or data, which the Open Source AI Definition requires, and three restrict use through their licenses.
- **"The gap is N months."** It is four months on Epoch's May method, about six on point estimates, 6 to 7 for cyber, and 12 or 26 points on Artificial Analysis v5, depending on whether unreleased weights count.
- **"A model with 42B active parameters needs 84 GB."** It needs memory for all its parameters: Muse Spark Open's BF16 weights are 1,644 GB.
- **"Open models have caught up, the model cards show it."** On saturated tests like GPQA-Diamond, every model in Kimi K3.1 Pro's table scores over 90%; on harder or private tests the gap reappears.

## Key takeaways

- In about seven weeks, six labs published weights for models from 500 billion to 2.8 trillion parameters, all mixture-of-experts with 1M-token context.
- Only DeepSeek, Xiaomi and Reflection used standard permissive licenses. The rest add revenue thresholds for hosting businesses, attribution rules or, in Meta's case, a usage policy.
- None of them is open source by the OSI's definition, because none releases training code or data.
- Epoch AI measured open models four months behind in May 2026; on its latest data, the newest open leader sits about six months behind on point estimates, and Artificial Analysis's new index shows the gap widening on private tests.
- The flagships need hundreds of gigabytes of GPU memory even at 4 bits. A 2-billion-parameter relative fits in 3.8 GB on a laptop, but solved only 37% of simple fresh word problems that Claude Haiku 5.5 got all right.

## What's next

Open weights let anyone build on a model, which also means anyone downstream inherits whatever went into its training data. Part 3 looks at a new paper showing that poisoning a tiny fraction of pretraining data can plant a backdoor that makes an agent run a hidden command, and that the backdoor can survive the safety training that comes after.

## Further reading

- [Open models lag state-of-the-art closed models by 4 months (Epoch AI, May 29, 2026)](https://epoch.ai/data-insights/open-closed-eci-gap): the method and the "six months" variant.
- [Open-weight models trail closed models in cyber capabilities by 6-7 months (Epoch AI, October 16, 2026)](https://epoch.ai/data-insights/open-closed-cyber-eci-gap) and [Open-weight models lag state-of-the-art by around 3 months on average (Epoch AI, October 30, 2025)](https://epoch.ai/data-insights/open-weights-vs-closed-weights-models).
- [Epoch Capabilities Index and data download (Epoch AI)](https://epoch.ai/benchmarks/eci): how ECI is built; the CSV behind the chart.
- [Announcing Artificial Analysis Intelligence Index v5 (Artificial Analysis, October 27, 2026)](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5): benchmark weights and the 3-to-12-point change.
- Model cards: [DeepSeek-V4.1-Flash](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash), [MiMo-V2.6-Pro-RL](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL), [Beam-1.0-501B-A23B](https://huggingface.co/reflection/Beam-1.0-501B-A23B), [Muse-Spark-Open-816B-A42B](https://huggingface.co/meta-models/Muse-Spark-Open-816B-A42B) (gated), [Mistral-Large-4-1T-A52B](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B) and [Kimi-K3.1-Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro); each repository's LICENSE file holds the terms quoted here.
- Launch posts: [Introducing Beam (Reflection, October 5, 2026)](https://reflection.ai/blog/introducing-beam), [Muse Spark Open (Meta, October 15, 2026)](https://research.meta.ai/blog/muse-spark-open), [Mistral Large 4 is now open weight (Mistral, October 29, 2026)](https://mistral.ai/news/mistral-large-4-oss/), [Kimi K3.1 Pro (Moonshot, October 2026)](https://www.kimi.ai/blog/kimi-k3-1-pro) and [DeepSeek-V4.1-Flash release note (DeepSeek, September 10, 2026)](https://api-docs.deepseek.com/news/news260910/).
- [Beam Model Technical Report (Reflection, arXiv 2611.26358, v1, November 19, 2026)](https://arxiv.org/abs/2611.26358): published after this article.
- [The Open Source AI Definition 1.0 (Open Source Initiative)](https://opensource.org/ai/open-source-ai-definition): what "open source" requires of an AI system.
- [Frontier AI performance becomes accessible on consumer hardware within a year (Epoch AI, August 15, 2025)](https://epoch.ai/data-insights/consumer-gpu-model-gap): the 6-to-12-month lag for models that fit one consumer GPU.
