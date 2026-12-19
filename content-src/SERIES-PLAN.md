# Series plan: the explainer series

The agreed outline for the two explainer series. Each part follows the explainer template in
`AUTHORING.md`. File names: `src/content/blog/f<NN>-<slug>.md` and `i<NN>-<slug>.md`. Slugs below
are proposals until the article exists. Topics that the LLM System Design series already covers
(RAG and embedding search, evals and LLM-as-judge, hallucination, structured output, fine-tuning and
LoRA, routing, semantic caching) are linked, not re-explained.

## LLM Fundamentals (16 parts)

| # | Title (working) | Slug | Scope | Status |
|---|---|---|---|---|
| 1 | How a Large Language Model Works: The Big Picture | `how-llms-work` | Next-token prediction, the generation loop, tokens → vectors → blocks → logits → softmax → sampling, parameters, training in brief, recent models and MoE in brief, why the 2017 paper mattered | Published |
| 2 | Tokenization | `tokenization` | Why not characters or words; BPE step by step; byte-level BPE; vocab sizes; special tokens; why "strawberry" and arithmetic are hard; token counts differ by language; cost and context limits | Published |
| 3 | Neural networks: weights, gradient descent and backpropagation | `neural-networks-basics` | A neuron as weighted sum + nonlinearity; layers; loss; gradient descent with a tiny worked example; backpropagation intuition; learning rate; why GPUs (matrix multiplication) | Published |
| 4 | Embeddings and logits | `embeddings-and-logits` | Embedding matrix as lookup; vector similarity (dot product, cosine); meaning as direction; unembedding / LM head; weight tying; logits → softmax recap | Published |
| 5 | Attention: queries, keys and values | `attention-explained` | QKV with a small numeric example; scaled dot-product; softmax weights; causal mask; why √d; cost grows with sequence length squared | Published |
| 6 | Multi-head attention and the Transformer block | `transformer-block` | Multiple heads; the MLP; residual stream; layer norm; parameter counts per block; stacking | Published |
| 7 | Position: how Transformers know word order | `positional-encoding` | Attention is order-blind; sinusoidal; learned; RoPE; ALiBi; extending context (position interpolation, YaRN) | Published |
| 8 | Reading "Attention Is All You Need" | `attention-is-all-you-need` | Guided walk through the paper: encoder-decoder, cross-attention, training setup, results, what changed since | Published |
| 9 | Encoders, decoders and GPT, and how sampling works | `encoders-decoders-gpt` | Encoder-only (BERT, embedding models), decoder-only (GPT), encoder-decoder (T5); greedy, temperature, top-k, top-p, min-p, beam search | Published |
| 10 | The modern LLM block: what changed since 2017 | `modern-llm-architecture` | Pre-norm, RMSNorm, SwiGLU, RoPE, MQA/GQA, MLA, no biases; a 2017 block next to a 2026 block | Published |
| 11 | Mixture of experts | `mixture-of-experts` | Router, experts, top-k; total vs active parameters; load balancing, shared experts; DeepSeek, Kimi, Qwen examples | Published |
| 12 | Pretraining: data, scaling laws and training at scale | `pretraining-scaling-laws` | Data collection and filtering, dedup, mixtures; 6ND; Kaplan vs Chinchilla; AdamW, learning-rate schedules, mixed precision; thousands of GPUs | Published |
| 13 | From base model to assistant: SFT, RLHF and DPO | `base-model-to-assistant` | Instruction tuning; reward models; RLHF with PPO; DPO; chat templates; safety tuning | Published |
| 14 | Reasoning models and test-time compute | `reasoning-models` | Chain of thought; RL with verifiable rewards (o1, DeepSeek-R1, GRPO); thinking tokens; test-time compute scaling | Published |
| 15 | Multimodal models: how LLMs see and hear | `multimodal-llms` | Image patches and vision encoders (ViT), projecting into the token stream, audio tokens, image generation in brief | Published |
| 16 | Inside the black box: interpretability | `llm-interpretability` | Features, superposition, sparse autoencoders, circuits, what we can and can't explain | Published |

## LLM Inference & Optimization (14 parts)

| # | Title (working) | Slug | Scope | Status |
|---|---|---|---|---|
| 1 | How LLM Inference Works: Prefill, Decode and the Memory Wall | `how-llm-inference-works` | Prefill vs decode, TTFT/TPOT/goodput, roofline, batching table, KV cache intro, map of the series, engines | Published |
| 2 | The KV cache | `kv-cache` | What is stored and why; size math; MQA, GQA, MLA; cache precision; one long user vs many short | Published |
| 3 | How GPUs work for LLMs | `gpus-for-llms` | SMs, tensor cores, HBM vs SRAM, memory hierarchy, number formats (FP32 → FP4), NVLink, H100/H200/B200, other accelerators in brief | Published |
| 4 | Continuous batching and chunked prefill | `continuous-batching` | Static vs dynamic vs continuous (Orca); scheduling; chunked prefill (Sarathi); latency/throughput tradeoff | Published |
| 5 | PagedAttention and vLLM | `pagedattention-vllm` | Fragmentation; blocks and block tables; copy-on-write; vLLM architecture (scheduler, engine) | Published |
| 6 | Prefix caching and KV cache offloading | `prefix-caching` | Automatic prefix caching; RadixAttention; cache-aware routing; LMCache and CPU/SSD tiers; provider prompt caching | Published |
| 7 | FlashAttention and fused kernels | `flashattention` | Why naive attention is memory-bound; tiling and online softmax; FA2/FA3; kernel fusion, CUDA graphs, torch.compile | Published |
| 8 | Quantization | `quantization` | Number formats; weight-only (GPTQ, AWQ), activations (SmoothQuant), FP8/FP4, KV cache quantization; quality checks | Published |
| 9 | Speculative decoding | `speculative-decoding` | Draft and verify; acceptance-rate math; Medusa, EAGLE, MTP; when it helps | Published |
| 10 | Tensor, pipeline and expert parallelism | `model-parallelism` | Splitting models across GPUs; communication costs; NVLink vs network; MoE expert parallelism | Published |
| 11 | Long-context inference | `long-context-inference` | Quadratic attention; sliding windows; sparse attention (DeepSeek sparse attention, NSA); KV eviction and compression | Published |
| 12 | Disaggregated serving and llm-d | `disaggregated-serving-llm-d` | Splitting prefill and decode; KV transfer; llm-d architecture, inference scheduler, autoscaling | Published |
| 13 | Running LLMs on your own machine | `local-llm-inference` | llama.cpp, GGUF, Ollama, Apple silicon unified memory, sizing what fits, quantization in practice | Published |
| 14 | Case study: DeepSeek's inference stack and DeepInfer | `deepseek-inference-deepinfer` | V3/R1 serving overview, MLA, MoE EP with DeepEP and EPLB, FlashMLA, DeepGEMM, MTP, DeepInfer | Published |

