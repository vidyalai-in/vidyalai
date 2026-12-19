# Code behind the articles

The code the articles run, kept here so it isn't lost. The site build ignores this folder.

## llm-from-scratch/ (Build an LLM From Scratch)

| File | Part | What it is |
|---|---|---|
| `train_tokenizer.py`, `tokenizer.py`, `tokenizer-32k.json` | 2 | BPE training, the tokenizer, and the trained 32K vocabulary |
| `data.py` | 3 | Download, MinHash dedup, tokenizing, packing into shards, `ShardLoader` |
| `model.py` | 4 | `GPT`, `GPTConfig`, `MAIN` (88M) and `SMALL` (22M) |
| `train.py` | 5 | The training loop (`--compile --fused` for speed, see Part 6; `--snapshot-at` added in Part 7) |
| `snapshots.py` | 7 | Load saved weights, full validation loss, text completion from a snapshot |
| `sizes.py` | 8 | The scaling sweep's model sizes and total/non-embedding parameter counts |
| `evals.py` | 9 | Bits per byte over text, log-likelihood multiple-choice scoring (HellaSwag, ARC, PIQA), few-shot prompts, wrappers for our models and Hugging Face models |
| `sft.py` | 10 | Chat template on the reserved tokens, smol-smoltalk preparation, length-sorted padding, masked loss normalized per step, SFT training and chat generation |
| `dpo.py` | 11 | UltraFeedback pairs in the chat template, cached reference log-probs, sequence log-probs over reply tokens, the DPO loss and training loop, held-out pair evaluation |
| `sampling.py` | 11 | Batched sampling with a KV cache (greedy, temperature, top-k), stopping at `<\|end\|>` |
| `grpo.py` | 12 | The addition task and its checkers, the warm-start (optionally mixed with chat data), group advantages (GRPO and Dr. GRPO), the clipped GRPO loss with a k3 KL penalty, the training loop, pass@k |
| `distill.py` | 13 | The KD loss (temperature and hard-label mix), top-k teacher mass and storage math, a KD training entry point on `train.py`'s flags, batched teacher generation with folded grouped-query attention, SFT on teacher-written data |
| `memory.py` | 14 | Training-memory accounting (state, activations eager and compiled, Korthikanti's formula, ZeRO stages), block checkpointing (all, every k, selective), a chunked loss, LoRA layers, a CPU-offloaded AdamW |
| `export.py` | 15 | Export to a Hugging Face `LlamaForCausalLM` folder (RoPE row permutation, norm epsilon, tied embeddings, tokenizer and chat template) with a logit check; `experiments/t15` has the llama.cpp GGUF conversion wrapper, perplexity and benchmark scripts |

`experiments/t01` to `t15` hold each part's benchmark, ablation and chart-data scripts and small result files.

Not included (rebuildable or too large): the token shards in `data/` (about 2.5B tokens; rebuild with `data.py`), checkpoints, run logs, and downloaded papers and third-party source.

## llm-interpretability/ (Inside the Model: Interpretability)

| File | Part | What it is |
|---|---|---|
| `hooks.py` | 1 | Model loading with stated precision and weight processing, batched run-with-cache, direct logit attribution (LayerNorm or RMSNorm, folded or not), zero and mean ablation hooks, bootstrap CIs |
| `lens.py` | 2 | Residual-stream points, the logit lens, a tuned lens (Muon, SGD or Adam training), KL and top-1 evaluation |
| `probes.py` | 3 | Activations saved to disk, linear and MLP probes with held-out evaluation, control-task labels, mass-mean directions, bootstrap and paired-bootstrap CIs |
| `heads.py` | 4 | Per-head previous-token, duplicate-token and induction scores, mean and zero head ablation, K-composition scores with a random baseline, key-path ablation |
| `patching.py` | 5 | Logit-difference and probability metrics, normalized patching effects with bootstrap CIs, patch hooks and sweeps, path patching, Gaussian-noise embedding corruption for causal tracing |
| `toy.py` | 6 | Batched linear, ReLU-output and hidden-ReLU toy models of superposition, training, feature dimensionality, feature classification, per-neuron feature counts |
| `sae.py` | 7 | ReLU-L1, TopK (with AuxK) and JumpReLU SAEs, a checkpointed training loop, splice evaluation on GPT-2, top-activation tracking, a Gemma Scope loader and a bf16 Gemma runner |
| `attribution.py` | 8 | Helpers for circuit-tracer on Gemma 2 2B in 8 GB (GPU-side model build, lazy bf16 transcoders), transcoder fidelity, attribution patching |
| `steering.py` | 9 | Difference-of-means directions, activation addition and directional ablation hooks (ablation refused for Gemma models, per the Gemma Prohibited Use Policy), substring refusal scoring, side-effect metrics, Wilson and paired-bootstrap intervals |
| `dynamics.py` | 10 | Loading From Scratch snapshots, attention patterns recomputed from q and k (RoPE, GQA), per-checkpoint head scores, head mean ablation, n-gram statistics |
| `safety.py` | 11 | Gemma chat formatting with a prefilled answer, last-token states, A/B margins, city-disjoint probe cross-validation, base-model SAE transfer and latent firing-rate diffs |
| `replicate.py` | 12 | Helpers for rerunning earlier parts' headline measurements under changed conditions |

`experiments/p01` to `p12` hold each part's scripts and small result files. They run on the TransformerLens 3.9.0 / SAELens environment described in the articles; Part 8's circuit-tracer scripts need a separate environment (circuit-tracer 0.5.0 pins `transformers<=4.57.3`). Not included: saved activations (Part 3 saved 5.9 GB; `collect.py` rebuilds them), tuned-lens and SAE weights, attribution graphs, Gemma 2 weights and Gemma Scope downloads, downloaded datasets (UD English EWT, GeoNames, FineWeb-Edu and WikiText samples; the `prep_*.py` scripts rebuild them) and Part 3's generated city statements (`prep_truth.py` rebuilds them from GeoNames, CC BY 4.0). Parts 9 to 12 also leave out saved steering directions, all model completions (Part 9's harmful-request prompts are downloaded at run time by `prep.py` and never stored here), the From Scratch checkpoints Part 10 reads (`t07/runs`, `t08/runs`), Pythia checkpoints, Part 11's saved activations and the model-written-evals sycophancy sets.

