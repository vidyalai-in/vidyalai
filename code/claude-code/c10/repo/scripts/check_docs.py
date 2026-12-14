"""Check the docs: relative links resolve and the install page names the current version."""

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []
version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
for page in sorted((ROOT / "docs").glob("*.md")):
    for target in re.findall(r"\]\(([^)#]+)\)", page.read_text()):
        if "://" not in target and not (page.parent / target).exists():
            errors.append(f"{page.name}: broken link {target}")
install = (ROOT / "docs" / "install.md").read_text()
if f"shopbill=={version}" not in install:
    errors.append(f"install.md: does not say 'pip install shopbill=={version}'")
for e in errors:
    print("ERROR", e)
print("docs OK" if not errors else f"{len(errors)} docs error(s)")
sys.exit(1 if errors else 0)
