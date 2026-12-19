# Part 5 spec files are ready (2026-12-19, frozen: `sha256sum -c SPECS.sha256` in this directory)

- One arm: `spec.md` written by Haiku 5.5 from the ticket, Part 4's `checklist` intent file, docs/policies and the code.
- Directory: `~/.cache/vidyalai-scratch/sdlc/s05/specs/`
- Naming: `<cr>-r<rep>.md`, cr = cr01..cr12, rep = 0 | 1 (24 files). Repeat N comes from `checklist-crNN-rN.md`.
- In the app repo the file belongs at `changes/<cr>/spec.md`, next to `changes/<cr>/intent.md`.
- Format: numbered requirements `### R1. <name>`, each with `Source:` and `Example:`; then Design notes, Out of scope,
  Open questions. 16.1 requirements (8 to 23) and 2335 words on average.
- Cost to make one (CLI list-price estimate): $0.0262, on top of $0.0244 for the intent file. Haiku 5.5.
- No policy conflicts are planted in these. The specs with planted conflicts are in `conflict-specs/`: don't use them.
- The prompt is `PROMPT` in `sdlc/lab/s05_specs.py`, without `CONFLICT_LINE`.
- A spec can only hold what its intent file holds: those state 95 of 130 requester facts.
- Build results from these specs (arm `spec`) go to `s05/results.jsonl` and `s05/patches/spec-<cr>-haiku-r<rep>.diff`.
  Build prompt: `inputs()` in `sdlc/lab/s05_build.py`.