## The Math Behind LLMs (16 parts)

Assumes high-school algebra; builds up vectors, derivatives, probability and logs from scratch. Each
part derives what the "Builds on" parts explain in words (f = Fundamentals, i = Inference) and links
them instead of repeating them. Files: `src/content/blog/m<NN>-<slug>.md`. Formulas use KaTeX (see
AUTHORING.md, "Math notation").

| # | Title (working) | Slug | Scope | Builds on | Status |
|---|---|---|---|---|---|
| 1 | The math you need for LLMs, and the shapes inside one | `math-for-llms` | Roadmap of the series; scalars, vectors, matrices, tensors; the shape of every tensor in one forward pass of a real model; matrix multiply as many dot products; reading einsum notation | f01, f06 | Published |
| 2 | Vectors and dot products | `vectors-dot-products` | Length, angle, cosine, projection; the dot product as "how much one vector points along another"; high-dimensional geometry (random vectors are nearly perpendicular); embedding arithmetic | f04, f16 | Published |
| 3 | Matrices as transformations | `matrices-linear-maps` | Matrix × vector as a linear map; composition; rank; why a stack of linear layers collapses into one; nonlinearity; batching as matmul; counting FLOPs of a matmul (2mnk) | f03, f06 | Published |
| 4 | Probability and the chain rule of language | `probability-language-models` | Distributions; conditional probability; p(text) = a product of next-token probabilities; logs and log-probabilities; sampling; temperature, top-k and top-p as operations on the distribution | f01, f09 | Published |
| 5 | Softmax and log-sum-exp | `softmax-math` | Deriving softmax; invariance to shifts; overflow and the max trick; log-softmax; temperature limits; softmax as the smooth version of argmax; online softmax (the core of FlashAttention) | f04, i07 | Published |
| 6 | Entropy, cross-entropy and perplexity | `cross-entropy-perplexity` | Surprise, entropy, cross-entropy as the training loss, nats vs bits, perplexity, bits per byte, KL divergence, the link between language modeling and compression | f03, f12 | Published |
| 7 | Derivatives, gradients and the chain rule | `derivatives-gradients` | Slope; partial derivatives; the gradient as the direction of steepest climb; the chain rule; Jacobians in plain terms; numerical vs analytic derivatives | f03 | Published |
| 8 | Backpropagation by hand | `backpropagation-math` | Computational graphs; reverse-mode autodiff; deriving the backward pass of matmul, ReLU and GELU, softmax + cross-entropy (p − y); why backward costs about 2× forward; activation memory; checking gradients numerically; a tiny autograd in Python | f03, f12 | Published |
| 9 | Optimizers: from gradient descent to AdamW | `optimizers-adam` | SGD, mini-batch noise, momentum, RMSProp, Adam's bias correction, AdamW's decoupled weight decay, warm-up and cosine schedules, gradient clipping math, newer optimizers (e.g. Muon, if verifiable) | f03, f12 | Published |
| 10 | Keeping signals stable: initialization, normalization and residuals | `initialization-normalization` | Variance through layers; Xavier and He initialization; vanishing and exploding gradients; LayerNorm vs RMSNorm math; why residual connections keep gradients flowing; pre-norm vs post-norm; μP in brief | f06, f10 | Published |
| 11 | The math of attention | `attention-math` | Scaled dot-product attention derived; the variance argument for √d; the causal mask as −∞; the softmax Jacobian; O(n²d) cost; multi-head attention as low-rank pieces; GQA and MLA as factorizations; linear attention and state-space recurrences (Mamba) as the way around the n² cost | f05, f06, i02 | Published |
| 12 | Rotations, complex numbers and RoPE | `rope-math` | 2D rotation matrices; complex numbers as rotations; deriving RoPE's relative-position property; frequency bases; context-extension math (position interpolation, NTK, YaRN); ALiBi | f07, i11 | Published |
| 13 | Low rank and the SVD | `low-rank-svd` | Rank, SVD and truncated SVD; Eckart-Young; why LoRA's update is low rank; low-rank structure in MLA and in weight compression; worked SVD of a real weight matrix | f10, i02 | Published |
| 14 | Floating point and quantization math | `floating-point-math` | Sign, exponent and mantissa; FP32, BF16, FP16, FP8 and FP4 ranges and precision; rounding error and accumulation; mixed precision and loss scaling; quantization scales and zero points; group size vs error; the error statistics behind GPTQ/AWQ in brief | i03, i08 | Published |
| 15 | Counting: parameters, FLOPs, memory and scaling laws | `counting-flops-scaling-laws` | Exact parameter counts per layer; deriving 6ND; KV cache formula; arithmetic intensity; power laws and log-log fits; deriving the compute-optimal N and D (Chinchilla); mixture of experts: total vs active parameters, the router's top-k softmax and the load-balancing loss | f12, i01 | Published |
| 16 | The math of alignment: policy gradients, PPO, DPO and GRPO | `alignment-math` | Expected reward; the REINFORCE gradient; baselines and advantages; PPO's clipped objective; Bradley-Terry; the KL-regularized optimum; deriving DPO from it; GRPO's group baseline; the speculative-decoding correctness proof as a bonus example of rejection sampling. Closes the series. | f13, f14, i09 | Published |

## LLMs on the GPU: Kernels and Hardware (15 parts)

One level below Inference Parts 3 (GPUs) and 7 (FlashAttention): real CUDA C++ and Triton code, timed
on an NVIDIA GeForce RTX 4060 Laptop GPU (8 GB). Data center features (TMA, wgmma, tcgen05, NVLink)
come from NVIDIA's docs. Files: `src/content/blog/g<NN>-<slug>.md`. Only one GPU-measuring article is
written at a time.