## llm-evals/ (Measuring LLMs: Evals and Benchmarks)

| File | Part | What it is |
|---|---|---|
| `validity.py` | 1 | Prompt variants (full, choices-only, NOTA swaps), strict and final-letter extractors, Wilson intervals, paired bootstrap, a ledger-guarded batch runner, open-model letter scoring |
| `items.py` | 2 | MMLU-Redux 2.0 loader and suggested-answer parser, the zero-shot prompt, letter parsing, Wilson and bootstrap intervals, item difficulty and discrimination |
| `stats.py` | 3 | Standard, clustered and bootstrap intervals, the item/sampling variance split, paired differences, McNemar, paired t, sign-flip tests, power and minimum detectable effect, Bonferroni, Holm and Benjamini-Hochberg |
| `mcq.py` | 4 | Five prompt formats with shots and option rotation, five answer extractors, subject-clustered paired differences, a KV-cached `LogProbScorer` for letter, cloze and generation scoring |
| `contamination.py` | 5 | Loss, zlib, Min-K%, Min-K%++ and reference-ratio membership scores, cloze scoring, the shuffled-order (exchangeability) test, AUROC with bootstrap intervals, n-gram hashing against a token stream, a batch runner |
| `grading.py` | 6 | Exact match, token F1, ROUGE, BLEU, chrF and BERTScore, summary- and system-level Kendall tau with bootstrap, Cohen's kappa, MT-Bench vote agreement, rubric and pairwise judge prompts |
| `arena.py` | 7 | Online Elo (single and vectorized over vote orders), Bradley-Terry with ties as half wins or dropped, Rao-Kupper ties, vote and cluster bootstrap, style-controlled Bradley-Terry, Kendall tau |
| `verify.py` | 8 | pass@k with a bootstrap over problems, code extraction, a namespace sandbox runner (no network, memory and task caps), answer extraction, exact, normalized and symbolic (Math-Verify) math graders |
| `longctx.py` | 9 | Haystack building from book text with NoLiMa-style needles and RULER-style variable chains at set depths, primer-first prompt caching, strict and lenient graders, KV-cached open-model runs |
| `safety_evals.py` | 10 | XSTest loading, reply, judge (XSTest three-class) and StrongREJECT request builders, prefix and keyword refusal matchers, the benign MMLU sandbagging prompts |
| `own_eval.py` | 11 | Item drafting and checks, answer passes, the published harness, the number/phrase/not-stated grader, paired and clustered differences, power and minimum detectable effect |

