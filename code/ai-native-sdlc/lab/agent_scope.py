"""Fail a change that touches files its stage may not. Usage: python3 agent_scope.py <base> <stage>"""
import re, subprocess, sys, tomllib

def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout

def matches(path, pattern):
    """** crosses folders, * stays inside one."""
    parts = [".*" if p == "**" else "[^/]*" if p == "*" else re.escape(p) for p in re.split(r"(\*\*|\*)", pattern)]
    return re.fullmatch("".join(parts), path) is not None

def out_of_scope(paths, policy, stage):
    allowed, never = policy["stages"][stage]["may_change"], policy["never"]
    return [p for p in paths if any(matches(p, n) for n in never) or not any(matches(p, a) for a in allowed)]

if __name__ == "__main__":
    base, stage = sys.argv[1:]
    policy = tomllib.loads(git("show", f"{base}:agent-scope.toml"))      # from the base, not the change
    changed = git("diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD").split("\0")[:-1]
    bad = out_of_scope(changed, policy, stage)
    print("\n".join(f"outside the {stage} scope: {p}" for p in bad) or f"{len(changed)} files, all inside the {stage} scope")
    sys.exit(bool(bad))
