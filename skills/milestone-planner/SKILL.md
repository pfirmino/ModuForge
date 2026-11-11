---
name: milestone-planner
description: Plan small independently testable playable increments. Use when working on Unity game development tasks involving milestone planner.
---

# milestone-planner

## Procedure

Read requirements, project inventory and current milestone state.
- Build a dependency-ordered plan with one playable outcome per milestone.
- Prefer vertical slices: code + scene + input + visuals + tests together.
- Specify scene(s), prefabs, scripts, tests, assets, risks, and exact pass criteria.
- Mark asset dependencies as placeholder-capable or externally blocked.
- Estimate effort only as relative complexity; do not invent dates.
- Do not start a new milestone while mandatory gates on the current one fail.
Output/update `harness/milestone_state.json` with IDs, dependencies, status, checks and evidence paths.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
