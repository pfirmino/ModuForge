---
name: regression-recovery
description: Recover safely from failed milestones and regressions. Use when working on Unity game development tasks involving regression recovery.
---

# regression-recovery

## Procedure

Read last known-good checkpoint, failing evidence and recent changes.
- Classify failure as environment, code, scene, asset, test, requirement ambiguity or flaky test.
- Implementation/Art may attempt focused repair and rerun checks; QA must only diagnose, reproduce, and assign the defect to its responsible agent.
- Track failure signatures and retry counts; avoid repeating identical failed fixes.
- Respect configured retry/time budgets; escalate destructive or ambiguous recovery.
- Use verified Editor Undo only for Undo-registered operations; Git rollback requires explicit authorization.
- Never use `git reset --hard`, `git clean`, forced branch rewrites or destructive mass deletes automatically.
- Keep failure logs, diffs and unresolved blockers for resumption.
- Only the deterministic harness may set milestone status to PASSED.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
