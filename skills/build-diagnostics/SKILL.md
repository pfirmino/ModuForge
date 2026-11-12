---
name: build-diagnostics
description: Diagnose compile, editor, runtime and build failures. Use when working on Unity game development tasks involving build diagnostics.
---

# build-diagnostics

## Procedure

Wait for compilation/import completion before reading diagnostics.
- Collect Unity Console messages, Editor.log, test output and build reports for the current run.
- Separate compile errors, missing references, import failures, runtime exceptions and warnings.
- Group identical stack traces; prioritize root causes and errors introduced by current changes.
- Compare against known baseline issues; never hide unrelated blockers.
- Propose the smallest correction, then recompile and rerun affected tests.
- Preserve raw logs and write concise structured summaries with source paths/line numbers.
- Do not claim a build passed without a successful build report and output artifact.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.

## Independent QA ownership
When used by QA, diagnose and report only; do **not** apply proposed fixes. Capture run-specific logs and distinguish existing warnings from actual compilation/build errors. A missing Editor connection, stale log, or no BuildReport is BLOCKED, not PASS. Refer to `rules/milestone-build-validation.md`.
