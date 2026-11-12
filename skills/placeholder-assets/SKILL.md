---
name: placeholder-assets
description: Create functional temporary art without blocking gameplay. Use when working on Unity game development tasks involving placeholder assets.
---

# placeholder-assets

## Procedure

Use Unity primitives, simple materials, generated geometry and labels to build playable scenes.
- Match intended dimensions, pivots, colliders, gameplay silhouettes and visual hierarchy.
- Keep visual objects under a stable `VisualRoot`; gameplay logic stays on persistent roots.
- Mark placeholder objects/assets clearly and record replacement IDs.
- Prefer reusable placeholder prefabs and consistent temporary material palettes.
- Do not synthesize or replace final user art unless explicitly requested.
- Verify camera readability and collision behavior at actual gameplay scale.
- Produce `.artifacts/asset_manifest.json` entries for pending replacements.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
