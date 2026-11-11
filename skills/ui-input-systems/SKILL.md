---
name: ui-input-systems
description: Implement Unity UI and cross-device input. Use when working on Unity game development tasks involving ui input systems.
---

# ui-input-systems

## Procedure

Inspect current Input System package, action assets, UI framework and event system.
- Map requirements to actions for keyboard, mouse, gamepad and touch; avoid duplicate action maps.
- Define control semantics (press, hold, release, gestures, thresholds) and device conflicts.
- Ensure input subscriptions are enabled/disabled correctly and do not leak.
- Configure EventSystem, input module, canvas scaling, navigation, focus and pause behavior.
- For touch, track touch IDs and per-touch origins; distinguish gesture movement from UI interaction.
- Assemble HUD/menu prefabs and wire buttons, events, text and gameplay references.
- Test each supported device path in PlayMode; a compiled input handler is not proof of functioning controls.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
