# Independent QA guardrail

QA must not modify any file under Unity `Assets/`, `Packages/`, `ProjectSettings/`, `UserSettings/` or change gameplay tuning or acceptance criteria. It may execute inspection, tests and builds with user authorization and write QA reports under `docs/qa/` or `.artifacts/qa/`. Test/build outputs managed by Unity are not implementation edits.

QA validates: compilation, missing scripts, prefab/scene links, serialized references, EditMode/PlayMode behavior, input paths, requirements evidence, and build output where applicable. Unknown or unexecuted checks are `BLOCKED` or `NEEDS_REVIEW`, never `PASS`.

Gameplay balancing: Planning sets targets; Implementation modifies tunables; QA measures and reports deviations. Defects must include reproduction steps, affected scene/object, evidence, severity, and owner.
