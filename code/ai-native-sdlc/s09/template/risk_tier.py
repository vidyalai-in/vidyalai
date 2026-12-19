"""Sort a change into low, medium or high risk from its paths and size. Python 3.11+, no packages.
Usage: python3 risk_tier.py risk-tiers.toml origin/main   (compares that branch with HEAD)"""
import subprocess, sys, tomllib
from fnmatch import fnmatchcase

def tier(files, policy):
    """files: list of (path, lines changed). Returns (tier, reason). First match wins, strictest first."""
    hit = lambda group: [p for p, _ in files if any(fnmatchcase(p, g) for g in policy["paths"][group])]
    lines, size = sum(n for _, n in files), policy["size"]
    if found := hit("high"): return "high", f"touches {found[0]}"
    if lines > size["high_over_lines"]: return "high", f"{lines} lines changed"
    if len(hit("low")) == len(files): return "low", "only docs or tests"
    if found := hit("medium"): return "medium", f"touches {found[0]}"
    if lines <= size["low_max_lines"] and len(files) <= size["low_max_files"]:
        return "low", f"small: {lines} lines in {len(files)} files"
    return "medium", f"{lines} lines in {len(files)} files"

if __name__ == "__main__":
    policy = tomllib.load(open(sys.argv[1], "rb"))
    git = ["git", "diff", "--numstat", "--no-renames", "-z", f"{sys.argv[2]}...HEAD"]
    rows = [r.split("\t", 2) for r in subprocess.run(git, capture_output=True, text=True, check=True).stdout.split("\0") if r]
    files = [(path, sum(int(n) for n in (a, d) if n != "-")) for a, d, path in rows]      # "-" marks a binary file
    if not files: sys.exit("no changes found")
    result, why = tier(files, policy)
    print(f"{result}: {why}")
