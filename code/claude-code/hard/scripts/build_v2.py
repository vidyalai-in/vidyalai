"""Build the v2 extension candidates (spec file from HARD_SPEC, default spec_v2_cands.json) with 3 workers.
Same build() as build_tasks.py; only the spec file and the worker count differ."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
os.environ.setdefault("HARD_SPEC", "spec_v2_cands.json")
sys.path.insert(0, str(Path(__file__).parent))
import build_tasks  # noqa: E402

_fresh = build_tasks.fresh_copy


def fresh_copy(repo, dest):
    """As harvest.fresh_copy, then drop dangling symlinks (networkx's benchmarks/pyproject.toml points to a
    name with a trailing newline), which make shutil.copytree fail."""
    _fresh(repo, dest)
    for p in Path(dest).rglob("*"):
        if p.is_symlink() and not p.exists():
            p.unlink()


build_tasks.fresh_copy = fresh_copy

if __name__ == "__main__":
    specs = json.loads((build_tasks.HARD / build_tasks.SPEC_FILE).read_text())
    if len(sys.argv) > 1:
        specs = [s for s in specs if s["id"] in sys.argv[1:]]
    (build_tasks.HARD / "tmp").mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(build_tasks.build, specs):
            print(*r, flush=True)
