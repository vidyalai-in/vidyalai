---
name: spec
description: Turn an accepted intent.md in changes/[id]/ into a numbered spec.md next to it
argument-hint: "[change-id]"
disable-model-invocation: true
---

Write `changes/$0/spec.md` from `changes/$0/intent.md`. Don't build anything.

1. Read the intent, every file in docs/policies/ and the code this change touches.
2. Copy the headings from `changes/TEMPLATE/spec.md`.
3. Carry over every rule in the intent, with its numbers, dates and exceptions: one rule per requirement.
4. Add a requirement only for a policy that changes what gets built here. Say what it means for this
   change, and cite the file and rule number.
5. Check the policies against each other, and against the intent. Where two of them disagree about this
   change, don't choose one: list it under "Decide first", quote both rules, and name who owns each.
6. Give each requirement one example with concrete values that could become a test.
7. Never turn your own guess into a requirement, and never call something out of scope because nobody
   mentioned it. What nobody has decided is a question.
8. Read the intent once more, rule by rule, and fix anything the spec lost or changed.

Change no other file. Finish by listing what is under "Decide first".
