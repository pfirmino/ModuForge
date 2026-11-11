# Four-agent manual Unity workflow

- The user manually selects `planning`, `implementation`, `art-pipeline`, or `qa` as OpenCode primary agents. Never automatically start or switch phases.
- Planning: inspect project, requirements, milestone plan, gameplay balance targets; no Unity edits.
- Implementation: code, scene/prefab assembly, input, placeholders, gameplay balance **changes** against approved targets.
- Art Pipeline: import user-provided models/textures/animations/audio; preserve gameplay roots and `VisualRoot` replacement anchors.
- QA: independent verification and balance **measurement**, read-only to Unity project content and acceptance criteria. Report defects to Implementation, Art, or Planning. Never fix defects or tune parameters.
- `regression-recovery` may guide QA diagnosis, but repair belongs to Implementation or Art.
- Keep reports concise and evidence-based; `PASS`, `FAIL`, `BLOCKED`, `NEEDS_REVIEW` are distinct.
- Use existing `skills/` for the Unity CLI plugin skills, including ignored vendor directories. Do not duplicate or remove them.
- Agent definitions live under global `agents/`; skills live under global `skills/`; plugin hooks under global `plugins/`.
- No Python orchestrator, autonomous delegation, or automated phase progression.