| # | Title (working) | Slug | Scope | Builds on | Status |
|---|---|---|---|---|---|
| 1 | From torch.matmul to silicon | `gpu-from-python-to-silicon` | What happens when PyTorch runs a layer: the dispatcher, kernel launch, CUDA streams and asynchronous execution, launch overhead; roadmap of the series; a first measured trace of one decode step | i03, i07 | Published |
| 2 | The CUDA programming model | `cuda-programming-model` | Threads, warps, blocks, grids; SIMT and warp divergence; SMs and occupancy; writing, compiling and timing a first kernel (vector add) and seeing it hit the bandwidth limit; catching bugs with compute-sanitizer | i03 | Published |
| 3 | The memory hierarchy | `gpu-memory-hierarchy` | Registers, shared memory, L1, L2, DRAM; coalesced vs strided access measured; shared-memory bank conflicts; a copy-kernel bandwidth test vs the spec; caches and access patterns | i03 | Published |
| 4 | Profiling and the roofline | `gpu-profiling-roofline` | Nsight Systems and Nsight Compute; the PyTorch profiler; achieved bandwidth and FLOPs; plotting our kernels on the 4060's roofline; finding the bottleneck; clocks, power limits and throttling on a laptop GPU | i01, i03 | Published |
| 5 | Writing a fast matmul, step by step | `cuda-matmul-optimization` | Naive → coalesced → shared-memory tiling → register blocking → vectorized loads, measured in GFLOPS at each step vs cuBLAS | m03 | Published |
| 6 | Tensor cores | `tensor-cores` | What an MMA instruction does; WMMA/mma.sync; data layouts and swizzling; FP16, BF16 and FP8 on Ada; Hopper wgmma and TMA and Blackwell tcgen05 from docs; CUTLASS and CuTe in brief; reading PTX and SASS; measured tensor-core vs CUDA-core matmul | i03, g05 | Published |
| 7 | Triton: GPU kernels in Python | `triton-kernels` | Block-level programming; vector add, fused softmax and matmul in Triton; autotuning; how it compiles (to PTX); measured against PyTorch | g05 | Published |
| 8 | Reductions and normalization kernels | `gpu-reductions` | Parallel reduction trees; warp shuffles; block-level reductions; softmax, RMSNorm and LayerNorm kernels; numerical stability on the GPU; sampling kernels (argmax, top-k, top-p) | m05, m10 | Published |
| 9 | Kernel fusion, torch.compile and CUDA graphs | `kernel-fusion-cuda-graphs` | Why elementwise ops are memory-bound; fusing SwiGLU, residual add and norm; torch.compile and TorchInductor's generated Triton; CUDA graphs removing launch overhead, measured in decode; the PyTorch caching allocator and memory fragmentation | i07 | Published |
| 10 | Writing an attention kernel | `attention-kernel` | FlashAttention-style tiling with online softmax in Triton; measured vs naive and vs PyTorch SDPA; decode attention, split-KV (Flash-Decoding) and paged-KV indexing | i05, i07, m11 | Published |
| 11 | Low-precision kernels | `low-precision-kernels` | Dequantize-in-kernel INT4/INT8 weight-only GEMM (e.g. Marlin, llama.cpp kernels); FP8 scaling factors; microscaling (MX/NVFP4) formats; when quantization actually speeds things up, measured | i08, m14 | Published |
| 12 | Mixture-of-experts kernels | `moe-kernels` | Token routing and permutation; grouped GEMM; fused MoE kernels (vLLM, DeepGEMM); load imbalance on the GPU | f11, i10 | Published |
| 13 | Many GPUs: NVLink, NCCL and collectives | `nccl-collectives` | Ring and tree all-reduce algorithms and their cost model; all-to-all; NVLink/NVSwitch vs PCIe vs InfiniBand; overlapping communication with compute; NVSHMEM in brief | i10, i12 | Published |
| 14 | Beyond NVIDIA: AMD, Apple, TPUs and other accelerators | `ai-accelerators` | AMD ROCm/HIP and MI-series; Apple Metal and MLX; Google TPU systolic arrays and XLA; AWS Trainium; Groq, Cerebras and others; how the same ideas map onto each | i03, i13 | Published |
| 15 | One token, kernel by kernel | `token-kernel-trace` | A full Nsight trace of Llama-class decode on the 4060: every kernel, its time, and its place on the roofline, tying the series together. Closes the series. | all | Published |

## Writing order and reading path (series 6-10)

Writing order: phase 1 Agentic AI + From Scratch (alternating batches of four; API vs GPU, no contention), phase 2 Interpretability + Measuring LLMs, phase 3 Beyond Text. Reading path in `SERIES`: Fundamentals, Math, From Scratch, Interpretability, Inference, GPU, Beyond Text, Measuring LLMs, System Design, Agentic AI. Each series is added to `src/data/series.mjs` (and its category to `categories.ts`) when its Part 1 is published.

## Agentic AI: How AI Agents Work (16 parts)

Series slug `agentic-ai`, short name "Agents", file prefix `a`, category `agents-tool-use`. Each part is a standalone deep dive; every experiment runs on one shared lab harness (Anthropic Python SDK, manual tool loop, prompt caching, usage ledger) introduced in Part 1. Models: `claude-haiku-5-5` for sweeps and repeats, `claude-sonnet-5-5` for small headline comparisons. The whole project has a hard API budget of $90: $75 for this series (per-part caps below), $15 for the Evals series. Builds on System Design 10 (tool-using agents), 11 (agent loops), 12 (long-term memory), 17 (prompt injection) and 23 (multi-agent tracing), written SD10 etc. below: link, do not repeat.

