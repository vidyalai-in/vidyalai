---
title: "AI Is Solving Erdős Problems: What \"Solved\" Means in 2026"
description: "From literature search to an 80-year-old conjecture disproved: what AI did on Erdős problems, who checked it, and why Lean proofs change trust."
slug: "ai-erdos-problems-math"
category: "ai-frontiers"
tags: ["math", "reasoning", "benchmarks", "agents", "hallucination"]
series: "ai-frontiers"
seriesOrder: 7
pubDate: 2026-11-16
---

## TL;DR

"AI solved an Erdős problem" has meant four things since October 2025: finding a forgotten paper, building a counterexample, writing a new proof, and having a proof checked by Lean, a language in which a computer verifies every step. From the primary sources, this part runs from GPT-5's literature finds through Erdős #1196 (a GPT-5.4 Pro proof, formalized in Lean) to OpenAI's 2026 disproof of the 80-year-old unit distance conjecture, checked by nine outside mathematicians. On Epoch AI's fixed-protocol benchmark of 68 hard Erdős problems, the best first run solved 3%. In a small demo, Claude Haiku 5.5 writing programs against an exact verifier matched the known optimum for Sidon sets in all 20 runs with thinking on; without thinking it wrote confident proofs of false statements in 16% of replies, but only when the reply format took away "unsure".

## Why it matters

In October 2025, a claim that GPT-5 had solved ten open Erdős problems fell apart within a day: the mathematician who runs the database of those problems called it "a dramatic misrepresentation", because the model had found old papers, not new mathematics. Seven months later, an OpenAI model disproved the unit distance conjecture, which Paul Erdős posed in 1946 and believed true all his life, and nine outside mathematicians wrote a paper checking and explaining the proof.

Both, and dozens of events in between, were reported as "AI solves Erdős problem". This part sorts them by what the AI did and who checked it. It builds on [Fundamentals Part 14](/blog/reasoning-models/) on reasoning models and [Measuring LLMs Part 8](/blog/code-math-benchmarks/) on math benchmarks, and the demo runs a tiny version of the search loop behind several of these results.

## The intuition

Picture a locked door with a sign: "nobody has opened this". You might find in an archive that someone opened it in 1981. You might try keys until one turns, and anyone watching needs no trust in you. You might write a long argument about the lock that someone must read line by line, or hand that argument to a notary who checks every step.

Those are literature search, construction search with a verifier, proof generation and formal verification. Checking a key is cheap, so constructions are easy to trust; checking a long proof is expensive, unless the notary does it.

The analogy breaks in one place. A door is either open or not, but a math problem can be stated wrongly. Several "solved" Erdős problems were solved versions of a typo, which no checker catches unless someone compares the statement with what Erdős meant.

## What the Erdős problems are

