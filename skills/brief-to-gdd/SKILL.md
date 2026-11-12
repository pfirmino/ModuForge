
---
name: brief-to-gdd
description: Generate a structured GDD.md from BRIEF.md when the GDD is missing or explicitly requested.
---

# Brief to GDD

## Trigger

Use this skill when:
- A Unity development task requires a GDD.
- `GDD.md` does not exist.
- `BRIEF.md` exists.
- Or the user explicitly requests GDD generation.

## Procedure

1. Search for `GDD.md` in the project root and `docs/`.
2. If a GDD exists, use it. Never overwrite it automatically.
3. If missing, locate and read `BRIEF.md`.
4. Inspect the Unity project to identify existing mechanics,
   scenes, assets, technical constraints and reusable systems.
5. Generate `GDD.md` in the project root using the structure below.
6. Preserve all explicit requirements from the brief.
7. Do not invent mechanics, story elements or design decisions.
8. Mark missing information as `TBD`.
9. Record assumptions separately from confirmed requirements.
10. Report the generated document and unresolved questions.

## GDD structure

1. Game Overview
2. Target Audience
3. Genre and Platform
4. Core Gameplay Loop
5. Player Mechanics
6. Controls and Input
7. Combat and Interaction
8. Enemies and AI
9. Level Design and Progression
10. Game Systems
11. Art Direction
12. Animation
13. Audio
14. UI and UX
15. Technical Requirements
16. Scope and Constraints
17. Acceptance Criteria
18. Open Design Questions

Omit irrelevant sections or mark them TBD.

## Guardrails

- `BRIEF.md` is the authoritative source until the GDD is approved.
- Never overwrite an existing GDD.
- Never silently expand project scope.
- Distinguish existing implementation from intended design.
- Do not treat assumptions as approved requirements.
- Do not modify Unity scenes, prefabs or gameplay code.
- Report the GDD as DRAFT until reviewed by the user.

## Completion

The skill succeeds when:
- `GDD.md` exists.
- Every explicit BRIEF requirement is represented.
- Unknown requirements are marked TBD.
- No unapproved mechanics have been introduced.
- The user is informed that the GDD requires approval.
