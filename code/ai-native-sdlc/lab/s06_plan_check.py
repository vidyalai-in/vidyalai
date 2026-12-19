"""Compare a branch with its plan: python3 tools/plan_check.py changes/<id> [base branch]"""
import re
import subprocess
import sys
from pathlib import Path

TEST_FILE = re.compile(r"(^|[/._-])tests?[/._-]|[._-]spec\.", re.I)
ID = re.compile(r"(?<![A-Za-z0-9])R\d+(?![A-Za-z0-9])")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout.decode(errors="replace")


def section(text, name):
    found = re.search(rf"^## {name}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found[1] if found else ""


def main(folder, base="origin/main"):
    own = Path(folder).as_posix() + "/"
    plan, spec = (Path(folder, name).read_text(encoding="utf-8") for name in ("plan.md", "spec.md"))
    listed = re.findall(r"^\s*[-*] +`([^`]+)`(.*)", section(plan, "Files"), re.M)
    proof = section(plan, "Proof")
    planned = {p for p, note in listed if not p.startswith(own) and not re.match(r"[^:]*:?\s*no change", note)}
    required = set(re.findall(r"^#+ +(R\d+)\b", spec, re.M))
    if not planned or not required:
        sys.exit("Nothing to check: no files listed in plan.md, or no R1, R2... headings in spec.md.")
    diff = ["diff", "--no-color", "--no-ext-diff", f"{base}...HEAD"]
    names = git(*diff, "--no-renames", "--name-only", "-z").split("\0")       # a rename is two paths
    changed = {p for p in names if p and not p.startswith(own)}
    folders = tuple(p for p in planned if p.endswith("/"))      # "docs/api/" covers everything below it

    tested, in_test = set(), False                              # ids on lines this branch adds to test files
    for line in git(*diff, "-M", "-U0").split("\n"):
        if line.startswith("+++ "):
            in_test = bool(TEST_FILE.search(line[4:]))
        elif line.startswith("+") and in_test:
            tested |= set(ID.findall(line))
    excused = {i for line in proof.splitlines() if "no new test" in line.lower() for i in ID.findall(line)}
    report = {
        "Changed, but not in the plan": {p for p in changed - planned if not p.startswith(folders)},
        "In the plan, but not changed": {p for p in planned - changed
                                         if not (p in folders and any(c.startswith(p) for c in changed))},
        "Requirement not in the plan's Proof section": required - set(ID.findall(proof)),
        "Requirement that no new test names": required - tested - excused,
    }
    edited = set(git(*diff, "--diff-filter=M", "--name-only", "-z").split("\0"))
    for name in sorted(edited & {own + "plan.md", own + "spec.md"}):
        print(f"Note: this branch edits {name}. Review that edit too.")
    for title, items in report.items():
        for item in sorted(items, key=lambda i: (len(i) * title.startswith("Req"), i)):     # R2 before R10
            print(f"{title}: {item}")
    if any(report.values()):
        sys.exit(1)
    print("The branch matches its plan.")


if __name__ == "__main__":
    main(*sys.argv[1:])