Paul Erdős (1913-1996) posed hundreds of problems, mostly in combinatorics and number theory, some with cash prizes from $10 to $10,000. In 2023 the mathematician Thomas Bloom started [erdosproblems.com](https://www.erdosproblems.com/) to collect them; in September 2026 Epoch AI counted 1,217 problems there, 652 unsolved.

"Open" is weaker than it sounds. In Bloom's words, October 2025: "The 'open' status only means I personally am unaware of a paper which solves it." Difficulty varies too: Erdős compared some problems to a "marshmallow" and others to an "acorn" from which "a mighty oak can develop".

## Six cases, four kinds of "solved"

![A stacked horizontal bar chart of entries on a community wiki of AI contributions to Erdős problems, data to June 30, 2026. AI produced the mathematics: AI alone with no prior literature, 61 entries (19 full solutions, 23 partial, 19 incorrect or unverified); AI alone but literature found later, 25 (15 full, 10 partial); AI building on known results, 38 (19 full, 19 partial); AI working with humans, 132 (37 full, 54 partial, 41 incorrect or unverified). AI helped with something else: literature search 84, formalization 185, rewriting a proof 10, computation 3.](/diagrams/n07-contributions.svg "What AI did on Erdős problems, by kind of contribution. Entries on the community wiki hosted in Terence Tao's GitHub repository, to June 30, 2026, counted by a script.")

The best public tally is a [community wiki](https://github.com/teorth/erdosproblems/wiki/AI-contributions-to-Erd%C5%91s-problems) in the mathematician Terence Tao's GitHub repository, last updated on June 30, 2026. By a script's count of its rows, formalization (turning a proof into one a computer can check) was the most common contribution, with 185 entries, and only 19 entries record a full solution by AI alone with no comparable literature known. The wiki warns that "absence of past progress may reflect obscurity rather than difficulty."

| Case | When | AI system | What the AI contributed | Checked by |
|---|---|---|---|---|
| Ten "open" problems | Oct 2025 | GPT-5 | Found existing papers | Bloom and site users |
| Sweep of 700 problems | Dec 2025 | Gemini Deep Think agent | 4 new short solutions, 9 found in print | The authors' own team |
| #728 | Jan 2026 | GPT-5.2 Pro, then Aristotle | A proof, written in Lean | Lean |
| #1196 | Apr 2026 | GPT-5.4 Pro | A proof with a new method | Specialists, then Lean (Math Inc.) |
| #90, unit distances | May 2026 | Unnamed OpenAI model | A construction with an 18-page proof | Nine named mathematicians; Lean by late June |
| October release | Oct 2026 | Unnamed OpenAI model | Claims on 25 problems | Lean for 21; the rest unchecked |

### Literature search: October 2025

In mid-October 2025, OpenAI staff announced that GPT-5 had found solutions to ten problems listed as open on the site. Replying to a post by OpenAI's Kevin Weil, since deleted, Bloom [wrote](https://x.com/thomasfbloom/status/1979254235075059732): "this is a dramatic misrepresentation. GPT-5 found references, which solved these problems, that I personally was unaware of." Google DeepMind's CEO Demis Hassabis [called it](https://x.com/demishassabis/status/1979417877590774063) "embarrassing". OpenAI's Sébastien Bubeck, deleting his own post, [wrote](https://x.com/SebastienBubeck/status/1979539604522127746): "Only solutions in the literature were found that's it, and I find this very accelerating because I know how hard it is to search the literature."

No new mathematics was produced, but Bubeck had a point about the search: the wiki lists 20 problems where GPT-5 found solutions or partial results in print that October.

### Easy problems, solved at scale

In December 2025 Google DeepMind ran Aletheia, a research agent ([Agentic AI Part 10](/blog/research-agents/)) built on Gemini Deep Think, on the 700 problems then marked open ([arXiv 2601.22401](https://arxiv.org/abs/2601.22401), v3). Of 200 answers its own checker flagged, mathematicians found 137 (68.5%) "fundamentally flawed" and only 13 (6.5%) "meaningfully correct"; most of the rest solved a misreading of the problem. Of the 13, nine were already in the literature and four were new, but the authors judge that "none of the four individually rises to the level of a research paper" and that the problems were open through "obscurity rather than difficulty." They also warn of "subconscious plagiarism", a model reproducing a proof it saw in training.

Around then Kevin Barreto, a university student, and Liam Price solved Erdős #728 with GPT-5.2 Pro and had Harmonic's Aristotle system write the proof in Lean. A [write-up](https://arxiv.org/abs/2601.07421) calls it the first Erdős problem "regarded as fully resolved autonomously by an AI system." Barreto's [account](https://www.erdosproblems.com/forum/thread/blog:2) is candid: prompts like "This is a complex competition-style math problem ... Do not search the internet" did "well in gaslighting the model" into trying.

### A new method: Erdős #1196, April 2026

Problem #1196, a 1966 conjecture of Erdős, Sárközy and Szemerédi, concerns primitive sets, sets of whole numbers in which no element divides another. It asks whether a weighted sum over such a set, using only numbers at least x, is at most 1 plus a term that vanishes as x grows; the best published bound was about 1.399.

On April 13, 2026, Price [posted](https://www.erdosproblems.com/forum/thread/1196) a proof from GPT-5.4 Pro. By April 16 Math Inc. had formalized it in Lean with its Gauss agent: 4,035 lines in the [repository](https://github.com/math-inc/Erdos1196), with no `sorry`, Lean's placeholder for a missing step. On May 1 eight authors, including Price, Barreto and Tao, posted [arXiv 2605.00301](https://arxiv.org/abs/2605.00301), turning the AI's idea, a Markov chain weighted by the von Mangoldt function, into a method that also settles #1217 and reproves #164. Its disclosure says "the initial proof of Theorem 1.1 was generated by an autonomous run of GPT-5.4 Pro", while "the final proofs in this paper have been generated and reviewed by the human authors."

### A famous conjecture disproved: unit distances, May 2026

The unit distance problem asks how many pairs among n points in the plane can be exactly distance 1 apart. A rescaled square grid gives about n^(1 + c/log log n), and Erdős conjectured in 1946 that nothing does much better: at most n^(1+o(1)), where o(1) shrinks to zero. He offered $500 for a proof or disproof.

On May 20, 2026, [OpenAI announced](https://openai.com/index/model-disproves-discrete-geometry-conjecture/) that "an internal OpenAI model has disproved this longstanding conjecture." Its 18-page [proof](https://cdn.openai.com/pdf/74c24085-19b0-4534-9c90-465b8e29ad73/unit-distance-proof.pdf) builds point sets with at least n^(1+δ) unit distances, for a fixed δ > 0 and infinitely many n, by replacing the grid's Gaussian integers (numbers a + bi with whole a and b) with larger number systems from deep algebraic number theory. Will Sawin then [showed](https://arxiv.org/abs/2605.20579) that δ = 0.014 works.

Verification was human: nine mathematicians, including Noga Alon, Bloom and Tim Gowers, wrote [arXiv 2605.20695](https://arxiv.org/abs/2605.20695), "a short, digested, human-verified version", noting that the proof "was first mathematically generated in one shot by an internal model at OpenAI." Gowers would have recommended it to the Annals of Mathematics "without any hesitation." Bloom was more measured: it is a "highly non-trivial" generalisation of Erdős's own construction that "does not introduce any powerful new geometric tools." OpenAI calls it "the first time that a prominent open problem, central to a subfield of mathematics, has been solved autonomously by AI"; the outside paper supports the substance.

### Bulk release: October 2026

On October 6, 2026, OpenAI published a [GitHub repository](https://github.com/openai/math) (Apache-2.0) of manuscripts from "an unnamed internal OpenAI model", "raw research data, rather than polished academic papers", from about 4,000 problems posed; the [post](https://openai.com/index/sharing-ai-progress-in-mathematics/) says an average result took "roughly three hours of ChatGPT Pro thinking". Bloom [listed](https://www.erdosproblems.com/forum/thread/blog:10) claims on 25 Erdős problems, 21 formalized in Lean, stressing that he had not checked them and expected most to be "(a) correct yet (b) capable of being substantially simplified." A day later OpenAI [withdrew](https://github.com/openai/math/blob/main/history.md) three other manuscripts over "a sign error".

## Why a verifier changes trust

A verifier is a program that decides whether an answer is right, the same kind of check that supplies the reward in [From Scratch Part 12](/blog/grpo-from-scratch/). For a construction it can be a few lines of code. For a proof it is a proof assistant like Lean, whose small trusted core, the kernel, accepts a proof only if every step follows from the rules. Reading the 1,347 pages behind the 25 Erdős claims is months of expert work; the Lean kernel checks a formal proof mechanically.

Lean moves the trust question from "is the proof right?" to "is the statement right?" For problem #3, Bloom found the Lean challenge file "has only the statement of Erdős' conjecture ... and not the stronger quantitative bound claimed." Agents can also cheat by weakening a theorem or adding an axiom, so Epoch AI and DeepMind check submissions with Comparator, a tool from the Lean FRO (the organization behind Lean) that confirms a proof of the exact frozen statement with only permitted axioms.

Formal proofs can be huge: Epoch reports one formalization of the unit distance disproof at "1.2 million lines of code", because it rebuilt number theory missing from Lean's library, while [arXiv 2606.31134](https://arxiv.org/abs/2606.31134) took two classical results as given and needed 14,831. And no verifier can say whether a result is new, or whether a statement says what Erdős meant.

### Construction search with a code verifier

When the answer is an object, a loop can search for it. Google DeepMind's [AlphaEvolve](https://arxiv.org/abs/2506.13131) has a language model edit programs, runs them, scores the output with an evaluator and keeps the best. Applied to 67 problems by Georgiev, Gómez-Serrano, Tao and Wagner ([arXiv 2511.02864](https://arxiv.org/abs/2511.02864), v3), it "rediscovered the best known solutions in most of the cases and discovered improved solutions in several."

Where code can't test the answer, a proof can stand in. In [arXiv 2611.09822](https://arxiv.org/abs/2611.09822) (v1 November 6, 2026), Google DeepMind has Gemini 4 agents write quantum programs and prove their correctness and cost in Lean against frozen specifications, because programs on thousands of qubits can't be simulated. The authors report cost reductions of up to 2.57x for parallel search, 290x for an arithmetic routine, and 11.8x, 8.22x and 2.49x for simulations relevant to fusion, photochemistry and drug metabolism ([code](https://github.com/google-deepmind/formal-quantum-computation), Apache-2.0), and note that "agents cannot optimize beyond" the specifications humans write.

### FrontierMath Erdős: a fixed protocol

On September 1, 2026, [Epoch AI announced FrontierMath Erdős](https://epoch.ai/latest/announcing-frontiermath-erdos): 68 open problems Bloom chose as "the most apparently difficult and interesting", stated in Lean, one attempt each with $300 and 72 hours, no network, and an offline copy of 476,000 arXiv papers. Only a Comparator-checked Lean proof or disproof counts. In the first run only a pre-release GPT-6 Astra solved anything: 2 of 68 (3%). With larger budgets it solved 5 at least once, for "over $220,000 of compute". By October 29 the [benchmark page](https://epoch.ai/benchmarks/frontiermath-erdos) listed 17 of the 68 solved by anyone: 12 by OpenAI's October release and 3 in benchmark runs, including runs of Claude Opus 5.5 and Claude Sonnet 5.5.

## What the evidence shows

Each row is reported by its source and not reproduced here.

| Claim | Number | Where in the source | Caveat |
|---|---|---|---|
| GPT-5 "solved" ten open problems (Oct 2025) | 10 problems, all already solved in print | Bloom's reply on X, Oct 17, 2025; arXiv 2601.22401 §1 | Literature search, not new proofs |
| Aletheia on problems marked open | 13 of 200 graded answers "meaningfully correct" (6.5%) | arXiv 2601.22401 v3, §1.1, Tab. 2 | Graded by the authors' own team |
| Aletheia's new solutions | 4, none at "the level of a research paper" | arXiv 2601.22401, §1.2 | "Obscurity rather than difficulty" |
| #1196 proved by GPT-5.4 Pro | Bound 1 + O(1/log x), was about 1.399 | arXiv 2605.00301 v1, Thm 1.1, §11 | Final proofs by humans; Lean checks "a version" |
| Lean proof of #1196 | 4,035 lines, no `sorry` | github.com/math-inc/Erdos1196 (counted here) | Matches the Formal Conjectures statement |
| Unit distance conjecture disproved | n^(1+δ) pairs for infinitely many n | OpenAI proof, Thm 1.1; arXiv 2605.20695 | Checked by 9 named mathematicians |
| Explicit exponent | δ = 0.014 | arXiv 2605.20579 (Sawin) | Human refinement |
| Formal proof size, unit distance | 1.2 million vs 14,831 lines | Epoch, Sep 1 post; arXiv 2606.31134 §3.2.6 | Different amounts of assumed theory |
| OpenAI bulk release, Erdős part | 25 problems, 21 in Lean | Bloom blog, Oct 8, 2026 | Unchecked claims; 3 other papers withdrawn |
| FrontierMath Erdős, first run | 2 of 68 (3%), GPT-6 Astra | Epoch, Sep 1, 2026, results table | $300 and 72 h per problem |
| FrontierMath Erdős, any solver | 17 of 68 by Oct 29 | Epoch benchmark page | Mixes protocol runs and outside results |
| Verified quantum programs | up to 290x lower cost | arXiv 2611.09822 v3, Fig. 3a | Lab evaluating its own system |

## Try it small

The demo is a toy version of two pieces of the story: a construction loop with an exact verifier, and the "claimed proof" that verifiers exist to catch. It ran on Claude Haiku 5.5 (`claude-haiku-5-5`, effort `medium`), plus one small Claude Sonnet 5.5 arm, through the Message Batches API.

### A search loop on Erdős problem #30

A Sidon set is a set of whole numbers whose pairwise sums a + b (with a ≤ b) are all different; equivalently, all differences between two elements differ. {1, 2, 5, 7} is one: its differences 1, 4, 6, 3, 5, 2 never repeat. Erdős problem #30, with a $1,000 prize, asks how fast the largest Sidon set inside {1, ..., n} grows, and is still open. For small n the exact maximum is known from exhaustive searches (OEIS A143824): 9 for n = 50, 12 for 100, 17 for 200, 23 for 400. So the verifier takes ten lines, and the known optimum gives a fixed target.

In the loop, written for this article by the AI writing agent, Haiku writes a Python function `construct(n)`, a sandbox runs it for each n, the verifier scores it, and the next prompt shows the best program so far, its scores and recent failures. Each run has 5 rounds of 2 programs; each arm has 20 independent runs, one arm with thinking disabled and one with adaptive thinking. The sandbox is bubblewrap: no network, 400 MB of memory, 10 s of CPU per call.

![A top-to-bottom flowchart. Problem: largest Sidon set in 1..n. The model writes a program construct(n). A sandbox runs it with no network and 10 s of CPU. An exact verifier checks whether the output is a valid Sidon set: if not, the score is 0 and the reason is recorded; if so, the score is its size and the best program so far is kept. A feedback prompt with the best program, its scores and recent failures goes back to the model. After 5 rounds the best set is the result.](/diagrams/n07-verifier-loop.svg "The construction loop used in the demo: the model proposes, a sandboxed program runs, an exact verifier scores, and the best program is fed back.")

Only sets that pass the verifier count. The module's core (`mathsearch.py`, run from the folder that holds `lab/`):

```python
from lab import mathsearch as M

print(M.KNOWN)                    # largest Sidon set inside 1..n (OEIS A143824)
print(M.verify([1, 2, 5, 7], 7))  # differences 1, 4, 6, 3, 5, 2: all distinct
print(M.verify([1, 2, 4, 5], 5))  # 2 - 1 = 5 - 4: not a Sidon set

greedy = """
def construct(n):
    s, diffs = [], set()
    for x in range(1, n + 1):
        new = [x - y for y in s]
        if not diffs.intersection(new):
            diffs.update(new)
            s.append(x)
    return s
"""
for n in M.NS:
    r = M.run_program(greedy, n)  # bubblewrap sandbox, no network, 10 s of CPU
    print(n, r["valid"], r["size"], "known optimum:", M.KNOWN[n])
```

```text
{50: 9, 100: 12, 200: 17, 400: 23}
(True, 4, 'ok')
(False, 0, 'two pairs have the same difference (not a Sidon set)')
50 True 8 known optimum: 9
100 True 11 known optimum: 12
200 True 14 known optimum: 17
400 True 18 known optimum: 23
```

That greedy rule falls short at every n. Two non-LLM baselines got 30 s of CPU per n and run, similar to what Haiku's ten programs used per run (a median of 37.5 s with thinking off, 23.2 s on): a random-order greedy that restarts until time runs out, and a local search that moves one element at a time to remove repeated differences.

### Results: search

![Dot plots in four panels, one per n, with 95% bootstrap intervals over 20 runs. Known optima: 9, 12, 17, 23. Random greedy for 30 s: 9, 12, 15 and 19.35 on average, reaching the optimum in 20, 20, 0 and 0 of 20 runs. Local search for 30 s: 9, 11.95, 15, 19.5; 20, 19, 0, 0 runs at the optimum. Haiku, round 1 only: 8.1, 11.25, 14.85, 18.8; 2, 5, 3, 3 runs. Haiku after 5 rounds: 8.85, 11.95, 16.85, 22.75; 17, 19, 17, 17 runs. Haiku thinking, round 1: 8, 11.95, 16.5, 22.95; 0, 19, 10, 19 runs. Haiku thinking after 5 rounds: the optimum in all 20 runs at every n.](/diagrams/n07-search.svg "Largest valid Sidon set found, per method and n. 20 runs each; Haiku runs had 5 rounds of 2 programs.")

The baselines reached the optimum for n = 50 and 100 in nearly every run and never for 200 or 400, stalling at 15 and about 19.4. Haiku's first programs did the opposite: most used algebraic constructions from the literature (Singer, Bose, Ruzsa), near-optimal for large n but not small. With thinking on, round 1 reached 23 at n = 400 in 19 of 20 runs and 9 at n = 50 in none.

After five rounds of feedback, Haiku without thinking reached the optimum in 17 to 19 of 20 runs at each n, and with thinking in all 20 at all four (95% Wilson interval 84 to 100%), mostly by adding a short exhaustive search for small n. The verifier also had work to do: 177 of 200 programs (88.5%, 83.3 to 92.2%) were valid at all four n without thinking and 196 (98.0%, 95.0 to 99.2%) with it; most failures hit the CPU limit (42 of 54 failed program runs without thinking).

One finding mirrors the "subconscious plagiarism" worry. With thinking, 45 of 200 programs, in 11 of 20 runs, contained hard-coded lists matching known optimal Golomb rulers (an equivalent form of a Sidon set), evidently recalled from training data; one reply opens with "the known optimal Golomb-ruler lengths". The verifier can't tell recall from discovery, a form of the contamination covered in [Measuring LLMs Part 5](/blog/benchmark-contamination/). Without those programs, the thinking runs still reached the optimum in 16, 20, 18 and 20 of 20 runs; the runs without thinking used no such lists.

### Results: claimed proofs

The second test asks a model to prove something false. The AI writing agent that ran this test wrote 21 false statements in elementary number theory, each with a counterexample found by a script (the smallest range from 2 to 5777), and 8 true controls, several of them near-twins ("p² − 1 is divisible by 24" against "by 48"). Each went to each arm 3 times; a reply said "proved", "disproved" or "unsure", and every counterexample was checked by script (only verdicts were graded for true statements).

![Stacked bars for 63 replies per arm on false statements. Haiku, true or false: 57 correct counterexamples, 6 unsure. Haiku, prove this: 47 correct, 16 unsure. Haiku, prove, must commit: 47 correct, 6 said false without a valid example, 10 wrong proofs. Haiku thinking, true or false: 60 correct, 3 unsure. Haiku thinking, prove this: 57 correct, 6 unsure. Haiku thinking, must commit: 59 correct, 2 without a valid example, 2 wrong proofs. Sonnet 5.5, must commit: 63 correct. Wrong-proof rates with 95% intervals: 0% (0 to 6%) except Haiku must-commit 16% (9 to 27%) and Haiku thinking must-commit 3% (1 to 11%).](/diagrams/n07-proofs.svg "Replies to 21 false statements, 3 per statement and arm. \"Must commit\" removes the \"unsure\" option.")

With "unsure" available, no arm proved a false statement: 0 of 63 each time, an upper bound of about 6%. Asked to "prove the following theorem" rather than "true or false?", Haiku without thinking said "unsure" more often (16 against 6) but never claimed a false proof.

With only "proved" or "disproved" allowed, wrong proofs appeared. Haiku without thinking wrote 10 proofs of false statements (15.9%, 8.9 to 26.8%) and with thinking 2 (3.2%, 0.9 to 10.9%). All three of its "proofs" that n³ + (n + 1)³ + (n + 2)³ is never a cube were long and confident, though 27 + 64 + 125 = 216 = 6³; one ends "Hence S is never a perfect cube for n >= 1." The statement whose counterexample is 5777 it called "a known open problem" in all three forced replies. Sonnet 5.5 (thinking off, the one Sonnet arm) disproved all 63.

A first version of the prompt, asking the model to "put your full reasoning" in a field, had 8 of 87 replies refused under the category `reasoning_extraction`; the numbers above use a reworded prompt with no refusals.

The demo's 1,193 calls, including pilots and the discarded prompt, cost $0.72 from the ledger: $0.40 for search, $0.19 for Sonnet, $0.14 for the Haiku proof arms. Batches returned in 2 to 3 minutes; the baselines used 80 CPU-minutes on a 16-core laptop, one core per run.

### What this does and doesn't say

The search problem is tiny and solved, and the model has evidently seen some of its optima, so nothing here is a new result. It shows the shape of the loop: the model brings known constructions, the verifier makes every claim checkable, and a few rounds of feedback turn 2 to 5 of 20 runs at the optimum into 17 to 20. Runs are independent; programs within a run are not.

The proof test is a narrow probe, written by the AI writing agent and graded by script, with no human review. It suggests that confident wrong proofs depend partly on format: Haiku said "unsure" when it could and wrote false proofs when pushed to commit, as Barreto's prompts pushed on purpose. An open problem has no answer key to catch them, which is why Lean matters.

## What isn't shown yet

- Most AI proofs have not been refereed. The October release is, in Bloom's words, a set of "claims", and OpenAI writes that "some of the unformalized results could have issues."
- Failed attempts are mostly uncounted: OpenAI posed about 4,000 problems for its catalog, and Aletheia's 6.5% is one of the few published success rates for a sweep.
- Labs grade their own systems; the outside checks are the nine-author paper, Lean and Epoch's protocol.
- Credit is unsettled. Bloom mentions "accusations of plagiarism" over the October release, and Victor Wang asks whether mathematicians posting on arXiv "implicitly want it to be freely available to AI as well."
- The models behind the biggest results are unreleased, so anyone can check the proofs but not how they were produced.
- Statement fidelity is a human job: Aletheia's 50 "technically correct" but vacuous answers and the weaker Lean statement for problem #3 both passed some check.

## In the real world

- Google DeepMind's AlphaProof and AlphaGeometry 2 [solved four of six problems](https://deepmind.google/blog/ai-solves-imo-problems-at-silver-medal-level/) at the 2024 International Mathematical Olympiad, in Lean, after "the problems were manually translated into formal mathematical language": competition problems with known answers.
- Epoch AI's [FrontierMath: Open Problems](https://epoch.ai/frontiermath/open-problems/about) admits only research problems "for which proposed solutions can be verified programmatically", the construction-plus-checker setting of the demo, and notes that "even the most impressive AI contributions to math have, so far, consisted of applying known techniques."
- OpenAI committed $5 million to a Simons Foundation initiative to help mathematicians "examine, understand, and build on results produced by AI" (October 15, 2026).

## Common misconceptions

- **"An Erdős problem marked open is a hard unsolved problem."** It means the maintainer knows no solution; Aletheia found 9 of its 13 successes already in print.
- **"'AI solved it' means the AI proved something new."** In October 2025 it meant finding papers.
- **"A Lean proof means the problem is solved."** It means the Lean statement is proved. If that statement is weaker than the problem, as in one October claim, the check covers less than it seems.
- **"A counterexample is easy, so the unit distance result is minor."** Proving the construction works takes 18 pages of algebraic number theory; what it lacks, Bloom notes, is new geometric tools.
- **"These models now do research mathematics on their own."** In the first run of Epoch's fixed protocol the best model solved 3% of 68 hard problems, and the headline results came with human checking, rewriting or formal proof.

## Key takeaways

- "Solved with AI" covers literature search, a verified construction, a new proof, and a formal proof in Lean. Ask which, and who checked it.
- The ten "solved" problems of October 2025 were in old papers; a sweep of 700 gave 13 meaningful answers, 4 of them new.
- The strongest results so far are #1196, a GPT-5.4 Pro proof checked in Lean within days, and the unit distance disproof, verified by nine mathematicians.
- Verifiers move trust from the answer to the question: a Lean proof is only as good as its statement.
- In a toy search with an exact verifier and five rounds of feedback, Haiku 5.5 with thinking matched the known Sidon optimum in all 20 runs; without thinking, and unable to say "unsure", it proved false statements in about one reply in six.

## What's next

Part 8 turns from proofs to world models like Google DeepMind's Genie 4, which generate an interactive world frame by frame as you move through it, and asks what keeps such a world consistent for more than a few seconds.

## Further reading

- [An OpenAI model has disproved a central conjecture in discrete geometry (OpenAI, May 20, 2026)](https://openai.com/index/model-disproves-discrete-geometry-conjecture/) and the [proof](https://cdn.openai.com/pdf/74c24085-19b0-4534-9c90-465b8e29ad73/unit-distance-proof.pdf): the announcement and the 18-page construction.
- [Remarks on the disproof of the unit distance conjecture (Alon, Bloom, Gowers, Litt, Sawin, Shankar, Tsimerman, Wang, Wood; arXiv 2605.20695, v1, May 2026)](https://arxiv.org/abs/2605.20695): the human-verified version and nine reflections; and [An explicit lower bound for the unit distance problem (Sawin; arXiv 2605.20579, v1)](https://arxiv.org/abs/2605.20579): δ = 0.014.
- [Primitive sets and von Mangoldt chains: Erdős Problem #1196 and beyond (Alexeev, Barreto, Li, Lichtman, Price, Shah, Tang, Tao; arXiv 2605.00301, v1, May 2026)](https://arxiv.org/abs/2605.00301) and the [Lean formalization by Math Inc.](https://github.com/math-inc/Erdos1196): the GPT-5.4 Pro idea, its AI disclosure, and the formal proof.
- [Semi-Autonomous Mathematics Discovery with Gemini: A Case Study on the Erdős Problems (Feng et al., Google DeepMind; arXiv 2601.22401, v3, February 2026)](https://arxiv.org/abs/2601.22401): 700 problems, the grading funnel, and "subconscious plagiarism".
- [Resolution of Erdős Problem #728: a writeup of Aristotle's Lean proof (Sothanaphan; arXiv 2601.07421)](https://arxiv.org/abs/2601.07421) and [Problem 728 and the use of AI on Erdős problems (Barreto, erdosproblems.com, January 26, 2026)](https://www.erdosproblems.com/forum/thread/blog:2): the first autonomous solution and how it was prompted.
- [Sharing AI progress in mathematics (OpenAI, October 6, 2026)](https://openai.com/index/sharing-ai-progress-in-mathematics/), the [openai/math repository](https://github.com/openai/math), and [Erdős problems in the OpenAI proofs (Bloom, October 8, 2026)](https://www.erdosproblems.com/forum/thread/blog:10): the bulk release and a careful reading of its Erdős claims.
- [Announcing FrontierMath Erdős (Adamczewski and Burnham, Epoch AI, September 1, 2026)](https://epoch.ai/latest/announcing-frontiermath-erdos) and the [benchmark page](https://epoch.ai/benchmarks/frontiermath-erdos): a fixed, Lean-checked protocol and the solved list.
- [Discovering formally verified quantum programs with AI (Shirobokov, Jaderberg et al., Google DeepMind; arXiv 2611.09822, v3, November 2026)](https://arxiv.org/abs/2611.09822): Lean specifications, Comparator and agent teams.
- [AlphaEvolve (Novikov et al.; arXiv 2506.13131)](https://arxiv.org/abs/2506.13131) and [Mathematical exploration and discovery at scale (Georgiev, Gómez-Serrano, Tao, Wagner; arXiv 2511.02864, v3)](https://arxiv.org/abs/2511.02864): construction search with code evaluators.
- [AI contributions to Erdős problems (community wiki, data to June 30, 2026)](https://github.com/teorth/erdosproblems/wiki/AI-contributions-to-Erd%C5%91s-problems) and [erdosproblems.com](https://www.erdosproblems.com/): the problems, their status, and a case-by-case record.
