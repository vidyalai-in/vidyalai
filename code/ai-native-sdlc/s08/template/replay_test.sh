#!/bin/bash
# Exercise the published runner with no model calls: saved patches and transcripts stand in for `claude`.
S=$HOME/.cache/vidyalai-scratch/sdlc/s08; D=/tmp/cc-lab-1000/s08-template
mkdir -p $D; cp -r $S/app/. $S/configs/good/. $S/template/evals $D/; cd $D; git init -q; git add -A
git -c user.name=lab -c user.email=lab@example.invalid commit -qm base
export PATH=/tmp/cc-lab-1000/venv/bin:$PATH TMPDIR=/tmp/cc-lab-1000 CLAUDE_BIN=$S/template/stub_replay.py REPLAY_COUNT=/tmp/cc-lab-1000/s08-count
t(){ rm -f $REPLAY_COUNT; echo "--- $1 <- $2"; REPLAY=$2 python evals/run.py $1 2>&1 | tail -14; echo "exit ${PIPESTATUS[0]}"; }
t hold-confirmation good/hold-confirmation/0
t hold-confirmation contradict/hold-confirmation/0,contradict/hold-confirmation/2
t hold-confirmation contradict/hold-confirmation/0,good/hold-confirmation/0,good/hold-confirmation/1
t copy-title desc/copy-title/0,desc/copy-title/2
t loan-period ERR
ALL=$(python -c 'import yaml,glob; print(",".join("good/%s/1"%yaml.safe_load(open(p))["name"] for p in sorted(glob.glob("evals/cases/*.yaml"))))')
t "" $ALL
cd /; rm -rf /tmp/cc-lab-1000/s08-template /tmp/cc-lab-1000/s08-count
