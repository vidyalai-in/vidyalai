# Part 4 intent files are ready (2026-12-19, frozen: `sha256sum -c INTENTS.sha256` in this directory)

- Best arm: `checklist` (interview with a topic checklist, up to 4 rounds of 1 to 4 questions).
  Requester facts stated: checklist 95/130 (73%), plain interview 73/130 (56%), one-shot 0/130. 65 facts x 2 repeats.
- Directory: `~/.cache/vidyalai-scratch/sdlc/s04/intents/`
- Naming: `<arm>-<cr>-r<rep>.md`, arm = oneshot | interview | checklist, cr = cr01..cr12, rep = 0 | 1.
  For Part 5 use `checklist-crNN-r0.md` for repeat 0 and `checklist-crNN-r1.md` for repeat 1 (24 files).
- `intents/rounds/<arm>-<cr>-r<rep>-k<n>.md` is the same file as it stood after round n (not needed for Part 5).
- In the app repo the file belongs at `changes/<cr>/intent.md`.
- Cost to make one (CLI list-price estimate): checklist $0.0223 for the interviewing agent, plus $0.0021 for the simulated requester;
  interview $0.0175 + $0.0014; one-shot $0.0091. Haiku 5.5.
- Per-fact labels for each file: `judge-sonnet.jsonl`, rows with cond `checklist-k4` (stated/partial/open/wrong/absent).
- Policy facts are deliberately not in the intent files (the prompt says not to copy policies).
