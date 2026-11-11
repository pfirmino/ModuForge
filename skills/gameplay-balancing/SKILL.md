---
name: gameplay-balancing
description: Tune gameplay using measurable targets and repeatable tests. Use when working on Unity game development tasks involving gameplay balancing.
---

# gameplay-balancing

## Procedure

Identify tunable parameters and desired player experience from GDD.
- Record baseline metrics: movement speed, jump distance, damage, cooldowns, enemy pressure and completion time.
- Use deterministic simulations or repeatable PlayMode scenarios where possible.
- In Implementation mode, change a small set of parameters at a time and record before/after metrics.
- In QA mode, measure and compare only; never modify tunables, scenes, scripts, or acceptance thresholds.
- Preserve design intent and platform constraints; avoid optimizing solely for synthetic test scores.
- Flag subjective feel and difficulty for human playtesting, not automatic PASS.
- Implementation maintains the balance changelog and regression checks; QA independently reports measured metrics and deviations from Planning-approved targets.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
