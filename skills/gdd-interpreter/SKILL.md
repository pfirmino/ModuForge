---
name: gdd-interpreter
description: Translate game briefs into verifiable requirements. Use when working on Unity game development tasks involving gdd interpreter.
---

# gdd-interpreter

## Skills to load on demand
`brief-to-gdd`

## Requirements
- If the `BRIEF.md` file doesn't exist report immediately.
- If the `.artifacts/GDD.md` file doesn't exist,  load and run the `brief-to-gdd`. Only proceed to Procedure when the skill is completed and the `GDD.md` file exists.

## Procedure

Read the project brief and existing project state before writing requirements.
- Extract gameplay loops, controls, camera, UI, art, audio, performance, platforms and constraints.
- Assign stable requirement IDs (`REQ-###`) and label each as functional, nonfunctional, or visual.
- Distinguish explicit requirements from assumptions; ask for decisions when ambiguity blocks implementation.
- Define observable acceptance criteria, verification method and dependencies per requirement.
- Keep traceability from requirement -> milestone -> Unity object/script -> test -> evidence.
- Never declare visual or subjective requirements verified solely by successful compilation.
Output `.artifacts/requirements.json` using `references/requirements.schema.example.json` as a guide.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
