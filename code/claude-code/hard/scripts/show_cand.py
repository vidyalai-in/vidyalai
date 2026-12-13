"""Print a candidate: subject, effective diff, and the source of its fail-to-pass tests (at HEAD)."""
import os
import ast, json, subprocess, sys
from pathlib import Path
HARD = Path(os.path.expanduser("~/.cache/vidyalai-scratch/hard"))

def test_src(repo, path, names):
    src = subprocess.run(["git", "-C", str(HARD / "repos" / repo), "show", f"HEAD:{path}"], capture_output=True, text=True).stdout
    tree = ast.parse(src); lines = src.splitlines(); out = []
    def visit(body, prefix):
        for n in body:
            if isinstance(n, ast.ClassDef): visit(n.body, prefix + (n.name,))
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and prefix + (n.name,) in names:
                s = min([d.lineno for d in n.decorator_list] + [n.lineno])
                out.append("\n".join(lines[s - 1:n.end_lineno]))
    visit(tree.body, ())
    return out

def show(repo, commit, maxdiff=400, maxtest=200):
    c = next((json.loads(l) for f in [HARD / "candidates" / f"{repo}.jsonl", HARD / "candidates" / f"{repo}.partial.jsonl", HARD / "candidates" / "v1" / f"{repo}.jsonl"] if f.exists()
             for l in f.read_text().splitlines() if json.loads(l)["commit"].startswith(commit)))
    print(f"### {repo} {c['commit'][:8]} {c['date']} lines={c['diff_lines']} files={c['src_files']} f2p={len(c['f2p'])} p2p={c['n_p2p']}\n{c['subject']}")
    body = subprocess.run(["git", "-C", str(HARD / "repos" / repo), "log", "-1", "--format=%b", c["commit"]], capture_output=True, text=True).stdout.strip()
    if body: print("BODY:", body[:600])
    d = c["diff"].splitlines(); print("\n".join(l for l in d[:maxdiff] if not l.startswith("index ")))
    names = {}
    for t in c["f2p"]:
        p, *parts = t.split("[")[0].split("::"); names.setdefault(p, set()).add(tuple(parts))
    print("F2P:", c["f2p"][:40])
    for p, ns in names.items():
        src = "\n\n".join(test_src(repo, p, ns)).splitlines()
        print(f"--- tests in {p}:\n" + "\n".join(src[:maxtest]))

if __name__ == "__main__":
    show(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:]))
