"""Repro checks for planted bugs that the PR's own tests don't catch: each passes on gold, fails on planted."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c11_review as r, hard_tasks
REPROS = {
 "toolz-dissoc-factory": "from toolz import dissoc\nd = {i: i for i in range(10)}\nassert dissoc(d, 'missing') == d\n",
 "cachetools-stacked": "import threading\nfrom cachetools import cached, LRUCache\n@cached(LRUCache(10), lock=threading.Lock())\ndef answer():\n    'doc'\n    return 42\nassert answer.__name__ == 'answer', answer.__name__\nassert answer.__wrapped__ is not None\n",
 "toolz-accumulate": "from operator import add\nfrom toolz import accumulate\nassert list(accumulate(add, [1, 2], initial=0)) == [0, 1, 3], list(accumulate(add, [1, 2], initial=0))\n",
 "tomlkit-comma-first": "import tomlkit\ndoc = tomlkit.parse('a = [1, 2]\\n')\ndoc['a'].insert(0, 9)\ns = tomlkit.dumps(doc)\nprint(repr(s))\nassert tomlkit.parse(s)['a'] == [9, 1, 2]\n",
 "mistune-deflist-indent": "import mistune\nmd = mistune.create_markdown(plugins=['def_list'])\nhtml = md('Term\\n: a\\n    : b\\n')\nprint(repr(html))\nassert html.count('<dd>') == 1\n",
}
out = {}
for tid, code in REPROS.items():
    res = {}
    for v in ("clean", "planted"):
        wd = r.build(tid, v)
        env = dict(os.environ, **hard_tasks.dev_env(wd))
        p = subprocess.run(["python", "-c", code], cwd=wd, env=env, capture_output=True, text=True, timeout=120)
        res["gold" if v == "clean" else "planted"] = dict(rc=p.returncode, out=(p.stdout + p.stderr).strip()[-300:])
        r.remove(wd)
    out[tid] = dict(code=code, **res)
    print(tid, res["gold"]["rc"], res["planted"]["rc"], "|", res["gold"]["out"][-150:], "|", res["planted"]["out"][-200:])
(r.OUT / "repros.json").write_text(json.dumps(out, indent=1))
