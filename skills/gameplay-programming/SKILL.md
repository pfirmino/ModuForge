---
name: gameplay-programming
description: Implement Unity gameplay mechanics with test hooks. Use when working on Unity game development tasks involving gameplay programming.
---

# gameplay-programming

## Procedure

Read the requirement, existing mechanics and assembly boundaries before coding.
- Reuse project conventions, Input System, physics setup, and relevant existing packages.
- Implement a small cohesive behavior at a time; avoid unnecessary architecture rewrites.
- Separate input capture, gameplay rules and presentation when practical.
- Make important tunables serialized and validated; avoid magic scene names and brittle Find calls.
- Handle lifecycle, null dependencies, pause, restart and platform-specific input.
- Create deterministic tests or instrumentation for each gameplay requirement.
- After writing code, wait for Unity recompilation and inspect console diagnostics.
- A C# file is not complete until its component is attached and exercised in a scene.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