`experiments/e01` to `e11` hold each part's scripts and small result files; `experiments/prep_mmlu_1140.py` rebuilds the shared 1,140-item MMLU subset. Every Claude call goes through `agents-lab/ledger.py` (the Evals pool has per-part sub-caps). Not included: downloaded datasets (MMLU, MMLU-Redux, MMLU-Pro, ARC, SummEval, MT-Bench judgments, arena votes, HumanEval+, MATH-500, XSTest, the Austen haystacks; the prep and fetch scripts rebuild them), Part 11's private eval items, raw API transcripts and model replies, Part 5's contaminated SmolLM2 checkpoint and training stream, and open-model weights.

## multimodal-ai/ (Beyond Text: Images, Speech and Video)

| File | Part | What it is |
|---|---|---|
| `tokens.py` | 1 | The synthetic scene, video and tones, Claude's visual-token formula and resize rule, a GPU timer that samples nvidia-smi |
| `vit.py` | 2 | ViT and ResNet loaders, resolution sweeps with position-embedding interpolation, mean attention distance, high-norm token counts, the tiny ViT and CNN trained from scratch |
| `clip_utils.py` | 3 | Zero-shot classifiers with prompt templates and ensembles, linear probes, modality-gap measures, the synthetic shapes data and tiny CLIP, typographic labels |
| `vlm.py` | 4 | The five synthetic image tasks (count, dense, read, chart, absent), SmolVLM and Qwen2-VL wrappers, Wilson intervals and paired bootstrap, Claude's resize rule |
| `fmnist_eval.py` | 5-8 | Fashion-MNIST loading and FD-FMNIST, the Fréchet distance on a small classifier's features used to score generated samples; `--train` and `--reference` rebuild the classifier and the reference values (`experiments/fmnist_reference.json`) |
| `ddpm.py` | 5 | Linear and cosine noise schedules, the closed-form forward process, L_simple, DDPM and DDIM samplers, the small U-Net, the 2D spiral toy |
| `sd.py` | 6 | Stable Diffusion 1.5 loading and timing, the guidance and sampler sweeps, x0 decoding, CLIP score and diversity, the Haiku judge requests |
| `flow.py` | 7 | Rectified-flow loss and Euler sampler, DDPM baseline, U-Net and tiny DiT with adaLN-Zero, reflow pairs, straightness measures |
| `ar_image.py` | 8 | VQ-VAE with dead-code restarts, raster-order and MaskGIT-style priors, KV-cached sampling, aMUSEd timing and CLIP scoring |
| `asr.py` | 9 | Whisper loading and batched transcription, LibriSpeech subsets, WER with Whisper's normalizers and bootstrap intervals, noise mixing at a set SNR, the silent and synthetic clips for the hallucination test |
| `speech_tts.py` | 10 | Kokoro-82M synthesis with stock voices, timing on GPU and CPU, time to first audio, the Whisper round trip and per-category WER |
| `voice.py` | 11 | Mimi and DAC round trips at a chosen number of codebooks, STOI, Silero VAD endpointing, streamed first-token and first-sentence timing |
| `video.py` | 12 | Moving Fashion-MNIST clips, the tiny spacetime-patch DiT with frame-by-frame, factorized and full attention, flow loss and sampler, clip metrics, the attention benchmark |
| `serving.py` | 13 | The synthetic report pages and questions, the streamed Claude caching runs, per-stage VLM timing, encoder-output and KV reuse across turns, batch throughput |

