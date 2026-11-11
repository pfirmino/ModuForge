---
name: unity-scene-manipulation
description: Safely modify Unity scenes using verified Unity CLI. Use when working on Unity game development tasks involving unity scene manipulation.
---

# unity-scene-manipulation

## Procedure

Before editing, inspect editor readiness, current scene, command list and object hierarchy.
- Prefer supported `unity command ...` operations; discover exact syntax on this installed CLI.
- For custom editor actions, use verified `unity command script eval` and UnityEditor APIs.
- Record the target scene and expected postconditions; make the smallest change.
- Use Undo registration for editor mutations where feasible; save only after validation.
- Confirm hierarchy, transforms, active state and component attachments after edits.
- Known working Undo: `unity command script eval "UnityEditor.Undo.PerformUndo();"`; it only reverses Undo-registered changes.
- Never assume Undo reverses external file edits or non-registered editor actions.
- Before destructive changes create an authorized Git checkpoint or scene copy. Never use `git reset --hard` or `git clean` automatically.
See `references/scene-manipulation.md`.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
