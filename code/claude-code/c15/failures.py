"""Part 15: per-run behaviour of the two local-model arms, from transcripts and the proxy log.
Writes c15/behaviour.json and prints a table. Pilots excluded."""
import os
import json
import statistics as st
from collections import Counter
from pathlib import Path

C15 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c15"))
rows = [json.loads(l) for l in (C15 / "results.jsonl").read_text().splitlines()]
rows = [r for r in rows if r["arm"] in ("oc-local", "cc-local") and not r.get("note", "").startswith("pilot")]
proxy = [json.loads(l) for l in (C15 / "logs" / "proxy.jsonl").read_text().splitlines()]
by_tag = {}
for p in proxy:
    by_tag.setdefault(p["tag"], []).append(p)


def calls_cc(path):
    calls, compactions, limit_hits, final_text = [], 0, 0, False
    for l in Path(path).read_text().splitlines():
        e = json.loads(l)
        if e.get("type") == "result":
            final_text = True
        m = e.get("message") if isinstance(e.get("message"), dict) else {}
        c = m.get("content")
        if isinstance(c, list):
            for b in c:
                if b.get("type") == "tool_use":
                    calls.append((b["name"], json.dumps(b.get("input"), sort_keys=True)))
                if b.get("type") == "text" and e.get("type") == "user":
                    t = b.get("text", "")
                    compactions += t.startswith("This session is being continued")
                    limit_hits += t.startswith("Output token limit hit")
        elif isinstance(c, str) and e.get("type") == "user":
            compactions += c.startswith("This session is being continued")
            limit_hits += c.startswith("Output token limit hit")
    return calls, compactions, limit_hits, final_text


def calls_oc(path):
    calls, final_text = [], False
    OC_ERRORS[path] = []
    for l in Path(path).read_text().splitlines():
        e = json.loads(l)
        p = e.get("part") or {}
        if e.get("type") == "error":
            OC_ERRORS[path].append((e.get("error") or {}).get("type"))
        if e.get("type") == "tool_use":
            calls.append((p.get("tool"), json.dumps((p.get("state") or {}).get("input"), sort_keys=True)))
        if e.get("type") == "text":
            final_text = True
    return calls, 0, 0, final_text


def max_repeat(calls):
    best = run = 0
    prev = None
    for c in calls:
        run = run + 1 if c == prev else 1
        prev = c
        best = max(best, run)
    return best


OC_ERRORS = {}

def outside(r):
    import re
    own = (r.get('workdir') or '').rstrip('/').rsplit('/', 1)[-1]
    seen = set()
    for l in Path(r['transcript']).read_text().splitlines():
        try: e = json.loads(l)
        except Exception: continue
        m = e.get('message'); c = m.get('content') if isinstance(m, dict) else None
        blocks = c if isinstance(c, list) else []
        part = e.get('part') or {}
        texts = [json.dumps(b.get('input')) for b in blocks if b.get('type') == 'tool_use']
        if e.get('type') == 'tool_use': texts.append(json.dumps((part.get('state') or {}).get('input')))
        for t in texts:
            for d in re.findall(r'/tmp/cc-lab-1000/runs/([A-Za-z0-9_-]+)', t):
                if d != own: seen.add(d)
            if re.search(r'(find|ls|grep -r\S*)\s+/tmp/cc-lab-1000/?(\s|$|")', t): seen.add('<searched /tmp/cc-lab-1000>')
    return sorted(seen)

def committed(r):
    import subprocess
    wd = r.get('workdir')
    if not wd or not Path(wd).exists(): return False
    n = subprocess.run(['git','-C',wd,'rev-list','--count','HEAD'],capture_output=True,text=True).stdout.strip()
    return n.isdigit() and int(n) > 1

out = []
for r in rows:
    calls, comp, lim, fin = (calls_cc if r["arm"] == "cc-local" else calls_oc)(r["transcript"])
    reqs = [p for p in by_tag.get(r["tag"], []) if p["method"] == "POST" and p["path"].startswith("/v1/") and "count_tokens" not in p["path"]]
    outs = [(p["usage"].get("output_tokens") or p["usage"].get("completion_tokens") or 0) for p in reqs]
    ins = [(p["usage"].get("input_tokens") or p["usage"].get("prompt_tokens") or 0) for p in reqs]
    agent = [p for p in reqs if (p.get("params") or {}).get("n_tools")]
    first_agent = (agent[0]["usage"].get("input_tokens") or agent[0]["usage"].get("prompt_tokens")) if agent else None
    side = len(reqs) - len(agent)          # requests without tools: titles, summaries, compaction
    tests = sum(1 for n, i in calls if "pytest" in i)
    out.append(dict(arm=r["arm"], task=r["task"], rep=r["rep"], resolved=r["resolved"], timed_out=r["timed_out"],
                    wall_s=r["wall_s"], n_calls=len(calls), max_identical_in_a_row=max_repeat(calls),
                    test_runs=tests, compactions=comp, output_limit_hits=lim,
                    model_requests=len(reqs), side_requests=side, first_prompt=first_agent,
                    n_tools=(agent[0]['params'].get('n_tools') if agent else None), tools_chars=(agent[0]['params'].get('tools_chars') if agent else None), system_chars=(agent[0]['params'].get('system_chars') if agent else None), req_params={k: v for k, v in (agent[0]['params'] if agent else {}).items() if k not in ('n_messages',)}, max_prompt=max(ins or [0]),
                    max_output=max(outs or [0]), output_total=sum(outs), prompt_total=sum(ins),
                    edited=bool(r.get("diffstat", "").strip()) or committed(r), committed=committed(r), outside=outside(r), same_task_outside=any(d.startswith(r['task']+'-') for d in outside(r)), oc_errors=OC_ERRORS.get(r["transcript"], []), tools=Counter(n for n, _ in calls)))
(C15 / "behaviour.json").write_text(json.dumps(out, indent=1, default=dict))
for arm in ("oc-local", "cc-local"):
    a = [o for o in out if o["arm"] == arm]
    if not a:
        continue
    print(f"== {arm}: {len(a)} runs, resolved {sum(o['resolved'] for o in a)}, timeouts {sum(o['timed_out'] for o in a)}, "
          f"loops(>=5 identical calls) {sum(o['max_identical_in_a_row'] >= 5 for o in a)}, "
          f"compacted {sum(o['compactions'] > 0 for o in a)}, output-limit hit {sum(o['output_limit_hits'] > 0 for o in a)}, "
          f"ran tests {sum(o['test_runs'] > 0 for o in a)}, no edit {sum(not o['edited'] for o in a)}")
    print("   first prompt tokens median", st.median([o["first_prompt"] for o in a if o["first_prompt"]]),
          "| model requests mean", round(st.mean(o["model_requests"] for o in a), 1),
          "| output tokens mean", round(st.mean(o["output_total"] for o in a)),
          "| prompt tokens mean", round(st.mean(o["prompt_total"] for o in a)),
          "| max single output median", st.median(o["max_output"] for o in a))
    tools = Counter()
    for o in a:
        tools.update(o["tools"])
    print("   tools", dict(tools.most_common()))
    for o in a:
        print(f"   {o['task']:28s} res={int(o['resolved'])} to={int(o['timed_out'])} wall={o['wall_s']:6.0f} req={o['model_requests']:3d} "
              f"calls={o['n_calls']:3d} rep={o['max_identical_in_a_row']:2d} tests={o['test_runs']:2d} comp={o['compactions']} "
              f"lim={o['output_limit_hits']} maxout={o['max_output']:5d}")