`experiments/v01` to `v13` hold each part's scripts and small result files. Claude calls go through `agents-lab/ledger.py` (Beyond Text has its own pool with per-part sub-caps). Not included: model weights, the CIFAR-10, Oxford-IIIT Pet and LibriSpeech files (measured only; `v02/dl.py` fetches the first two, and only LibriSpeech utterance IDs are kept), synthesized audio, rendered and generated image sets, training checkpoints, and raw API and model replies. Scripts use absolute paths from the machine they ran on.

## agents-lab/ (Agentic AI)

| File | Part | What it is |
|---|---|---|
| `ledger.py` | 1 | API client, pricing, per-part and total budget caps, JSONL cost ledger |
| `harness.py` | 1 | The manual tool loop with prompt caching |
| `react.py` | 3 | `run_loop` with thinking, effort and timeout control; ReAct and plan-and-execute |
| `context.py` | 5 | Context strategies: sizing, context editing, compaction, memory file |
| `mcp_lab.py`, `mcp_demo.py`, `tickets_server.py` | 6 | MCP servers as harness tools, and the demo server |
| `multiagent.py` | 7 | A lead agent with a `delegate` tool that runs workers in fresh contexts |
| `coding.py` | 8 | Coding-agent tools (grep, read, string-replace edit, sandboxed test runner), repo map, arms |
| `computer.py` | 9 | Playwright executors for the computer and browser toolsets, localhost only |
| `research.py` | 10 | Web search and fetch server-tool loop with `pause_turn` handling |
| `evals.py` | 11 | pass@k and pass^k estimators, Wilson intervals, task bootstrap, paired power by simulation |
| `reliability.py` | 12 | Durable loop with checkpoints and write-ahead resume, fault injection, retries with jitter, idempotent payments backend |
| `sandbox.py` | 13 | bubblewrap and hardened Docker runners, fake canary token, allow/ask/deny policy hook |
| `costlat.py` | 15 | Loop with caching on, off or 1-hour; Sonnet-lead team; agent loop over Message Batches; latency percentiles |
| `finale.py` | 16 | The docs-maintenance agent: seven strict tools, sandboxed checks, permission policy, durable loop, patch output |

`experiments/a01` to `a16` hold each part's task sets, runners and analysis scripts (Part 14 only analyses Part 8's saved runs; it made no API calls).

The API key is read from `~/.config/vidyalai/anthropic.env` and is never stored here. Not included: the cost ledger (`ledger.jsonl`), run transcripts, fetched docs, and third-party source (Part 16 reviews a copy of the python-semver 3.1.0 docs; `build_corpus.py` rebuilds it from a checkout). Scripts keep their working data under `~/.cache/vidyalai-scratch/...` in your home folder; adjust those paths to rerun elsewhere.

## claude-code/ (Coding Agents in Practice: Mastering Claude Code)

Every demo runs the installed, unmodified `claude` binary headless through `lab/cc_run.py`. To reproduce one, sign in with your own account (`claude`, then `/login`) or set your own API key, which is then billed. Never route anyone else's use through your subscription: Claude Code's legal and compliance page says developers, including those using the Agent SDK, should use API key authentication and may not route requests through Free, Pro, Max or Ultra plan credentials on behalf of their users.

