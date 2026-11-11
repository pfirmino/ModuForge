---
name: asset-integration
description: Import and safely replace user-provided art assets. Use when working on Unity game development tasks involving asset integration.
---

# asset-integration

## Procedure

Only process assets explicitly made available to the project.
- Inspect staging folder and manifest; verify file existence, format, role, license/provenance notes if supplied.
- Validate units, orientation, pivot, normals, topology, material slots, textures, rig and animation compatibility.
- Import to stable asset paths, preserve `.meta` files/GUIDs and avoid destructive renames.
- Swap or update only replaceable visual children where possible; preserve gameplay root, collider and scripts.
- For necessary collider/rig/animation changes, document and test affected mechanics.
- Apply materials, importer settings and prefab overrides; inspect actual scene instances.
- Run reference, animation, scene, PlayMode and build regression checks.
- If incompatible or ambiguous, stop and report a precise asset integration blocker.
See `references/asset-manifest.example.yaml`.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
