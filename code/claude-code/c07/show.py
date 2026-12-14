import json,sys
S=json.load(open("summary.json"))
def f(d): return "-" if not d else f"{d['mean']:.4g} [{d['lo']:.4g}, {d['hi']:.4g}]" if d.get('lo') is not None else f"{d['mean']:.4g}"
for key in sys.argv[1:] or ["qa_haiku_targeted"]:
    print("==",key)
    for arm,d in S[key].items():
        if arm in("ratios","per_question"): continue
        print(arm, f"acc {d['correct']}/{d['n']} {d['ci']} deleg {d['delegated']} {d['agent_types']}")
        for m in ("main_tokens","total_tokens","sub_tokens","main_peak","main_output","cost","wall","main_requests","sub_requests","main_tool_calls","sub_tool_calls","brief_chars","report_chars","sub_first_write","sub_first_read","jaccard"):
            print("   ",m,f(d[m]))
        print("    total",{k:round(v) for k,v in d['total'].items()}, "main",{k:round(v) for k,v in d['main'].items()})
        for w in d['wrong']: print("    WRONG",w)
    print(S[key].get("ratios"))
    print(S[key].get("per_question"))
