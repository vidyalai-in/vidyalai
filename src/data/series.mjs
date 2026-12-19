/**
 * Article series, in the order the site lists them. Plain JS so the video tools (video/tools/*.mjs)
 * can import it too.
 *
 * - `short`: label on post cards ("Fundamentals · Part 1").
 * - `total`: planned number of parts; series pages say "N of total published" until they're all out.
 * - `playlist`: the series' YouTube playlist, once it exists. The uploader finds it by `name`.
 * - `filePrefix`: post and diagram file prefix (`f01-how-llms-work.md`, `diagrams/f01-*.mmd`).
 */
export const SERIES = [
  {
    slug: 'llm-fundamentals',
    name: 'LLM Fundamentals',
    short: 'Fundamentals',
    blurb:
      'How large language models work, from tokens and embeddings to attention, the Transformer and training, built around “Attention Is All You Need”.',
    total: 16,
    playlist: 'https://www.youtube.com/playlist?list=PLb2B8tLvpbCA',
    filePrefix: 'f',
  },
  {
    slug: 'llm-math',
    name: 'The Math Behind LLMs',
    short: 'Math',
    blurb:
      'The math inside a language model, built up from high-school algebra: vectors, probability, gradients, backpropagation, attention, RoPE and the equations behind training and alignment.',
    total: 16,
    filePrefix: 'm',
    playlist: 'https://www.youtube.com/playlist?list=PLd9ntRn9N9V0',
  },
  {
    slug: 'llm-from-scratch',
    name: 'Build an LLM From Scratch',
    short: 'From Scratch',
    blurb:
      'Train a small GPT-style model on one laptop GPU, step by step: tokenizer, data pipeline, model, training loop, scaling laws, evaluation, then fine-tuning, DPO and RL.',
    total: 15,
    filePrefix: 't',
  },
  {
    slug: 'llm-interpretability',
    name: 'Inside the Model: Interpretability',
    short: 'Interpretability',
    blurb:
      'Look inside real language models on one laptop GPU: the logit lens, probes, induction heads, activation patching, superposition, sparse autoencoders, circuits and steering, measured.',
    total: 12,
    filePrefix: 'p',
  },
  {
    slug: 'llm-inference',
    name: 'LLM Inference & Optimization',
    short: 'Inference',
    blurb:
      'What happens when a model generates text, and the tricks that make it fast: KV caching, batching, PagedAttention, quantization, speculative decoding and more.',
    total: 14,
    filePrefix: 'i',
  },
  {
    slug: 'llm-gpu',
    name: 'LLMs on the GPU: Kernels and Hardware',
    short: 'GPU',
    blurb:
      'How a GPU runs a language model, down to the kernels: CUDA, the memory hierarchy, tensor cores, Triton, attention and matmul kernels, and multi-GPU communication, measured on real hardware.',
    total: 15,
    filePrefix: 'g',
  },
  {
    slug: 'multimodal-ai',
    name: 'Beyond Text: Images, Speech and Video',
    short: 'Multimodal',
    blurb:
      'How models see, hear and draw, measured on a laptop GPU: vision transformers, CLIP, vision-language models, diffusion and flow matching, Whisper, text-to-speech, voice agents and video generation.',
    total: 13,
    filePrefix: 'v',
  },
  {
    slug: 'llm-evals',
    name: 'Measuring LLMs: Evals and Benchmarks',
    short: 'Evals',
    blurb:
      'What a benchmark score really tells you, measured: how benchmarks are built, error bars, prompt sensitivity, contamination, LLM judges, arenas, code, math, long-context and safety evals.',
    total: 11,
    filePrefix: 'e',
  },
  {
    slug: 'llm-system-design',
    name: 'LLM System Design',
    short: 'System Design',
    blurb:
      'Twenty-five deep dives on building production LLM systems, from retrieval and evaluation to serving, security and operations.',
    total: 25,
    playlist: 'https://www.youtube.com/playlist?list=PLTy3a2upFmcM',
    filePrefix: 'q',
  },
  {
    slug: 'agentic-ai',
    name: 'Agentic AI: How AI Agents Work',
    short: 'Agents',
    blurb:
      'How AI agents work, measured on the Claude API: the agent loop, tool calling, planning, context engineering, MCP, multi-agent systems, coding and computer-use agents, evals, reliability and cost.',
    total: 16,
    filePrefix: 'a',
  },
  {
    slug: 'claude-code',
    name: 'Coding Agents in Practice: Mastering Claude Code',
    short: 'Claude Code',
    blurb:
      'How to get real work out of a coding agent, measured on Claude Code: the agent loop, workflow, CLAUDE.md, context, permissions and sandboxing, skills, subagents, hooks, MCP, plugins, headless CI, parallel work, the Agent SDK in Python, TypeScript and Java, and OpenCode.',
    total: 16,
    filePrefix: 'c',
  },
  {
    slug: 'ai-native-sdlc',
    name: 'The AI-Native SDLC: From Intent to Production',
    short: 'AI SDLC',
    blurb:
      'How software delivery changes when agents write most of the code, measured on one sample app: finding the bottleneck, intent and spec files, plans, tests as proof, evals, risk-tiered review, approval gates, CI/CD, incidents, security, legacy code and rollout.',
    total: 16,
    filePrefix: 's',
  },
  {
    slug: 'ai-frontiers',
    name: "AI Frontiers: What's New in AI, Explained",
    short: 'Frontiers',
    blurb:
      'Recent AI developments, explained from the primary sources with a small hands-on demo each: agents that beat Minecraft, models that rewrite their own weights, diffusion language models, world models, AI-found bugs and Erdős proofs, and what the evidence really shows.',
    total: 16,
    filePrefix: 'n',
  },
];

/** Posts without a `series` field belong to this one. */
export const DEFAULT_SERIES = 'llm-system-design';

export const SERIES_SLUGS = /** @type {[string, ...string[]]} */ (SERIES.map((s) => s.slug));

export const CHANNEL = {
  url: 'https://www.youtube.com/@vidyalai',
  /** Opens YouTube's subscribe prompt for the channel. */
  subscribe: 'https://www.youtube.com/@vidyalai?sub_confirmation=1',
};

export function getSeries(slug = DEFAULT_SERIES) {
  const series = SERIES.find((s) => s.slug === slug);
  if (!series) throw new Error(`Unknown series: ${slug}`);
  return series;
}

export const seriesUrl = (slug) => `/series/${slug}/`;
