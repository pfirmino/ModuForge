---
name: unity-final-review
description: Review a Unity change set and produce an evidence-based delivery report.
---

# Unity Final Review

Before reporting completion:
- Compare the diff to the original brief and acceptance criteria.
- Check `git status --short` and `git diff --check`; don't discard pre-existing changes.
- Look for accidental generated files, secrets, unrelated edits, missing serialized references, and unhandled errors.
- Confirm test/build evidence comes from actual command output and exit codes.
- List criteria as PASS, FAIL, or NOT RUN with evidence.
- Include documentation URLs consulted, commands run, build path, limitations, and next actions.
- Never state "working" solely because code was generated or compiles; explain what was actually verified.