| # | Title (working) | Slug | Scope | Builds on | API budget | Status |
|---|---|---|---|---|---|---|
| 1 | What an agent is: the loop, measured | `what-is-an-ai-agent` | LLM + tools + loop; workflows vs agents; the 150-line lab harness; tokens, cost and latency per step | SD10, f14 | $1 | Published |
| 2 | How tool calling works inside the model | `tool-calling-internals` | Tool schemas in the prompt, tool-use blocks, strict mode, parallel calls; malformed-call rate measured with strict on and off | SD13, SD10 | $2 | Published |
| 3 | Reasoning and acting: ReAct, planning and thinking | `react-planning` | ReAct, plan-and-execute, adaptive thinking and effort levels; accuracy vs tokens on a fixed task set | f14 | $5 | Published |
| 4 | Reflection and self-correction | `agent-self-correction` | Reflexion, critique loops, verifier tools (tests); when self-critique helps and when it hurts, measured | a03 | $4 | Published |
| 5 | Context engineering | `context-engineering` | What fills the window; sizing tool results; compaction vs context editing vs memory files; prompt-caching economics on long tasks | SD12, i06 | $5 | Published |
| 6 | MCP: connecting agents to tools | `model-context-protocol` | The protocol, transports, servers; tool search and deferred loading; tool-choice accuracy as tool count grows | a02 | $3 | Published |
| 7 | Multi-agent systems and agent-to-agent protocols | `multi-agent-systems` | Orchestrator-workers, sub-agents, A2A; single agent vs orchestrator on the same tasks (tokens ×, accuracy) | SD23 | $6 | Published |
| 8 | Coding agents | `coding-agents` | How SWE-bench-style tasks are solved: repo search, edit tools, test loops; a 20–30-task mini-benchmark built from real repos | a03, a04 | $10 | Published |
| 9 | Computer-use and browser agents | `computer-use-agents` | Screenshots, actions, the computer toolset; image-token cost; a small sandboxed browser task set | a01 | $8 | Published |
| 10 | Research agents: search, read, cite | `research-agents` | Web search and fetch tools, deep-research loops, citation accuracy checked by hand | a05 | $5 | Published |
| 11 | Evaluating agents | `agent-evals` | SWE-bench, τ-bench, OSWorld, GAIA; pass@k vs pass^k; run-to-run variance and cost-normalized scores, measured | SD15, SD16 | $8 | Published |
| 12 | Long-horizon reliability | `agent-reliability` | Compounding error (p^n), retries, idempotent tools, checkpoints, task budgets, stopping rules | SD11 | $3 | Published |
| 13 | Sandboxing and permissions | `agent-sandboxing` | Least privilege, containers, network and secret isolation, human approval gates (prompt injection itself stays in SD17) | SD17 | $2 | Published |
| 14 | Training models to be agents | `training-agentic-models` | RL in tool environments, verifiable rewards, synthetic environments, trajectory data; papers only | m16, f14 | $0 | Published |
| 15 | Cost and latency of agents | `agent-cost-latency` | Cost per completed task; caching, effort, Haiku workers under a Sonnet lead, batch; measured | SD06, SD09 | $5 | Published |
| 16 | An agent end to end | `agents-in-production` | Finale: one useful agent built and evaluated with everything above (e.g. a docs-maintenance agent), its limits, series review | all | $5 | Published |

## Build an LLM From Scratch (15 parts)

Series slug `llm-from-scratch`, short name "From Scratch", file prefix `t`, category `llm-training`. A GPT/Llama-style model of about 50-125M parameters, trained on the RTX 4060 Laptop GPU (8 GB) on a FineWeb-Edu sample (TinyStories for first quick runs). Code is PyTorch; each part extends one code folder but explains its own piece in full.

| # | Title (working) | Slug | Scope | Builds on | Status |
|---|---|---|---|---|---|
| 1 | What a laptop can train | `build-llm-from-scratch` | Roadmap; compute budget with 6ND; choosing model size, tokens and time | m15, f12 | Published |
| 2 | Training a BPE tokenizer | `train-bpe-tokenizer` | BPE from scratch, vocab size trade-offs, compression measured | f02 | Published |
| 3 | The pretraining data pipeline | `pretraining-data-pipeline` | Download, quality filters, MinHash dedup, shuffling, packing into token shards | f12 | Published |
| 4 | Writing the model | `write-gpt-model` | RMSNorm, RoPE, GQA, SwiGLU in about 200 lines; parameter count checked against the formula | f06, f10, m15 | Published |
| 5 | The training loop | `llm-training-loop` | AdamW, warm-up and cosine schedule, clipping, BF16, gradient accumulation; first loss curve | m09, m10 | Published |
| 6 | Making training fast on one GPU | `fast-llm-training` | torch.compile, SDPA/FlashAttention, fused AdamW, MFU measured | g09, g10 | Published |
| 7 | The pretraining run | `pretraining-run` | The multi-hour run; reading loss curves, spikes, held-out loss, samples over time | t05 | Published |
| 8 | Scaling laws on a laptop | `scaling-laws-experiment` | Five model sizes, a fitted power law, comparison with Chinchilla | m15 | Published |
| 9 | Evaluating a base model | `evaluate-base-model` | Perplexity, bits per byte, few-shot multiple choice | m06 | Published |
| 10 | Supervised fine-tuning | `sft-from-scratch` | Chat template, loss masking, instruction data | f13 | Published |
| 11 | Preference tuning with DPO | `dpo-from-scratch` | Preference pairs, the DPO loss, before/after behaviour | m16 | Published |
| 12 | RL with verifiable rewards (GRPO) | `grpo-from-scratch` | GRPO on arithmetic or format tasks; reward curves | m16, f14 | Published |
| 13 | Synthetic data and distillation | `distillation-synthetic-data` | Teacher-generated data (Haiku via batch, out of the Evals budget, or an open model); logit vs sequence distillation | t10 | Published |
| 14 | Fitting bigger models in memory | `training-memory` | Memory math, activation checkpointing (measured), ZeRO/FSDP stages explained | i10, g13 | Published |
| 15 | From our model to frontier models | `frontier-training-recipes` | Finale: published recipes (Llama 3, DeepSeek-V3, OLMo) vs ours; export, quantize, run in llama.cpp; series review | all | Published |

## Inside the Model: Interpretability (12 parts)

Series slug `llm-interpretability`, short name "Interpretability", file prefix `p`, category `interpretability`. Models run locally: GPT-2 small, Qwen2.5-0.5B/1.5B, Gemma 2 2B with Gemma Scope SAEs, and the From Scratch checkpoints.

| # | Title (working) | Slug | Scope | Builds on | Status |
|---|---|---|---|---|---|
| 1 | Opening the black box | `what-is-interpretability` | Goals, methods, what counts as an explanation | f16 | Published |
| 2 | The residual stream and the logit lens | `logit-lens` | Reading predictions layer by layer; tuned lens | f06 | Published |
| 3 | Linear probes | `linear-probes` | What activations encode; probes for truth and syntax; probe pitfalls | m02 | Published |
| 4 | Attention heads and induction heads | `induction-heads` | Head roles, induction heads and in-context learning, measured | m11 | Published |
| 5 | Activation patching and causal tracing | `activation-patching` | IOI-style patching, locating factual recall | p02 | Published |
| 6 | Superposition | `superposition` | Toy models reproduced; more features than neurons | m13 | Published |
| 7 | Sparse autoencoders | `sparse-autoencoders` | Train an SAE on one layer; explore Gemma Scope features | p06 | Published |
| 8 | Circuits and attribution graphs | `circuit-tracing` | Transcoders and attribution graphs with open tools, if runnable on 8 GB | p07 | Published |
| 9 | Steering with activations | `activation-steering` | Steering vectors, the refusal direction, side effects measured | p03 | Published |
| 10 | What training builds inside a model | `training-dynamics-interpretability` | When induction heads and features form, using From Scratch checkpoints | t07 | Published |
| 11 | Interpretability for safety | `interpretability-for-safety` | Deception and sycophancy probes, model diffing, audits; research-based | p09 | Published |
| 12 | Limits and open problems | `interpretability-open-problems` | Finale: what works, what doesn't, series review | all | Published |