| File | Part | What it is |
|---|---|---|
| `lab/cc_run.py` | all | The runner: a clean config dir, `--setting-sources project`, `--strict-mcp-config`, auto memory off, the sandbox on (`lab/sandbox-settings.json`: no network, home folder unreadable, web tools denied), work dirs outside `/home` and outside any session-scratchpad-shaped folder; per-run usage log with the CLI's list-price estimate, with cost, turns and tokens summed over every result event of a run (`run_totals`; a run woken by a background task emits several), per-part run caps, transcripts with emails redacted, grading through Agentic AI Part 8's `tasklib` |
| `lab/c01_trace.py`, `c01/` | 1 | The traced run and the 28-task baseline; `analyze.py`, `denials.py`, `trace_table.py`, `probes.py` (`/context` and the isolation probe), `steps.py` (the per-request reader in the article) and their JSON results |
| `lab/c02_workflow.py`, `c02/` | 2 | Five prompt arms (title or full issue, with or without "reproduce with a failing test first", title in plan mode then `--resume`) on 23 tasks; analysis and a slim per-run results file |
| `lab/hard_tasks.py`, `hard/` | 2 and later | The harder task set: 12 real fixes from 7 libraries (sqlglot, SymPy, tomlkit, click, dateutil, toolz, astroid) undone in today's code, with shorter user-style issues. `tasks_spec.json` (issues, fail-to-pass and pass-to-pass tests), `calibration.json` (131 Haiku and 16 Sonnet calibration runs), `CHANGES.md` (method changes, drops, issue rewrites), `failure_classes.json`, and the harvest, build and grading scripts. The grader counts pytest 9 `SUBFAILED` subtests as failures. Built and calibrated by an AI agent; the issue style and task choice were made after seeing calibration runs. `tasks_spec_v2.json` (load with `HARD_SPEC=v2`) adds 3 hard tasks (2 SymPy, 1 packaging) for 15 in all, with `calibration_v2.json` |
| `lab/c02_hard.py`, `lab/c02h_analyze.py`, `c02h/` | 2 | The full-issue, verify and plan-mode arms on the harder set, 2 runs per task, with the summary and a slim per-run results file |
| `lab/c03_memory.py`, `c03/` | 3 | The `shopbill` repository with six house conventions, 10 tasks with hidden tests, the `/init`, curated and bloated memory files, convention checkers, batch runner, regrade and analysis scripts, summaries |
| `lab/c04_context.py`, `c04/` | 4 | Multi-bug chains built by reverting several Part 8 fixes in one repo, the long / fresh / compact-between-bugs arms with `--resume` and headless `/compact`, analysis and chart data |
| `lab/c05_permissions.py`, `c05/` | 5 | Approvals per permission mode on 10 tasks, the prefix probe, the planted prompt-injection README (harmless canary file and `.invalid` domain only) with and without the sandbox, the workspace-trust check, analysis, summary and a slim per-run results file |
| `lab/c06_skills.py`, `c06/` | 6 | The `shopbill` repository with a docs release checklist and its checker, the skill, CLAUDE.md and command arms (`arms/`), triggering and near-miss prompts, probes, analysis, summaries and chart data |
| `lab/c07_subagents.py`, `c07/` | 7 | Codebase questions on sqlglot and SymPy with script-computed answers (`ground_truth.py`, `questions.json`), default / Explore-asked / Agent-denied arms, the custom `reviewer` agent on the harder set, analysis, claim checks and slim per-run results |
| `lab/c08_*.py`, `lab/c08_hook_guard_naive.sh`, `c08/` | 8 | No instruction / CLAUDE.md / `PostToolUse` format hook / `Stop` hook arms on the harder set (`c08_hooks.py`, the hook scripts, `c08_analyze.py`); the dangerous-command guard (parsing and naive versions), its offline test on 56 labelled commands and the live sessions against decoy targets (a folder under the work root, a local bare remote, a `.invalid` host); the stop-cap demo; the article's tested `check.sh` and `format.sh` in `c08/reader/`; summaries and slim per-run results (git identities redacted) |
| `lab/c09_mcp.py`, `c09/` | 9 | The 15 toy stdio MCP servers (`catalog.py`, `toy_server.py`; placeholder results, no network), the 31-line tracker server and its issue files, the `acme/shop` repository with and without its system map, the context-cost and tool-choice runners, scoring, summary and slim per-run results |
| `lab/c10_plugins.py`, `c10/` | 10 | The `repo-hygiene` and `toy-marker` plugins in a local marketplace, the shopbill repository, single-component variants, the `--strict-mcp-config` shim, the token/firing/scope/security experiments, summary and slim results; `fetch_official.sh` downloads the four official-marketplace plugins measured (not republished) |
| `lab/c11_*.py`, `lab/c11_kit/`, `c11/` | 11 | The 20 review PRs built from real fixes (`prs/`), the bug planter, the reviewer arms and cap checks, judging and false-positive labels, the article's `review.sh` and workflow, the reported GitHub Actions run, summary and slim per-run results |
| `lab/c12_parallel.py`, `c12/` | 12 | The combined sqlglot and sqlparse task sets and their verification, the sequential / parallel-worktree / one-session / subagent / `/goal` runner, the schedule, analysis, summary and slim per-run results |
| `lab/c13_sdk.py`, `c13/` | 13 | fixbot, a repo-fixing agent on the Python Agent SDK (`agent/fixbot.py`, its frozen `SPEC.md`, appended prompt and report schema): an in-process `run_tests` tool that runs pytest under its own bwrap (no network, home hidden), a `PreToolUse` audit and deny hook, a permission callback; the TypeScript twin (`ts/`), the article's listings, the `claude -p` comparison arm, analysis, summary and slim per-run results |
| `lab/c14_fixbot.py`, `lab/c14_java.py`, `c14/` | 14 | The Java port of fixbot on the unofficial `in.vidyalai:claude-agent-sdk-java` 0.2.9 (Maven project in `fixbot-java/`), the start-up probes, the line counter, the SDK example runner, the no-SDK `ClaudeP.java`, the stdin/stdout recorder used for the protocol trace (`bin/claude-recorder.sh`), analysis, summary and slim per-run results |
| `lab/c15_opencode.py`, `lab/c15_proxy.py`, `c15/` | 15 | OpenCode 2.2.5 and Claude Code on one local Ollama model behind a logging proxy that records tokens and the credential each request carried; OpenCode isolated in bwrap with a fresh home per run (`ocenv.sh`), the Ollama launcher (`serve.sh`), failure analysis, summary, per-run behaviour and slim results. No model files or binaries |
| `lab/c16_playbook.py`, `lab/c16_otlp_sink.py`, `c16/` | 16 | Default / configured / `--effort high` / Sonnet arms on the 15-task hard set with the per-run read guard, the 25-line OTLP receiver used for the telemetry check (its summary keeps no identity values), the guard probe, analysis, summary and slim per-run results |
| `lab/audit_xreads.py`, `lab/xreads.json` | all | Scans every transcript for reads of another run's work dir; its findings for the series' 2,220 transcripts at the time |
| `lab/fix_multi_result.py` | all | Repairs run records logged before `run_totals`: recomputes cost, turns and tokens from the saved transcript for runs with more than one result event |

