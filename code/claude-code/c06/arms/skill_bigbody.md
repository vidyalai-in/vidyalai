---
name: release-checklist
description: Release checklist for shopbill. Bumps the version everywhere, rolls the changelog, runs the tests and the docs check, then commits and tags. Use when the user asks to cut, prepare, ship, tag or publish a release, or to bump the version for one.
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

## Appendix: past releases and what went wrong

Read this only when a release step fails.

### 0.1.0
- Scope: docs and cart changes, 9 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 2.

### 0.1.1
- Scope: catalog and inventory changes, 9 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 4.

### 0.1.2
- Scope: catalog and tax changes, 9 changelog entries.
- Problem: CHANGES.md lost an entry during the move; fixed by rerunning step 5.

### 0.1.3
- Scope: reports and reports changes, 3 changelog entries.
- Problem: CHANGES.md lost an entry during the move; fixed by rerunning step 6.

### 0.1.4
- Scope: reports and tax changes, 3 changelog entries.
- Problem: the changelog date used the wrong timezone; fixed by rerunning step 4.

### 0.1.5
- Scope: cart and invoice changes, 8 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 5.

### 0.1.6
- Scope: cart and coupons changes, 6 changelog entries.
- Problem: a test depended on today's date; fixed by rerunning step 2.

### 0.1.7
- Scope: docs and coupons changes, 7 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 3.

### 0.1.8
- Scope: reports and docs changes, 2 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 3.

### 0.1.9
- Scope: docs and storage changes, 6 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 6.

### 0.1.10
- Scope: cart and cart changes, 5 changelog entries.
- Problem: a test depended on today's date; fixed by rerunning step 6.

### 0.1.11
- Scope: tax and tax changes, 5 changelog entries.
- Problem: the changelog date used the wrong timezone; fixed by rerunning step 5.

### 0.2.0
- Scope: coupons and inventory changes, 5 changelog entries.
- Problem: the docs check failed on a stale install line; fixed by rerunning step 3.

### 0.2.1
- Scope: inventory and catalog changes, 7 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 4.

### 0.2.2
- Scope: storage and reports changes, 8 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 3.

### 0.2.3
- Scope: money and catalog changes, 4 changelog entries.
- Problem: the changelog date used the wrong timezone; fixed by rerunning step 6.

### 0.2.4
- Scope: storage and cart changes, 9 changelog entries.
- Problem: CHANGES.md lost an entry during the move; fixed by rerunning step 2.

### 0.2.5
- Scope: docs and money changes, 9 changelog entries.
- Problem: the changelog date used the wrong timezone; fixed by rerunning step 2.

### 0.2.6
- Scope: reports and storage changes, 9 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 5.

### 0.2.7
- Scope: cart and coupons changes, 6 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 5.

### 0.2.8
- Scope: inventory and catalog changes, 2 changelog entries.
- Problem: a test depended on today's date; fixed by rerunning step 4.

### 0.2.9
- Scope: docs and invoice changes, 5 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 6.

### 0.2.10
- Scope: money and invoice changes, 6 changelog entries.
- Problem: the changelog date used the wrong timezone; fixed by rerunning step 5.

### 0.2.11
- Scope: docs and money changes, 6 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 5.

### 0.3.0
- Scope: money and inventory changes, 8 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 4.

### 0.3.1
- Scope: money and invoice changes, 7 changelog entries.
- Problem: the tag was created before the commit; fixed by rerunning step 6.

### 0.3.2
- Scope: storage and docs changes, 6 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 5.

### 0.3.3
- Scope: money and inventory changes, 6 changelog entries.
- Problem: the docs check failed on a stale install line; fixed by rerunning step 6.

### 0.3.4
- Scope: money and catalog changes, 4 changelog entries.
- Problem: the docs check failed on a stale install line; fixed by rerunning step 6.

### 0.3.5
- Scope: docs and cart changes, 7 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 5.

### 0.3.6
- Scope: docs and catalog changes, 5 changelog entries.
- Problem: the tag was created before the commit; fixed by rerunning step 4.

### 0.3.7
- Scope: docs and catalog changes, 8 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 2.

### 0.3.8
- Scope: money and coupons changes, 3 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 4.

### 0.3.9
- Scope: inventory and coupons changes, 7 changelog entries.
- Problem: the tag was created before the commit; fixed by rerunning step 2.

### 0.3.10
- Scope: cart and cart changes, 2 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 5.

### 0.3.11
- Scope: cart and catalog changes, 4 changelog entries.
- Problem: a test depended on today's date; fixed by rerunning step 3.

### 0.4.0
- Scope: docs and tax changes, 9 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 2.

### 0.4.1
- Scope: inventory and coupons changes, 9 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 5.

### 0.4.2
- Scope: money and reports changes, 6 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 6.

### 0.4.3
- Scope: cart and tax changes, 7 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 4.

### 0.4.4
- Scope: catalog and cart changes, 6 changelog entries.
- Problem: pyproject.toml and app/__init__.py disagreed; fixed by rerunning step 4.

### 0.4.5
- Scope: money and storage changes, 9 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 2.

### 0.4.6
- Scope: cart and coupons changes, 5 changelog entries.
- Problem: the docs check failed on a stale install line; fixed by rerunning step 3.

### 0.4.7
- Scope: invoice and invoice changes, 2 changelog entries.
- Problem: the docs check failed on a stale install line; fixed by rerunning step 3.

### 0.4.8
- Scope: storage and invoice changes, 3 changelog entries.
- Problem: the tag was created before the commit; fixed by rerunning step 2.

### 0.4.9
- Scope: storage and reports changes, 4 changelog entries.
- Problem: a release was cut from a dirty working tree; fixed by rerunning step 5.

### 0.4.10
- Scope: cart and inventory changes, 3 changelog entries.
- Problem: a coupon test was flaky under a different locale; fixed by rerunning step 6.

### 0.4.11
- Scope: catalog and inventory changes, 4 changelog entries.
- Problem: the tag was created before the commit; fixed by rerunning step 4.

