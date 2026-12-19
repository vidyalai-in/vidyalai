"""Part 5: check the 24 specs and, only if every check passes, write SPECS.sha256 and SPECS-READY.md for Part 6."""
import hashlib
import re
import sys

import sdlc_lab as L
from s05_specs import OUT, rows

recs = {r["name"]: r for r in rows("specs.jsonl") if r["arm"] == "spec-write" and r["ok"]}
names = [f"{cr}-r{rep}" for rep in (0, 1) for cr in L.DEV]
bad, n_req = [], []
for n in names:
    p = OUT / "specs" / f"{n}.md"
    if n not in recs or not p.exists():
        bad.append(f"{n}: missing")
        continue
    r, text = recs[n], p.read_text()
    body = text.split("## Design notes")[0]
    blocks = re.split(r"^### (?=R\d+)", body, flags=re.M)[1:]
    ids = [int(re.match(r"R(\d+)", b).group(1)) for b in blocks]
    n_req.append(len(blocks))
    if not blocks or len(set(ids)) != len(ids):
        bad.append(f"{n}: requirement numbers {ids}")
    for what in ("Source:", "Example:"):
        miss = [f"R{i}" for i, b in zip(ids, blocks) if what not in b]
        if miss:
            print(f"note, {n}: no {what} in {', '.join(miss)}")
    if "## Open questions" not in text:
        bad.append(f"{n}: no open questions section")
    if r["other_files"]:
        bad.append(f"{n}: changed other files {r['other_files']}")
    if not r["sandbox_enabled"] or r["sandbox_warning"]:
        bad.append(f"{n}: sandbox off")
if bad:
    sys.exit("NOT FROZEN:\n" + "\n".join(bad))
(OUT / "SPECS.sha256").write_text("".join(
    f"{hashlib.sha256((OUT / 'specs' / f'{n}.md').read_bytes()).hexdigest()}  specs/{n}.md\n" for n in sorted(names)))
cost = sum(recs[n]["run_cost_usd"] for n in names) / 24
words = sum(recs[n]["words"] for n in names) / 24
(OUT / "SPECS-READY.md").write_text(f"""# Part 5 spec files are ready (2026-12-19, frozen: `sha256sum -c SPECS.sha256` in this directory)

- One arm: `spec.md` written by Haiku 5.5 from the ticket, Part 4's `checklist` intent file, docs/policies and the code.
- Directory: `~/.cache/vidyalai-scratch/sdlc/s05/specs/`
- Naming: `<cr>-r<rep>.md`, cr = cr01..cr12, rep = 0 | 1 (24 files). Repeat N comes from `checklist-crNN-rN.md`.
- In the app repo the file belongs at `changes/<cr>/spec.md`, next to `changes/<cr>/intent.md`.
- Format: numbered requirements `### R1. <name>`, each with `Source:` and `Example:`; then Design notes, Out of scope,
  Open questions. {sum(n_req) / 24:.1f} requirements ({min(n_req)} to {max(n_req)}) and {words:.0f} words on average.
- Cost to make one (CLI list-price estimate): ${cost:.4f}, on top of $0.0244 for the intent file. Haiku 5.5.
- No policy conflicts are planted in these. The specs with planted conflicts are in `conflict-specs/`: don't use them.
- The prompt is `PROMPT` in `sdlc/lab/s05_specs.py`, without `CONFLICT_LINE`.
- A spec can only hold what its intent file holds: those state 95 of 130 requester facts.
- Build results from these specs (arm `spec`) go to `s05/results.jsonl` and `s05/patches/spec-<cr>-haiku-r<rep>.diff`.
  Build prompt: `inputs()` in `sdlc/lab/s05_build.py`.
""")
print("frozen: 24 specs,", f"{sum(n_req) / 24:.1f} requirements, {words:.0f} words, ${cost:.4f} each")