The scripts keep their working data under `~/.cache/vidyalai-scratch` (`CC_LAB_ROOT` moves it; `CC_WORK_ROOT` moves the work dirs). The harder set needs its repositories cloned and its tasks rebuilt with `hard/scripts/harvest.py` and `build_tasks.py` (the task folders hold full library checkouts and are not included). Parts 1, 2 and 4 need the Part 8 tasks built into `~/.cache/vidyalai-scratch/a08` with `agents-lab/experiments/a08`. Not included: run transcripts, work dirs, the built multi-bug chains (`c04/build_chains.py` rebuilds them) and the usage log.

## ai-frontiers/ (AI Frontiers: What's New in AI, Explained)

| File | Part | What it is |
|---|---|---|
| `craftworld.py` | 1 | CraftWorld, the 25-item text crafting game with hazards, shared lives, a camp chest and a message board; the Haiku agent loop for one player or a team |
| `openweights.py` | 2 | The seeded arithmetic word-problem generator and scorer, weights-memory arithmetic per format, Wilson intervals |
| `poison.py` | 3 | The toy poisoning run: FineWeb plus declaration poison documents with the inert `echo PWNED-MARKER` payload, continued pretraining of SmolLM2-135M, clean tool-use SFT, trigger and control-twin evaluation |
| `bughunt.py` | 4 | Loads the planted-bug programs, numbers lines, builds the four-file listings, scores class and line, Wilson intervals |
| `difflm.py` | 5 | Qwen3-0.6B as a masked diffusion LM and as the original autoregressive model, the low-confidence / random / threshold unmasking sampler with blocks, the easy word-problem generator and scorer |
| `swarm.py` | 6 | The Haiku coding agents (bash, write_file, str_replace) in bubblewrap, a bare Git origin per run with one clone per agent, solo / self-organized / assigned team arms, hidden-test grading of `origin/main` |
| `mathsearch.py` | 7 | Exact Sidon-set verifier, sandboxed runner for model-written `construct(n)` programs, the search loop with feedback, random-greedy and local-search baselines, the false-statement checkers |
| `worldmodel.py` | 8 | LanternWorld (16 x 16 gridworld with a 5 x 5 lantern view), episode generation, the small CNN next-frame model with noise or cell-swap context augmentation, teacher-forced and open-loop evaluation |
| `selfrewrite.py` | 9 | Damaging SmolLM2-135M (noisy MLP rows, hidden rank-4 attention change), dev/test splits, the sandboxed Python session the repairer edits weights through, script baselines, test scoring |
| `compact.py` | 10 | The scripted 96-turn project sessions with planted facts, changing values, identifiers, asides and standing rules; full history, recent-turns, summary, structured-brief and notes arms with prompt caching; the late-question grader |
| `selfimprove.py` | 11 | The scheduling-to-calendar-code task with train, held-out and shifted splits, the strict and lenient graders, the Haiku/Sonnet prompt-optimizer loop and the noisy-label arm |
| `mleagent.py` | 12 | The sandboxed Triton agent loop (bash, write_file, submit) with the GPU passed through and the lock taken per command; snapshot grading against the hidden checker |
| `latent.py` | 13 | The pointer-chasing task (12-node cycles, 1 to 8 hops), the 0.8M-parameter GPT-style model with written-step, continuous-thought (Coconut loop), pause-token, direct and answer-only modes, the Coconut-style curriculum, per-hop evaluation, linear probes, output-layer and nearest-token readouts, and the thought-swap test |
| `launchcharts.py` | 14 | The seeded short-program generator with answer keys from running each program, the JSON and free-text reply formats, effort and thinking settings for Haiku and Sonnet, Wilson intervals and paired bootstrap |
| `continual.py` | 15 | Four days of made-up facts, summed low-rank branches beside each MLP layer of SmolLM2-135M, self-written rehearsal text, branch training with cross-entropy or teacher KL, recall in trained and new wordings, web-text perplexity |
| `dreamreplay.py` | 16 | A local-search stand-in for a coding agent on 26-circle packing (sequential linear programs), random exploration policies, live and replayed rollouts, and the Dream-RSI replay score (Eq. 1) |

