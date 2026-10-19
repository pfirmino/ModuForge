---
name: unity-brief-planner
description: Turn a Unity game brief into an inspectable implementation plan and acceptance criteria.
---

# Unity Brief Planner

Use this skill at the start of every task, before changing code.

1. Read `AGENTS.md`, the user's brief, repository structure, Unity version, packages, scenes, test assemblies, build settings, and git status.
2. Translate the brief into observable acceptance criteria. Prefer criteria that can be tested, not vague goals like "feels good".
3. Separate required behavior, presentation, constraints, assumptions, and out-of-scope work.
4. For Unity APIs, search official Unity documentation and prefer docs for the project's Unity version. Save URLs and a short explanation in `artifacts/implementation-plan.md`.
5. Identify likely scripts/scenes/assets and whether scene/prefab editing is needed. Avoid manually editing serialized Unity YAML unless you understand the references and format.
6. Define exact verification commands available in this environment. Discover commands with `--help`; don't invent Unity CLI syntax.
7. Write/update `artifacts/implementation-plan.md` with:
   - Brief summary
   - Acceptance criteria checklist
   - Architecture/files
   - Documentation references
   - Test/build strategy
   - Risks and assumptions
8. Do not start implementation until the plan is coherent. If a critical requirement cannot be inferred safely, ask one concise question.
