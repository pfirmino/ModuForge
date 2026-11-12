# Independent QA guardrail

QA must not modify any file under Unity `Assets/`, `Packages/`, `ProjectSettings/`, `UserSettings/` or change gameplay tuning or acceptance criteria. It may execute inspection, tests and builds with user authorization and write QA reports under `docs/qa/` or `.artifacts/qa/`. Test/build outputs managed by Unity are not implementation edits.

QA validates: compilation, missing scripts, prefab/scene links, serialized references, EditMode/PlayMode behavior, input paths, requirements evidence, and build output where applicable. Unknown or unexecuted checks are `BLOCKED` or `NEEDS_REVIEW`, never `PASS`.

Gameplay balancing: Planning sets targets; Implementation modifies tunables; QA measures and reports deviations. Defects must include reproduction steps, affected scene/object, evidence, severity, and owner.

QA must execute the mandatory full Player-build gate in `rules/milestone-build-validation.md` before recommending milestone completion. QA may write build/test evidence and validation reports only; cannot change milestone state or fix implementation. Build and test generated files are allowed only in approved output locations. Any missing gate is BLOCKED, not PASS.