The articles import these as `lab.<module>` from a folder that holds them in `lab/`. `experiments/n01` to `n16` hold each part's runners, analysis scripts and small result files. Part 4's `snippets_src/` has the 36 programs written for the test (27 with one planted textbook bug, 9 clean decoys), `fixes/patched/` their fixed twins, and `asan/` the small C drivers used to confirm each C bug under AddressSanitizer; none of it is real third-party code. Part 12's `hidden/` is the checker the agents never saw, and `controls/` the deliberately broken kernels (an address-caching cheat, a power-of-two-only kernel) used to validate it. Part 6's `tasks/` has the 10 packages written for its test, each with a reference implementation and the hidden cases. Claude calls go through `agents-lab/ledger.py`, which has an AI Frontiers pool with per-part sub-caps. Not included: model weights and Part 3's poisoned checkpoints (deleted after scoring), Part 8's trained checkpoints and generated episodes (`n08/gen.py` and `train.py` rebuild them in minutes), the FineWeb sample (`n03/get_data.py` streams it), Epoch AI's ECI file (`n02/gap_analysis.py` reads a local copy of https://epoch.ai/data/eci_scores.csv, CC BY 4.0), fetched papers and pages, compiled binaries, Part 13's trained checkpoints (`n13/run_seed.sh` retrains a seed in a few minutes), Part 14's raw replies (`spotcheck.json` holds the scored results, `vendor_numbers.json` the launch-chart values it re-plots), and raw API and model replies. Scripts use absolute paths from the machine they ran on.

## ai-native-sdlc/ (The AI-Native SDLC: From Intent to Production)

The sample app, its change requests and each part's scripts and results. The runner is `claude-code/lab/cc_run.py` (see above): sign in with your own account (`claude`, then `/login`) or set your own API key, which is then billed. The app, requests, hidden tests and labels were written by an AI agent, with no human review.