## Beyond Text: Images, Speech and Video (13 parts)

Series slug `multimodal-ai`, short name "Multimodal", file prefix `v`, category `multimodal`. Local models that fit 8 GB (CLIP, a small VLM, SD 1.5 or SDXL-Turbo, Whisper, Kokoro with stock voices); Claude vision via Haiku from the Evals budget.

| # | Title (working) | Slug | Scope | Builds on | Status |
|---|---|---|---|---|---|
| 1 | How AI sees, hears and draws | `multimodal-ai-overview` | Roadmap; everything as tokens or latents | f15 | Published |
| 2 | Vision transformers | `vision-transformers` | Patches, position, ViT measured | f06 | Published |
| 3 | CLIP and contrastive learning | `clip-contrastive-learning` | The contrastive loss, zero-shot classification run locally | m06 | Published |
| 4 | Vision-language models | `vision-language-models` | Connectors (LLaVA style), image-token counts and cost | v02, v03 | Published |
| 5 | Diffusion from scratch | `diffusion-math` | DDPM math; train a tiny diffusion model on the laptop | m04, m07 | Published |
| 6 | Latent diffusion | `latent-diffusion` | VAE, U-Net, classifier-free guidance; Stable Diffusion run and timed | v05 | Published |
| 7 | Diffusion transformers and flow matching | `flow-matching-dit` | DiT, rectified flow (SD3/FLUX family) | v06 | Published |
| 8 | Autoregressive and unified image generation | `autoregressive-image-generation` | VQ tokens, native image generation in LLMs; research-based | v04 | Published |
| 9 | Speech recognition with Whisper | `speech-recognition-whisper` | Log-mel spectrograms, encoder-decoder; WER measured | f15 | Published |
| 10 | Text-to-speech | `text-to-speech` | Kokoro and neural codecs; real-time factor measured | v09 | Published |
| 11 | Audio tokens and voice agents | `voice-agents` | EnCodec/Mimi codecs, speech-to-speech models, latency budget | v10, a01 | Published |
| 12 | Video generation | `video-generation` | Spacetime patches, video diffusion; mostly research | v07 | Published |
| 13 | Serving multimodal models | `multimodal-inference` | Finale: image and audio token costs, encoder caching, series review | i01 | Published |

## Measuring LLMs: Evals and Benchmarks (11 parts)

Series slug `llm-evals`, short name "Evals", file prefix `e`, category `evaluation-reliability`. API runs use `claude-haiku-5-5` through the Batch API; budget $15 (shared with v04 and t13).

| # | Title (working) | Slug | Scope | Builds on | Status |
|---|---|---|---|---|---|
| 1 | Why measuring LLMs is hard | `why-llm-evals-are-hard` | Validity, saturation, Goodhart | SD15 | Published |
| 2 | How benchmarks are built | `how-benchmarks-are-built` | MMLU to GPQA to Humanity's Last Exam; item writing and validation | e01 | Published |
| 3 | The statistics of evals | `eval-statistics` | Confidence intervals, sample size, paired tests; measured on a benchmark subset | m04 | Published |
| 4 | Prompt and harness sensitivity | `eval-harness-sensitivity` | Format, few-shot choice and answer extraction move scores; measured | e03 | Published |
| 5 | Contamination and memorization | `benchmark-contamination` | Detection methods, tested on open models | t09 | Published |
| 6 | Grading open-ended outputs | `grading-generative-outputs` | Reference metrics vs rubric graders vs LLM judges | SD16 | Published |
| 7 | Arenas and Elo rankings | `chatbot-arena-elo` | Bradley-Terry, style control, arena biases | m16 | Published |
| 8 | Code and math benchmarks | `code-math-benchmarks` | pass@k, verifiers, HumanEval to SWE-bench and AIME | a11 | Published |
| 9 | Long-context evals | `long-context-evals` | Needle tests vs RULER-style tasks | i11 | Published |
| 10 | Safety and capability evals | `safety-evals` | Dangerous-capability evals, refusal benchmarks, red-teaming; research-based | e01 | Published |
| 11 | Reading a model card, building your own eval | `reading-model-cards` | Finale: interpreting reported numbers; links SD15 | all | Published |

## AI Frontiers: What's New in AI, Explained (16 parts)

Series slug `ai-frontiers`, short name "Frontiers", file prefix `n`, category `ai-frontiers`. One recent
development per part, explained from primary sources, with a small demo of its own (see AUTHORING.md,
"Research news"). pubDates of Parts 1 to 14 span November 2026, each on or after the development it covers; Parts 15 and 16 were added on 2026-12-03. API runs use
`claude-haiku-5-5` (Sonnet 5.5 for small headline comparisons) under the $70 cap set 2026-11-29.

