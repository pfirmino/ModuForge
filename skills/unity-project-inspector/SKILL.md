---
name: unity-project-inspector
description: Inspect project and editor state before modifying. Use when working on Unity game development tasks involving unity project inspector.
---

# unity-project-inspector

## Procedure

Start read-only. Verify Unity Editor connection with `unity pipeline editors` and discover available commands rather than assuming them.
- Inspect Unity version, active/open scenes, build targets, installed packages, assembly definitions and compile errors.
- Inventory scene roots, critical prefabs, components, script bindings, input actions, tests, materials and existing mechanics.
- Search for reusable code and package mechanics before proposing new scripts.
- Record scene/prefab paths and GUIDs when possible; avoid relying on object names alone.
- If inspection APIs are missing, report coverage gaps and use authorized Unity Editor scripts.
- Write a concise structured snapshot to `harness/project_state.json`; never infer that unseen objects exist.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
