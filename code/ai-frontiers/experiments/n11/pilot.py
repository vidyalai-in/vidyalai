import os
import sys, json
sys.path.insert(0, os.path.expanduser('~/.cache/vidyalai-scratch/frontiers/lab'))
import selfimprove as S, ledger
sp = S.splits()
cl = ledger.client()
out = open(os.path.expanduser('~/.cache/vidyalai-scratch/n11/runs/pilot.jsonl'), 'a')
before = ledger.spent('n11')
for pname, prompt in [('base', S.BASE_PROMPT), ('oracle', S.ORACLE_PROMPT)]:
    for it in sp['heldout'][:10] + sp['shifted'][:5]:
        r = ledger.create(cl, 'n11', note=f'pilot {pname}', **S.agent_params(prompt, it['message']))
        text = ''.join(c.text for c in r.content if c.type == 'text')
        g = S.grade(text, it['gold'])
        out.write(json.dumps(dict(prompt=pname, id=it['id'], reply=text, gold=it['gold'], stop=r.stop_reason,
                                  usage=r.usage.model_dump(), **g)) + '\n')
        print(pname, it['id'], g['strict'], repr(text[:90]), '| gold', it['gold'])
print('pilot cost', ledger.spent('n11') - before)