| # | pubDate | Title (working) | Slug | Scope and primary sources | Demo | Status |
|---|---|---|---|---|---|---|
| 1 | 11-02 | Four AI agents beat Minecraft | `ai-agents-beat-minecraft` | Gemini 4 Argon agents finish Minecraft (arXiv 2610.22319): setup, 27 h run, deaths, programs, cost; what the interface did; series opener | Text crafting-tree game, 1 vs 4 Haiku agents | Published |
| 2 | 11-04 | The open-weight frontier, autumn 2026 | `open-weight-frontier-2026` | Muse Spark Open, Reflection Beam 1.0, GLM-5.3, Kimi K3, MiMo-V2.6-Pro, DeepSeek V4.1; licenses; the open/closed gap (Epoch, Artificial Analysis) | Gap chart from public data; one small open model run locally | Published |
| 3 | 11-06 | 0.1% of pretraining data can plant a backdoor in an agent | `pretraining-poisoning-agent-backdoors` | arXiv 2610.37741; Anthropic's 250-documents study (2025); what survives SFT, DPO, RLVR | Poison a small model's fine-tune, then clean SFT; attack success with CIs | Published |
| 4 | 11-09 | When a model is too good at finding bugs | `ai-vulnerability-discovery-mythos` | Claude Mythos Preview and Project Glasswing (Apr 2026), Firefox fixes, AISI evals, CyberGym; Fable 5.2 and Mythos 5.2 (Nov 9); staged release | Defensive: Haiku/Sonnet find planted bugs in self-written snippets | Published |
| 5 | 11-11 | Diffusion language models | `diffusion-language-models` | DiffusionGemma, LLaDA2.0, Mercury 2, Nemotron diffusion; masked diffusion for text; arXiv 2611.32223 | Small open diffusion LM: speed and quality vs steps | Published |
| 6 | 11-13 | Hundreds of agents, one git repo | `gitswarm-agent-swarms` | GitSwarm (arXiv 2610.04862), IMOProofBench-Advanced; s3 swarms (2611.08615) | Haiku agents sharing a git repo vs one agent | Published |
| 7 | 11-16 | AI is solving Erdős problems | `ai-erdos-problems-math` | OpenAI's unit-distance counterexample, Erdős problems solved with AI, Lean verification, FrontierMath Erdős; DeepMind verified quantum programs (2611.09822) | Counterexample search with a Python verifier | Published |
| 8 | 11-18 | World models: Genie 4 | `world-models-genie` | Genie 3, Project Genie, Genie 4 (Oct 27): frame-by-frame interactive generation, memory, audio | Tiny next-frame predictor on a gridworld; compounding error | Published |
| 9 | 11-19 | Language models can rewrite their own weights | `llms-rewrite-own-weights` | arXiv 2611.21885: self-rewriting, the repair task, scale; reconcile the abstract's 6.6 points with §1's 57.2% to 58.3% | Haiku repairs a noise-damaged small model through a Python sandbox | Published |
| 10 | 11-21 | Do you still need long context? | `long-context-vs-compaction` | arXiv 2611.05306, AutoCompact 2610.02163, Cache Engineering 2610.28577, MemoryTax 2610.29823 | Full context vs compaction on a long task: accuracy and cost | Published |
| 11 | 11-23 | Self-improving agents without new weights | `self-improving-agents` | MASS 2610.12176, Harness² 2610.14224, 2611.23219, GUARD 2611.23476, 2610.25858, No Second Run 2611.10719 | Haiku rewrites its own prompt/harness; train vs held-out gain | Published |
| 12 | 11-25 | Agents that do ML engineering | `agents-ml-engineering` | CompoundingKernel 2611.19230, QDA 2611.23388, AutoRL 2611.17790, LoGRA 2610.06647 | Agent tunes a quantization or kernel recipe on the laptop GPU | Published |
| 13 | 11-27 | Thinking without words: latent reasoning | `latent-reasoning` | Hybrid Reasoning Agents 2610.18861, Latent Lattice LMs 2611.21608, In-Place Test-Time Training (ICLR 2026) | Small probe or toy demo if cheap | Published |
| 14 | 11-30 | November 2026's frontier models | `frontier-models-november-2026` | Fable 5.2, GPT-6.2 Astra/Sol, Gemini 4 family, Qwen4-Max from vendor posts and model cards; how to read launch charts; series recap | Re-plot vendor charts; small spot check | Published |
| 15 | 12-01 | Can a model learn without forgetting? Google's sleep framework | `sleep-framework-continual-learning` | arXiv 2606.03979v2 and the Google Research post (Oct 27); SEAL v1 vs v2; Nested Learning (2512.24695) | Four days of made-up facts on SmolLM2-135M: new branch vs shared branch, with and without rehearsal, and a toy sleep cycle | Published |
| 16 | 12-03 | Dream-RSI: replaying an agent's past searches to improve the next | `dream-rsi-replay-exploration` | arXiv 2609.14858v2 (v1 compared), google-research/dream-rsi, dream-rsi.com | 300 random exploration policies on circle packing: replay score vs fresh runs, easy and hard targets (CPU, $0) | Published |

Backups if a source fails verification: EmbeddingGemma 2 (2610.37364), "A Heart Means Recursion" (2610.36449), Training Foundation Models with a Single Algorithm (2610.40564).

## Coding Agents in Practice: Mastering Claude Code (16 parts)

Series slug `claude-code`, short name "Claude Code", file prefix `c`, category `coding-agents` (new). The 12th
series, planned 2026-12-13. It covers how to drive and configure a real coding agent, measured: every major Claude Code
feature, the Agent SDK (Python, TypeScript and the unofficial Java SDK), and opencode. Agent mechanics stay
in Agentic AI (a05 context, a06 MCP, a07 multi-agent, a08 coding agents, a13 sandboxing, a15 cost): link, do
not repeat. pubDates run every two days from 2026-12-01 to 2026-12-31. All parts are written first and
pushed in reviewed batches of four, even when a pubDate is still ahead.

Demos run Claude Code headless (`claude -p --output-format stream-json`) on the user's own subscription
login, never on an API key (unset `ANTHROPIC_API_KEY`; `--bare` ignores the login, so it is not used).
They are logged in `code/claude-code/lab/cc_usage.jsonl` with the CLI's list-price `total_cost_usd`
estimate, labeled "list-price estimate, not a charge". Per-part run caps (about 150 Haiku-scale and 30
Sonnet runs) keep usage ordinary. Runs that need a key (API-key SDK mode, if shown) use the `claude-code`
pool in `ledger.py`: $30, $5 of it reserve, Sonnet/Haiku 5.5 only. opencode never uses an Anthropic key. Published lab code tells readers to use their
own `/login` or API key. Part 1 records the isolation check: demos load none of the user's own CLAUDE.md,
plugins, hooks or MCP servers.

