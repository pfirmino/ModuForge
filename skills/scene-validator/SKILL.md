---
name: scene-validator
description: Validate actual scene and prefab integrity. Use when working on Unity game development tasks involving scene validator.
---

# scene-validator

## Procedure

Validate through Unity Editor object/serialization APIs, not source-text guesses.
- Check required scenes are in build settings and can load.
- Detect missing scripts, missing object references, required null serialized fields, invalid prefab links and broken variants.
- Verify required GameObjects exist, are active where appropriate, have components and correct layers/tags.
- Validate collider and Rigidbody/CharacterController configuration and expected UI/EventSystem.
- Compare hierarchy and objects against the milestone manifest; flag duplicate or orphaned objects.
- Where possible validate asset GUID paths, Animator controller/Avatar and referenced materials.
- Emit JSON with severity, object path, component, field, expected, actual and suggested repair.
- Report limitations explicitly; a clean scan is not proof of correct gameplay behavior.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
