# Validation specification

Version: 0.1 | 2026-12-08 | Living specification

## Strategy
Validate once at the appropriate layer; do not remove necessary integration tests. Cache module test evidence by source/dependency/environment hash. Run impacted tests when configuration or composition changes; run full regression on module releases and MVP release.

| Stage | Check |
|---|---|
| Preflight | Schema, compatibility, required assets and versions |
| Assembly | Scene references, hierarchy, transforms, colliders and missing scripts |
| Compile | No new compiler errors |
| Gameplay | Requirement-specific EditMode/PlayMode tests and smoke playthrough |
| Visual | Screenshot review by Qwen VL when relevant; deterministic dimensions/colors checks |
| Performance | Fixed scene, resolution, hardware, frame-time and memory capture |
| Delivery | Build when required, report, human acceptance |

Critical requirements must all pass; skipped, flaky or unmeasured checks are not passes. Qwen VL is advisory, not a substitute for geometry measurements or gameplay tests. Record screenshot paths and review uncertainty.

## Evidence report
Requirement ID, expected behavior, test ID, command, exit code, result pass/fail/blocked/not-run, artifact path, version/hash and timestamp. Include remaining limitations and rollback state. User accepts or rejects each milestone.

## Greybox acceptance
Correct dimensions and transforms within specified tolerances, semantic colors, recognizable compound shapes, appropriate colliders, navigable scene and bounded rendering cost. No final-art quality claim.

## Release gate
Fresh install, local inference only, three supported briefs, all critical tests passed, editable Unity project and executable build, reproducible instructions and benchmark report. Performance target proposed at 60 FPS on a specified fixture; report frame-time percentiles, not just average FPS.