| # | pubDate | Title (working) | Slug | Features covered | Measured demo | Builds on | Status |
|---|---|---|---|---|---|---|---|
| 1 | 12-01 | How Claude Code works: the agent loop in your terminal | `how-claude-code-works` | Install; surfaces (CLI, desktop, web, IDE, mobile and remote control, Slack); built-in tools; a traced session; what the evidence says (METR RCT 2025 and the Feb 2026 update, SWE-Bench Pro, Terminal-Bench 3.0); the series lab | One task traced step by step through stream-json; 28-task baseline pass rate | a01, a08 | Planned |
| 2 | 12-03 | The workflow that works: explore, plan, code, verify | `claude-code-workflow` | Best practices; plan mode; specific prompts; giving it a way to verify; interrupting; `/rewind` checkpoints; commits and PRs | Vague vs specific prompt × with/without tests × plan mode on/off: pass rate, turns, tokens | a03, a04 | Planned |
| 3 | 12-05 | CLAUDE.md and memory | `claude-md-memory` | Memory hierarchy, `@` imports, `.claude/rules`, auto memory, `/init`, `/memory`, AGENTS.md | No file vs `/init` vs short curated vs bloated: adherence to 5 repo conventions, tokens | a05 | Planned |
| 4 | 12-07 | Managing the context window | `claude-code-context` | `/context`, `/compact`, `/clear`, auto-compaction, sessions (continue, resume, fork), prompt caching, large codebases | One long session vs `/clear` between tasks vs compaction: accuracy, tokens, cache-read share | a05, SD06 | Planned |
| 5 | 12-09 | Permissions, modes and sandboxing | `claude-code-permissions` | Settings hierarchy; allow/ask/deny rules; default, acceptEdits, plan, auto, dontAsk, bypassPermissions; the auto-mode classifier; sandbox; devcontainer | Permission prompts per task by mode; a planted prompt-injection README (defensive, toy) with and without the sandbox | a13, SD17 | Planned |
| 6 | 12-11 | Skills and slash commands | `claude-code-skills` | Built-in commands; SKILL.md; progressive disclosure; commands merged into skills; bundled and background skills; the open standard | A release-checklist skill: trigger rate by description quality; tokens vs the same text in CLAUDE.md | c03 | Planned |
| 7 | 12-13 | Subagents and custom agents | `claude-code-subagents` | Built-in Explore, Plan and general-purpose; `.claude/agents/*.md`; context isolation; parallel subagents; agent view | Codebase Q&A with and without Explore: main-context tokens, total tokens, accuracy | a07 | Planned |
| 8 | 12-15 | Hooks: rules that always run | `claude-code-hooks` | Hook events, matchers, exit codes and JSON output, security | "Format and test" as a CLAUDE.md instruction vs a hook: compliance rate; a dangerous-command block | c03 | Planned |
| 9 | 12-17 | MCP in Claude Code | `claude-code-mcp` | `claude mcp add` (stdio, HTTP), scopes and `.mcp.json`, tool search, resources and prompts, managed MCP; Chrome and computer use pointers | Tool-definition tokens with 1/5/15 servers, tool search on/off; tool-choice accuracy; a small custom server | a06 | Planned |
| 10 | 12-19 | Plugins, marketplaces and customization | `claude-code-plugins` | Plugin manifest; bundling skills, agents, hooks and MCP; marketplaces; plugin security; output styles, status line, keybindings, mods | Parts 6-9 packaged as one plugin from a local marketplace; startup context cost per plugin | c06-c09 | Planned |
| 11 | 12-21 | Headless Claude Code, CI and code review | `claude-code-headless-ci` | `claude -p`, output formats, `--json-schema`, `--max-turns`; GitHub Actions, GitLab; managed Code Review, `/code-review`, ultrareview (explained); approvals, PR Steward, `/ship`; scheduled tasks and routines | Headless reviewer on 20 diffs with planted bugs: detection rate, false positives, tokens; an Actions run on a private throwaway repo only with the user's go | SD15 | Planned |
| 12 | 12-23 | Working in parallel | `claude-code-parallel` | Worktrees, background tasks, agent teams, workflows, cloud sessions, remote control, cross-session messaging, `/goal` | 4 independent tasks, sequential vs parallel worktrees: wall time, tokens, merge conflicts | a07, a12 | Planned |
| 13 | 12-25 | Build your own agent with the Claude Agent SDK | `claude-agent-sdk` | Python and TypeScript: `query()` vs client, in-process MCP tools, hooks, `canUseTool`, sessions, subagents, structured output, cost tracking, hosting; the policy on SDK products and API keys | A small repo-maintenance agent in Python with a short TypeScript twin: runs, cost, failure modes | a01, a16 | Planned |
| 14 | 12-27 | The Agent SDK in Java | `claude-agent-sdk-java` | `in.vidyalai:claude-agent-sdk-java` (unofficial, maintained by VidyalAI): transport and control protocol, sealed types and records, virtual threads, `@Tool`, hooks, permission callbacks, session store, parity with the Python SDK | Part 13's agent ported to Java: same task results, latency and code size side by side | c13 | Planned |
| 15 | 12-29 | OpenCode: an open-source coding agent | `opencode-coding-agent` | anomalyco/opencode (MIT): client/server, providers, Build/Plan agents and subagents, `opencode.json`, AGENTS.md, permissions, MCP, LSP, plugins, GitHub; Claude access rules | Free models only (opencode's free tier or a local open model on the laptop GPU), never an Anthropic key or the subscription: the 28-task set if they work; if no free model is usable, the part is a walkthrough without a demo (user decision 2026-12-13) | a08 | Planned |
| 16 | 12-31 | A coding-agent playbook | `coding-agent-playbook` | Finale: model and effort, fast mode, cost and usage, OTel monitoring, managed settings, Bedrock/Vertex/Foundry and gateways, a security checklist; series review | One feature built with the default vs the fully configured setup; Haiku vs Sonnet and effort levels | all | Planned |

Sources: code.claude.com/docs (index at `llms.txt`), the Anthropic Academy courses (Claude Code 101, Claude
Code in Action, Introduction to subagents, Introduction to agent skills), Anthropic engineering posts, the
METR study and its 2026 update, official leaderboards only, opencode.ai/docs, and the Java SDK's own docs.

## The AI-Native SDLC: From Intent to Production (16 parts)

Series slug `ai-native-sdlc`, short name "AI SDLC", file prefix `s`, category `software-delivery` (new). The 13th
series, planned 2026-12-19. It covers how software delivery changes when agents write most of the code: the
process, with Claude Code as the worked example. Tool features stay in Coding Agents in Practice: link, do not
repeat (overlap table below). pubDates run on odd days from 2027-01-01 to 2027-01-31; each part is pushed, in
order, as it finishes, even when its pubDate is still ahead.

Demos share one sample app, a library-loans service, with a frozen set of change requests, each with a hidden
fact sheet and hidden acceptance tests (`code/ai-native-sdlc/`). Claude runs use the claude-code lab runner on a
subscription login; no API spend is planned. Parts 9-11 and 16 use a throwaway GitHub repo.

| # | pubDate | Title (working) | Slug | Covers | Measured demo | Status |
|---|---|---|---|---|---|---|
| 1 | Jan 1 | What Is an AI-Native SDLC? | `ai-native-sdlc-explained` | Six stages; the file chain intent → spec → plan → PR → release → alert; what the evidence says; other frameworks | Sample app baseline: each change request given as one line, scored on hidden acceptance tests | Published 2026-12-19 |
| 2 | Jan 3 | Find Your Bottleneck | `sdlc-bottleneck` | Mapping wait vs work time per stage; crawl/walk/run; choosing the first fix | PR history of 6-8 open-source repos, stage by stage, plus a queue simulation: code 5x faster, review unchanged | Published 2026-12-19 |
| 3 | Jan 5 | Measuring Delivery | `ai-delivery-metrics` | One speed and one quality number; DORA metrics; why PR counts mislead; revert-rate definitions | The same repos ranked under different metric definitions: how often the answer flips | Published 2026-12-19 |
| 4 | Jan 7 | Capturing Intent | `intent-md` | `intent.md`, interviewing the requester, open questions, the product owner's role | One-shot vs interview against a simulated requester with a hidden fact sheet: constraints captured | Published 2026-12-19 |
| 5 | Jan 9 | From Intent to Spec | `spec-driven-development` | Numbered requirements, acceptance criteria, policies as skills, conflicting policies; the ESEM 2026 null result | One-liner vs intent vs spec: acceptance tests passed, cost; planted policy conflicts spotted | Published 2026-12-19 |
| 6 | Jan 11 | Building to a Plan | `plan-as-contract` | `plan.md` as contract, small batches, drift, one source of truth | Diff vs plan across runs: undeclared files, missed requirements, with and without a drift check | Published 2026-12-19 |
| 7 | Jan 13 | Tests as Proof | `verifying-agent-code` | Definition of done, failing test first, protected tests, what green means | Mutation score of agent-written tests; how often a fix edits the test instead | Published 2026-12-19 |
| 8 | Jan 15 | Evals for Your Agent Setup | `agent-config-evals` | Evals in CI when CLAUDE.md, skills, hooks or model change; incident to permanent case; `/eval-builder` | Seeded bad config changes: share caught by task count and repeats, cost per gate run | Published 2026-12-19 |
| 9 | Jan 17 | Code Review at Agent Speed | `risk-tiered-code-review` | Risk tiers, `REVIEW.md`, shadow mode, when fewer approvals are safe | Risk classifier in shadow mode on real merged PRs, including later-reverted ones: share fast-tracked, bad PRs let through | Published 2026-12-19 |
| 10 | Jan 19 | Approval Gates That Hold | `approval-gates-agents` | Branch protection, code owners, environments, release hooks, separation of duties | GitHub repo: a list of bypass attempts against each layer, and which ones hold | Published 2026-12-19 |
| 11 | Jan 21 | CI/CD When Changes Multiply | `ci-cd-for-agents` | Test impact analysis, flaky tests, agent CI triage, per-environment deploy tools, rollback | Test selection replayed on real commit history: tests skipped vs failures missed; one staged release and rollback | Published 2026-12-19 |
| 12 | Jan 23 | From Incident Back to Intent | `incident-to-intent` | Control bands, drift rules, read-only diagnosis, runbooks, on-call agents | Simulated service with seeded faults: false alarms, detection delay, correct diagnoses | Published 2026-12-19 |
| 13 | Jan 25 | Securing the Agent Pipeline | `securing-ai-sdlc` | Threat model by stage, untrusted tickets and PR text, agent identity, scoped tokens, audit trail | Harmless planted instructions in tickets, PRs and logs: what each stage's controls stop | Published 2026-12-19 |
| 14 | Jan 27 | Legacy Code and Monorepos | `ai-sdlc-legacy-code` | Repo maps, per-area commands, characterization tests first, choosing a safe start | Change tasks on a large open-source repo with and without a repo map: success, tokens | Published 2026-12-19 |
| 15 | Jan 29 | Roles and a 30-Day Rollout | `ai-sdlc-rollout` | Who owns what, pilot team, expand/hold/stop, sharing standards | How many PRs a pilot needs before a change in revert rate is visible (simulation) | Published 2026-12-19 |
| 16 | Jan 31 | The Whole Loop, Measured | `ai-native-sdlc-playbook` | One change from intent to incident and back; templates; series review | Full loop vs one-shot on held-back change requests: quality, cost, time, human decisions | Published 2026-12-19 |

### Overlap with earlier series

| Topic in the course/article | Already covered in | What the new series does |
|---|---|---|
| Plan mode | Claude Code 2 | Links to it. Adds `plan.md` as a committed contract, and checks the diff against it |
| CLAUDE.md, skills, hooks | Claude Code 3, 6, 8 | Links. Adds policies with owners, and where each rule must be enforced |
| Parallel sessions, subagents | Claude Code 7, 12 | Links only; no new part |
| Feedback loop, "give it a check" | Claude Code 2, 8 | Links. Adds whether the agent's own tests prove anything |
| Evals, error bars, repeat runs | Agentic AI 11, Evals 3 and 11, System Design 15 | Links. Adds evals as a gate on agent config changes |
| AI review finding bugs | Claude Code 11 (20 PRs, planted bugs) | Doesn't re-measure detection. Adds who must approve what, and shadow mode |
| Permissions, sandbox, injection | Claude Code 5, Agentic AI 13, System Design 17 | Links. Adds release gates, identity and audit trail |
| Rollback, incidents | System Design 24 (prompt rollback) | Links. Adds agent-run code deploys and incident to `intent.md` |
| Managed settings, telemetry, cost | Claude Code 16 | Links. Adds delivery metrics and team rollout |
| Does AI speed developers up (METR) | Claude Code 1 | One-line recap and link |

**Highest overlap risk:** Parts 6, 8 and 13. Their briefs must list the older article's headings and say what is new.

Sources: the Claude Academy course "The AI-native SDLC playbook", the claude.com playbook (2026-08-21) and "path to an
AI-native SDLC" (2026-12-17) articles, code.claude.com/docs, company practice reports (labeled as
company-reported), DORA, the Harvard 655-firm working paper, the ESEM 2026 spec study and recent arXiv work.
