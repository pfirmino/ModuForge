---
name: prefab-assembly
description: Assemble prefabs, components and serialized references. Use when working on Unity game development tasks involving prefab assembly.
---

# prefab-assembly

## Procedure

Inspect target prefab and scene instances before editing.
- Create stable gameplay roots and child visual roots; keep replaceable art separate.
- Attach required scripts to correct GameObjects, configure colliders, layers, tags and serialized values.
- Assign object references using Unity Editor APIs and verify actual serialized fields.
- Instantiate required prefabs in the intended scene; verify activation, parenting and transforms.
- Check nested prefabs, variants, overrides, missing scripts and broken GUID references.
- Avoid overwriting user-authored prefab overrides without explicit authorization.
- Emit a manifest of expected components and references, then invoke `scene-validator`.
- Do not report completion based only on prefab asset existence.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