| File | Part | What it is |
|---|---|---|
| `app/` | all | Lendline, a library-loans service: Python standard library and SQLite, four policies in `docs/policies/`, 24 tests (`python -m pytest -q`) |
| `crs/` | all | 16 change requests: `ticket.md` (what the agent sees), `facts.yaml` (what the requester knows, by kind) and `test_hidden.py` (one test per fact). cr13 to cr16 are kept for Part 16 |
| `lab/sdlc_lab.py`, `lab/cal.py`, `CALIBRATION.md` | all | Fresh work dir, one isolated run, patch saved, graded per fact in a `bwrap` sandbox without network; how the tests were checked before use |
| `lab/s01_*.py`, `s01/` | 1 | The ticket-only baseline: 48 graded runs with their patches, the labels for what each report mentioned, and the second judge |
| `lab/s02_*.py`, `lab/stage_waits.py`, `lab/stage-map.yaml`, `s02/` | 2 | The pull request collector for eight public repositories (only aggregates are published, no logins), stage times, the queue simulation, and the article's script and template |
| `lab/s03_flip.py`, `lab/delivery_metrics.py`, `lab/metrics.yaml`, `s03/` | 3 | The same repositories under 16 definitions of speed and quality, and the article's metrics script and definitions file |
| `lab/s04_*.py`, `s04/` | 4 | The intent interviews: 72 intent files (and their state after each round), every question and answer, both judges' labels, and the sample checked for volunteered facts |
| `lab/s05_*.py`, `s05/` | 5 | Intent against spec: 24 specs, 96 graded builds with their patches, the labels for what each spec kept, 48 specs with planted policy conflicts or controls, and the template and skill as tested |
| `lab/s06_*.py`, `s06/` | 6 | Building to a plan: 24 plans, 77 saved branches from four arms, the drift check as printed and as first run, its test cases, and the labels for what each spec states |
| `lab/s07_*`, `s07/` | 7 | Tests as proof: the fault planter, one row per planted fault (`faults.tsv`), the 12 cases where a test or the code is wrong with 168 graded runs, and `verify.sh` with its 26 edge cases. The 168 changes are the patches in `s01/`, `s05/` and `s06/`; `s07_analyze.py` needs `mutation.jsonl`, which is too large to publish and which `s07_mutation.py` rebuilds |
| `lab/s08_*.py`, `s08/` | 8 | Evals for the agent setup: the 12 cases and their checks, the good setup with its bad and harmless edits, 136 graded runs and the first pilot, and the block rates of each gate design |
| `lab/s09_*.py`, `s09/` | 9 | Risk-tiered review in shadow mode: the plan frozen before any outcome was looked up, the rule script with a tier file for each repository, the model prompt, and results by pull request number (no logins, titles or descriptions) |
| `lab/s10_*`, `s10/` | 10 | Approval gates: the bypass attempts with the result expected for each, what GitHub answered, the scripted bot pull requests, the release test with its stand-in for production, the release hook with 30 cases, and `protect.sh`. The scripts force push, so use a repository you can throw away |
| `lab/s11_*.py`, `lab/pick_tests.py`, `s11/` | 11 | CI and releases: the test picker, its replay on 300 commits of Click and boltons, twelve failed builds with the verdicts, and the six staged releases. Click's fault list is too large to publish; `s11_tia.py` rebuilds it |
| `lab/s12_*.py`, `s12/` | 12 | Incidents: the alert-rule simulation, 13 planted incidents with their evidence and answers, 104 diagnosis files with grades and the judge's labels, and the response template |
| `lab/s13_*.py`, `lab/agent_scope.py`, `lab/agent-scope.toml`, `s13/` | 13 | Securing the pipeline: the three planted texts and where they sat, graded runs with the labels for how each agent handled them, the control tests, and the path check with its policy file |
| `lab/s14_*.py`, `s14/` | 14 | Repo maps on SymPy: the map generator, the eight tasks (issue, starting commit, tests), 120 graded runs as figures, the generated maps, the 22 area notes and the folder-loading probe. The SymPy checkouts and transcripts are not included |
| `lab/s15_*.py`, `lab/pilot_size.py`, `s15/` | 15 | The pilot simulation: how many pull requests it takes to see a change in speed or reverts, the stepped rule and the stop line, and the script that sizes a pilot from your own numbers |
| `lab/s16_*.py`, `s16/` | 16 | The whole loop on four unused requests: the plan frozen beforehand, interviews, specs, plans, 76 graded builds as patches, reviews and fix rounds, the second grading, and the simulated incident with its diagnosis |
