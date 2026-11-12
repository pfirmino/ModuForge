---
name: build-release
description: Produce verified target-platform game builds. Use when working on Unity game development tasks involving build release.
---

# build-release

## Procedure

Read configured target platform, scenes, build profile and acceptance criteria.
- Confirm project compiles and tests pass before attempting release.
- Build with explicit target, development/release flags, scene list and output directory.
- Inspect BuildReport result, warnings, artifact existence and size.
- Run an appropriate smoke test on the produced build where executable; otherwise report BLOCKED.
- Record Unity version, git revision (if available), build options, platform, checksums and output path.
- Never publish/upload/distribute or modify signing credentials without user approval.
- Distinguish a successful build from a verified playable release.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.

## Mandatory milestone validation (not publication)
For milestone verification, execute a real target-platform Unity Player build using the **installed** Unity CLI syntax verified by `unity build --help` (or an authorized equivalent Editor build). Capture command, target, output path, exit code, authoritative Unity BuildReport verdict, errors and produced artifact. A `unity recompile` success is not a Player build. Missing/empty artifact, nonzero exit, failed/unknown verdict, or build/compile errors mean FAIL/BLOCKED. Save raw evidence in `.artifacts/qa/milestone-<id>/`. Run an appropriate smoke test separately; never conflate build success with gameplay correctness. QA alone reports gate verdict; the user/authorized workflow approves milestone completion.
