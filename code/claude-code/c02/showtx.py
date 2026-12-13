import json,sys
def show(f, n=400):
    for l in open(f):
        try: e=json.loads(l)
        except Exception:
            try: e=json.loads(l.replace("\\<email>", "\\n<email>"))
            except Exception: print('BADLINE', l[:150]); continue
        if e.get('type')=='assistant':
            for b in e['message']['content']:
                if b.get('type')=='tool_use': print('CALL',b['name'],json.dumps(b['input'])[:n])
                elif b.get('type')=='text': print('TEXT',b['text'][:n])
        elif e.get('type')=='user':
            c=e['message']['content']
            if isinstance(c,list):
                for b in c:
                    if b.get('type')=='tool_result':
                        cc=b.get('content'); cc=cc if isinstance(cc,str) else json.dumps(cc)
                        print('  RES', ('ERR ' if b.get('is_error') else '')+cc[:n].replace('\n',' | '))
        elif e.get('type')=='system' and e.get('subtype') not in ('init','thinking_tokens'): print('SYS',json.dumps(e)[:n])
        elif e.get('type')=='result': print('RESULT perm_denials', json.dumps(e.get('permission_denials'))[:1500])
for f in sys.argv[1:]:
    print('=====',f); show(f)
