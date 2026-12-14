---
name: release-checklist
description: Release checklist for shopbill. Bumps the version everywhere, rolls the changelog, runs the tests and the docs check, then commits and tags. Use when the user asks to cut, prepare, ship, tag or publish a release, or to bump the version for one.
disable-model-invocation: true
---

# Release checklist

Follow every step, in order. Stop and report if a step fails.

1. Choose the new version. Use the version the user asked for. If they named only a level
   (patch, minor or major), bump that part of the current version. If they named neither,
   make a patch release.
2. Set the new version in all three places: `version` in pyproject.toml, `__version__` in
   app/__init__.py, and the `pip install shopbill==X.Y.Z` line in docs/install.md.
3. In CHANGES.md, move the entries under `## Unreleased` into a new section
   `## X.Y.Z (YYYY-MM-DD)` with today's date (`date +%F`). Leave an empty `## Unreleased`
   heading above it.
4. Run the tests: `python -m pytest -q`. Every test must pass.
5. Check the docs: `python scripts/check_docs.py`. It must print `docs OK`.
6. Commit everything with the message `Release X.Y.Z`. Then create an annotated tag `vX.Y.Z`
   whose message is `Release X.Y.Z` followed by the new section's entries, one per line.
   Don't push.
7. Report the new version and the output of steps 4 and 5.
