# Review instructions

## What this system is, and where a mistake costs most
Lendline runs loans for public libraries. Borrowing history is confidential.
Costly to get wrong: who may see a member's data, fines, the audit log, and
database migrations, which can't be undone. Cheap: wording, staff-only pages,
anything behind a flag that is off.

## How hard to look
- High-risk change (the costly list above, sign-in, CI and release files):
  follow every caller, and say what would happen on failure and on rollback.
- Docs, tests and wording: check that they are true, then stop.
- The description is a claim and the diff is evidence. If the diff does
  something that the description or `plan.md` doesn't mention, that's Important.

## Important means
It breaks behavior, exposes member data, or blocks a rollback.
Everything about style or naming is a Nit. At most five Nits per review.

## Evidence
Name the file and line, and the input that fails. Nothing inferred from a name.

## Second and later reviews
Look only at the new commits. Don't repeat a finding that was answered.
Report a repeated problem once and list every place it occurs.

## Skip
Formatting, lint and types (CI checks them), and generated files.
