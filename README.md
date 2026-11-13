## Third-party catalog v2 — 10 files per JSON chunk

The planning agent now generates `.artifacts/third-party-catalog/manifest.json` and `packages/package-NNN/chunk-NNNN.json` (max 10 files each), analyzes C# files in batches, and reviews **every chunk** against the GDD. The `milestone-planner` records file-level selections in `reuse-review.json` and writes exact reuse paths, dependencies and integration instructions into `.artifacts/implementation-plan.json`. The `unity-implementation` agent reads this plan before creating new code.

From the Unity project root:

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py inventory --project-root .
python3 ~/.config/opencode/scripts/third_party_catalog.py validate --project-root .
# After the inspector analyzes every C# file:
python3 ~/.config/opencode/scripts/third_party_catalog.py analysis-validate --project-root .
python3 ~/.config/opencode/scripts/third_party_catalog.py review-init --project-root .
# Planning agent reviews and persists all file decisions
python3 ~/.config/opencode/scripts/third_party_catalog.py review-validate --project-root .
# After Planning writes implementation-plan.json
python3 ~/.config/opencode/scripts/third_party_catalog.py plan-validate --project-root .
```

Read `docs/THIRD_PARTY_CATALOG_WORKFLOW.md` for complete instructions. The utility is a deterministic filesystem inventory and validation helper, **not** an agent orchestrator. Existing ignored Unity CLI skills and manual four-agent workflow remain intact.

---

# OpenCode Unity Harness — Setup and Usage

A manual four-agent workflow for Unity game development using OpenCode, Unity CLI, and your configured model (for example, Ollama/Qwen3-Coder). This repository includes agent instructions, on-demand skills, rules, and a lightweight OpenCode plugin. **No Python orchestrator or automatic phase progression is required.**

## 1. Installation

Back up your current OpenCode configuration before merging the repository:

```bash
cp -a ~/.config/opencode ~/.config/opencode.backup
```

Extract the harness archive into your global OpenCode configuration directory (adjust the ZIP location):

```bash
unzip -o ~/Downloads/opencode_harness_four_agent_updated.zip -d ~/.config/opencode/
```

**Warning:** `unzip -o` overwrites matching files, including `opencode.json`, `AGENTS.md`, and plugin files. If you have newer local customizations, merge those files manually instead of blindly overwriting them.

Expected layout:

```text
~/.config/opencode/
├── AGENTS.md
├── OPENCODE.md
├── opencode.json
├── agents/
│   ├── planning.md
│   ├── implementation.md
│   ├── art-pipeline.md
│   ├── qa.md
│   └── ... existing focused agents
├── skills/
│   ├── gameplay-programming/
│   ├── unity-scene-manipulation/
│   ├── asset-integration/
│   ├── scene-validator/
│   └── ... existing skills
├── rules/
└── plugins/
    └── unity-harness.ts
```

**Unity CLI skills:** Keep existing folders and `.gitignore` exclusions intact. Ignored official Unity CLI plugin skills are not duplicates to delete; custom development skills coexist with them.

## 2. Start OpenCode and verify Unity CLI

Open a terminal at the root of your Unity project:

```bash
cd /path/to/your/unity-project
opencode
```

Keep the Unity Editor open. In another terminal, verify the Unity CLI connection:

```bash
unity pipeline editors
```

Confirm the correct project is listed and the Editor phase is `ready`. If the project is not ready, resolve the Unity CLI connection before asking an agent to change the scene.

## 3. Choose a primary agent

Use OpenCode's agent selector (typically **Tab** in the terminal UI) to switch manually between these four primary agents:

| Agent | Owns | Does not own |
| --- | --- | --- |
| `planning` | GDD interpretation, project inspection, milestones, acceptance criteria, balance targets | Unity implementation changes |
| `implementation` | Gameplay code, Unity scene/prefab assembly, inputs, placeholders, balance **tuning** | Independent final QA certification |
| `art-pipeline` | Import and integration of user-provided models, rigs, animation, materials, audio | Gameplay logic and balancing |
| `qa` | Independent checks, test/build evidence, balance **measurement**, defect reports | Editing code, scenes, prefabs, art, tuning, or acceptance criteria |

Existing focused subagents remain available for explicitly requested focused work. They are **not** mandatory automatic stages.

## 4. Recommended development cycle

```text
Planning → Implementation → QA → [fixes by Implementation] → QA
                            ↓ after gameplay is working
                     Art Pipeline → QA
```

1. **Planning:** Inspect the project and brief; agree on the first small milestone and its measurable acceptance criteria.
2. **Implementation:** Implement the milestone in a real Unity scene, including GameObjects, components, prefab wiring, and placeholders—not just C# files. Compile and self-check.
3. **QA:** Independently inspect and test the milestone. Mark requirements `PASS`, `FAIL`, `BLOCKED`, or `NEEDS_REVIEW`, citing evidence.
4. **Fixes:** Return defects to Implementation, Art Pipeline, or Planning as appropriate. QA does not fix them. Run QA again after fixes.
5. **Art Pipeline (when assets exist):** Replace placeholder visuals with final art while preserving gameplay roots and stable `VisualRoot` anchors. Run QA again.

Art Pipeline is optional until final art is available. You decide when to switch agents and when a milestone is approved.

## 5. Copy-ready example prompts — ninja game

### Orchestrator - The agent that can control all 4 agents
```text
Assemble the current milestone in its specified Unity scene using the existing third-party catalog.

Prioritize reusing prefabs and components. Create new scripts only when strictly necessary.

Run lightweight Assembly QA to verify required GameObjects, serialized references and script compilation.

Repair only the reported issues and repeat until all three checks PASS or a genuine blocker is reached.

Minimize token usage, tool output and unnecessary planning. Do not run full Player builds or gameplay tests.
```


### Planning — inspect and plan

```text
Inspect the current Unity project using Unity CLI and read the game brief.

Identify existing gameplay mechanics, prefabs, scenes and scripts.

Create a milestone plan for implementing the ninja movement system, including horizontal movement, jumping, vertical wall running and wall jumping.

Define acceptance criteria for each milestone.

Do not modify the Unity project yet.
```

Review the plan and approve a single milestone before moving to Implementation.

### Implementation — deliver a playable milestone

```text
Implement the first approved milestone from the development plan.

Inspect and reuse existing mechanics before writing new code.

Use Unity CLI to modify the actual scene, create or configure required GameObjects, attach scripts, assign references and create placeholders where necessary.

Compile the project and perform targeted functional checks.

Do not stop after generating C# scripts. The milestone must be assembled into a playable Unity scene.

Report what was implemented and what remains unverified.
```

### QA — independently verify it

```text
Independently validate the most recently implemented milestone against its acceptance criteria.

Inspect the Unity scene, prefabs, attached components and serialized references.

Run available compilation checks, EditMode and PlayMode tests.

Report each requirement as PASS, FAIL, BLOCKED or NEEDS_REVIEW, including supporting evidence.

Do not modify scripts, scenes, prefabs or gameplay parameters. Report defects and identify which agent should fix them.
```

### Implementation — respond to QA failures

```text
Review the latest QA report. Fix only the defects assigned to Implementation.

Use Unity CLI to inspect and repair scene assembly and serialized references as needed.

Recompile and run targeted checks. Do not change acceptance criteria to make a failure pass.

Report changed files, Unity objects, checks run, and any remaining blockers.
```

### Art Pipeline — replace a placeholder ninja

Once your model has been placed under `Assets/Art/Staging/`:

```text
Inspect the new ninja character asset under Assets/Art/Staging/.

Integrate it into the existing player prefab, replacing the placeholder visual representation.

Preserve the gameplay root, movement scripts, colliders and serialized references.

Configure the model importer, rig, materials and available animations.

Verify prefab compatibility and report any missing assets or integration issues.

Do not modify gameplay mechanics.
```

After integration, return to QA for regression testing.

## 6. Skills: how they are used

Skills are short, focused instructions in `skills/<skill-name>/SKILL.md`. Agents should load only the skills needed for the current task, rather than reading every skill at session start.

For example, a wall-jump implementation may need `gameplay-programming`, `unity-scene-manipulation`, `prefab-assembly`, and `ui-input-systems`. Art integration may need `asset-integration`, `animation-integration`, and `materials-rendering`.

To test skill discovery explicitly, ask:

```text
Before starting, list the skills relevant to this task, load them, and briefly explain why each is needed. Prefer existing Unity CLI capabilities over inventing commands.
```

Some official Unity CLI skills and custom harness skills cover related topics. If their instructions appear to conflict, verify the actual installed Unity CLI commands and prioritize project safety and the specific task.

## 7. Plugin and guardrails

The existing `plugins/unity-harness.ts` supplies lightweight context and task hints. It **does not** switch agents, run automatic builds, delegate work, or approve milestones.

Agent instructions, rules, OpenCode permissions, manual approvals, and your Bubblewrap sandbox are separate safety layers. Plugin hints alone are **not** an enforced security boundary. The QA read-only rule must be followed even when a tool could technically write files.

Do not use destructive Git operations (`git reset --hard`, `git clean`, force push), delete large asset sets, or make risky scene changes without explicit approval and a recoverable checkpoint.

## 8. First-run validation checklist

- [ ] OpenCode starts without plugin errors.
- [ ] All four primary agents appear in the selector.
- [ ] `unity pipeline editors` shows the correct project as `ready`.
- [ ] Planning inspects the project without changing Unity files.
- [ ] Implementation loads relevant skills and creates a simple GameObject in a test scene.
- [ ] Implementation attaches a component and verifies serialized references.
- [ ] QA reports evidence without editing Unity project content.
- [ ] Art Pipeline replaces a placeholder visual without breaking its prefab (when a suitable asset is available).

Start with one simple object or mechanic before requesting a full level. The package was structurally checked, but the OpenCode plugin and Unity Editor integration must be verified on your machine.

## 9. Reporting and handoffs

Use `docs/templates/PHASE_HANDOFF_TEMPLATE.md` when changing agents and `docs/templates/QA_REPORT_TEMPLATE.md` for QA results. Reports should include the milestone, scene, actual commands/checks performed, evidence, changed files (when applicable), blockers, and the next responsible agent.

**A milestone is not complete merely because C# compiles.** Validate scene assembly, missing scripts and references, tests, builds when required, and each acceptance criterion. Unexecuted checks must not be labeled `PASS`.

---

## Original repository documentation

# Unity OpenCode Agents

**Unity AI Agent Workflow v0.4**

A lightweight AI-assisted development workflow for Unity projects, built specifically for **OpenCode**.

This repository provides a structured agent harness designed to help AI coding agents develop, modify, test, and validate Unity projects more reliably.

Originally based on [unity-claude-agents](https://github.com/YHQ0601/unity-claude-agents), the workflow has been adapted exclusively for OpenCode. The original Claude Code skills and hooks have been migrated to `.opencode/`, compatibility issues have been addressed, and integrations for other agent platforms have been removed.

The goal is to provide a reusable development environment that helps AI agents move beyond writing C# scripts and toward implementing complete, functional Unity features.

## Features

- **OpenCode-native workflow:** Agents, skills, rules, and hooks organized under `.opencode/`.
- **Specialized agents:** Dedicated responsibilities for planning, Unity development, architecture, asset creation, and quality assurance.
- **Unity Editor integration:** Designed to work alongside Unity CLI for scene inspection, GameObject manipulation, component configuration, and project validation.
- **Reusable skills:** Standardized procedures for feature implementation, task intake, testing, and project handoff.
- **Development guardrails:** Rules for safe C# development, asset handling, performance, and Unity project integrity.
- **Task-driven development:** Structured task cards with acceptance criteria, ownership boundaries, and validation requirements.
- **Project context management:** Lightweight documentation and session continuity to reduce repeated discovery.
- **Iterative validation:** Encourages agents to inspect, implement, test, and correct changes before reporting completion.

## Repository Structure

The workflow is organized around OpenCode's configuration conventions globally relative to the opencode config root tree (`~/.config/opencode`).

```text
.
├── AGENTS.md
├── opencode.json
│
├── .opencode/
│   ├── agents/
│   ├── skills/
│   ├── rules/
│   └── hooks/
│
└── docs/
    ├── ai/
    ├── tasks/
    └── templates/
```
The session state is stored relative to the project root tree:

```text
└── .artifacts/
    └── SESSION_STATE.md
```

### Core Components

| Component | Purpose |
|---|---|
| `AGENTS.md` | Shared development instructions and agent working agreement |
| `opencode.json` | OpenCode configuration, permissions, and additional instructions |
| `.opencode/agents/` | Specialized agent definitions and responsibilities |
| `.opencode/skills/` | Reusable development workflows and Unity-specific procedures |
| `.opencode/rules/` | Coding conventions, safety constraints, and project guidelines |
| `.opencode/hooks/` | Migrated and adapted workflow automation scripts |
| `docs/ai/` | Project context, architecture notes, and design references |
| `docs/tasks/` | Task queue and implementation tracking |
| `docs/templates/` | Templates for tasks, architectural decisions, and documentation |
| `.artifacts/` | Local session continuity data retained from the original scaffold stored in the project root tree|

> **Note:** Hook scripts under `.opencode/hooks/` are adapted workflow utilities. Their presence does not automatically register them as native OpenCode event hooks; execution depends on the configured integration.

## Requirements

- Unity Editor and a compatible Unity project
- [OpenCode](https://opencode.ai/)
- [Unity CLI](https://github.com/Unity-Technologies/unity-cli) for Editor automation
- An OpenCode-compatible AI model or provider

The workflow is intended to support both locally hosted and cloud-based models.

A local development stack can use:

- **Ollama** for local model inference
- **Qwen3-Coder** for code generation and tool-driven development
- **OpenCode** for agent orchestration
- **Unity CLI** for interacting with the Unity Editor

Model performance, tool-calling reliability, and context requirements depend on the selected model and hardware.

## Getting Started

### 1. Configure OpenCode

Ensure OpenCode is installed and configured with your preferred model provider.

```bash
opencode
```

### 2. Configure Unity CLI

Install and configure Unity CLI following its official documentation.

Verify that Unity CLI can communicate with your running Unity Editor:

```bash
unity status
```

### 3. Install the Workflow

Clone this repository:

```bash
git clone <repository-url>
```

For project-specific usage, place the workflow files in your Unity project's root directory.

For a reusable setup across multiple projects, install the relevant agents, skills, and instructions in your global OpenCode configuration:

```text
~/.config/opencode/
├── AGENTS.md
├── opencode.json
├── agents/
├── skills/
└── ...
```

Review and merge configuration files rather than replacing existing model providers, permissions, or plugins.

### 4. Start OpenCode

Launch OpenCode from your Unity project directory:

```bash
cd /path/to/UnityProject
opencode
```

The agent should read the applicable instructions, discover available skills, and inspect the project before making modifications.

## Development Workflow

The workflow follows a structured development cycle:

**Understand → Inspect → Plan → Implement → Validate → Repair → Complete**

### 1. Understand

The agent interprets the requested feature and identifies:

- Expected behavior and gameplay requirements
- Existing systems that can be reused
- Required assets, components, and scene changes
- Acceptance criteria and constraints

### 2. Inspect

Before implementing changes, the agent examines the relevant Unity project state.

This may include C# scripts, scenes, prefabs, GameObjects, components, serialized references, and existing project architecture.

When Unity CLI is available, the agent should prefer inspecting the running Unity Editor rather than making assumptions based solely on source files.

### 3. Plan

The agent creates a focused implementation plan identifying:

- Required code changes
- GameObjects and components to create or modify
- Prefabs and assets to reuse
- Scene references that must be assigned
- Tests and validation procedures

### 4. Implement

The agent implements changes incrementally using the appropriate tools.

For Unity scene operations, prefer Unity CLI and Editor APIs over directly editing serialized `.unity`, `.prefab`, or `.asset` files.

Creating a C# script alone does not constitute a completed feature. Required scene objects, component attachments, and serialized references must also be configured.

### 5. Validate

The agent verifies the implementation against its acceptance criteria.

Validation should include, where applicable:

- C# compilation
- Unity Editor and runtime errors
- GameObject and component existence
- Serialized reference integrity
- Scene and prefab configuration
- Edit Mode and Play Mode tests
- Actual gameplay behavior

### 6. Repair

If validation fails, the agent investigates the failure, revises its implementation, and repeats the relevant tests.

Failures must not be treated as successful completion merely because a tool command returned a successful exit code.

### 7. Complete

A task may be marked complete only when its acceptance criteria have been satisfied and the required validation evidence is available.

Any unverified or blocked requirement must be reported explicitly.

## Specialized Agents

The workflow uses specialized agents to separate responsibilities and reduce unnecessary context consumption.

Typical responsibilities include:

| Role | Responsibility |
|---|---|
| Planner | Requirement analysis, task decomposition, and implementation planning |
| Unity Developer | C# implementation, Unity CLI operations, and scene assembly |
| Architecture Reviewer | System design, dependencies, and maintainability |
| Asset Assistant | Placeholder assets and asset-related workflows |
| QA / Validator | Compilation checks, scene validation, testing, and failure analysis |
| Project Memory | Documentation, context summaries, and development continuity |

Actual agent names and availability depend on the definitions included in `.opencode/agents/`.

## Skills and Rules

Skills define reusable procedures for recurring development activities, including feature implementation, Unity CLI operations, validation, and handoff.

Rules establish consistent development practices and help prevent unsafe modifications.

Key principles:

- Inspect before modifying.
- Reuse existing project systems where practical.
- Prefer small, verifiable changes.
- Discover Unity CLI commands rather than guessing syntax.
- Avoid unnecessary modifications to `.meta` files and `ProjectSettings`.
- Prefer Editor-driven scene changes over direct YAML manipulation.
- Never assume a gameplay feature works without verification.
- Keep documentation aligned with the actual implementation.

## Task Management

Development tasks are tracked using Markdown task cards under:

```text
docs/tasks/
```

Task cards should include:

- Task description and source requirements
- Current status
- Suggested agent or owner
- Files and systems within scope
- Do-not-touch boundaries
- Acceptance criteria
- Validation plan
- Completion criteria

### Task Status

| Status | Meaning |
|---|---|
| `Todo` | Ready for implementation |
| `In Progress` | Explicitly claimed and actively being developed |
| `Blocked` | Requires additional information or resolution |
| `Done` | Acceptance criteria and validation requirements satisfied |

Agents should not automatically claim or start unrelated tasks without explicit instructions.

## Project Knowledge and Context

The Unity project itself is the source of truth.

Documentation should describe systems that actually exist or designs explicitly approved for implementation.

Unknown information should remain marked as `TBD` rather than being presented as fact.

Session continuity files can help preserve progress across agent sessions, but they must not override actual project state or task acceptance criteria.

## Compatibility

This fork targets **OpenCode exclusively**.

The original Claude Code and Codex adapter layers have been removed to simplify maintenance and avoid duplicated or conflicting agent instructions.

The workflow retains adapted concepts from the original project, including specialized agents, reusable skills, development rules, and task-based coordination.

It is not a Unity gameplay framework and does not prescribe a specific game architecture, genre, or gameplay system.

## Known Limitations

- Local models may vary significantly in instruction following, tool selection, and long-context reliability.
- Access to Unity CLI does not guarantee that an agent will use it correctly.
- Some gameplay behaviors require manual or additional automated verification.
- Migrated hook scripts may require explicit OpenCode integration to execute automatically.
- Fully autonomous game development is not guaranteed; the workflow is intended to improve reliability and provide clearer failure reporting.

## Acknowledgments

Based on [unity-claude-agents](https://github.com/YHQ0601/unity-claude-agents), originally developed as a lightweight multi-agent workflow scaffold for Unity projects.

This fork focuses on OpenCode integration, consolidated workflow instructions, and Unity development automation.

## References

- [OpenCode Documentation](https://opencode.ai/docs/)
- [OpenCode Agents](https://opencode.ai/docs/agents/)
- [OpenCode Skills](https://opencode.ai/docs/skills/)
- [OpenCode Rules](https://opencode.ai/docs/rules/)
- [Unity CLI](https://github.com/Unity-Technologies/unity-cli)
- [Unity Agent Plugin](https://github.com/Unity-Technologies/unity-agent-plugin/)


## Mandatory third-party reuse catalog

Planning now has a fail-closed package inventory gate before milestone generation. See [`docs/THIRD_PARTY_CATALOG_WORKFLOW.md`](docs/THIRD_PARTY_CATALOG_WORKFLOW.md) for setup, prompt, catalog coverage checks and permission notes. Existing Unity CLI plugin skills and `.gitignore` exclusions are preserved. No Python orchestrator was added.


## Native compaction and 65K context management

`opencode.json` enables native OpenCode `compaction.auto: true`, `compaction.prune: true`, and `compaction.reserved: 16000`. The local `qwen3-coder:latest` model is declared with `limit.context: 65536` and `limit.output: 8192` to align usage accounting with the configured Ollama context. **Ensure Ollama actually serves this model with at least 65536 context tokens**; declaring the limit in OpenCode does not change Ollama's runtime `num_ctx`.

These are native OpenCode options, not a custom 75%-usage timer. OpenCode may compact based on its own token accounting; manual `/compact` remains available if the model/provider does not report token usage accurately. The older proposed `compaction.keep.tokens` and `compaction.buffer` settings are intentionally not used.

Use `.artifacts/SESSION_STATE.md` for concise verified continuity. Template: `docs/templates/SESSION_STATE_TEMPLATE.md`. Checkpoint at milestone transitions and before manual `/compact`, then reread only the active milestone and relevant 10-file catalog chunks. QA keeps independent reports and must not change Unity project implementation.

### Suggested quick check

1. Back up your existing `~/.config/opencode/` and merge this ZIP; do not replace local secrets or customized settings blindly.
2. Restart OpenCode, inspect model context display and ensure there are no config validation errors.
3. Run a small planning/implementation task; use `/compact` and verify the agent resumes from `.artifacts/SESSION_STATE.md`.
4. Confirm the model's Ollama `num_ctx` matches the intended 65K window; inspect logs if compaction doesn't trigger.
5. Check that catalog work continues from the manifest/review ledger instead of reloading every chunk.

No Python agent orchestrator or new auto-delegation hook was added.

## Mandatory build validation before milestone completion

Each milestone follows **Implementation → independent QA (compile, scene integrity, EditMode/PlayMode, full Player build, requirements) → user approval**. Implementation must not set milestone COMPLETE. QA is read-only to Unity content, runs a real target-platform Player build, checks the authoritative BuildReport and output artifact, and records `.artifacts/qa/milestone-<id>-validation.json` plus raw evidence. If any required check fails or cannot run, the milestone stays BLOCKED/NEEDS_FIX.

Read `rules/milestone-build-validation.md` for detailed requirements and CLI usage. Use `docs/templates/MILESTONE_VALIDATION_SCHEMA.example.json` as the QA report starting point. Verify the installed CLI syntax with `unity build --help` rather than assuming flags are universally supported.

```bash
python3 ~/.config/opencode/scripts/validate_milestone_gate.py --project-root /path/to/UnityProject --milestone-id M1
```

The validator fails closed on missing statuses/evidence and does not execute Unity, establish evidence authenticity, or automatically approve milestones. A current-revision QA PASS and human/authorized approval remain required. Existing 10-file catalog chunks, selected `reuseAssets[]`, manual agents, and compaction settings are unchanged.


## Opt-in no-Python agent cycle (new)

Select **`@unity-orchestrator`** in OpenCode and ask: *"Implement milestone M1; delegate to the four workers, run QA and Player build after each repair, retry until the Node gate passes or the retry cap is hit; stop at READY_FOR_APPROVAL."*

This uses OpenCode Task delegation (workers are now `mode: all`) and a small TypeScript context plugin. It **does not** auto-start or run a background loop. Model-driven delegation is best-effort; if OpenCode lacks the Task tool, stop as BLOCKED. For fully deterministic unattended orchestration, a separate TypeScript state-machine runner would still be required.

After QA generates `.artifacts/qa/milestone-M1-validation.json`, run:

```bash
node ~/.config/opencode/scripts/validate_milestone_gate.mjs --project-root /home/pfirmino/Documents/Unity/TubbyNinja --milestone-id M1
```

The existing Python catalog and gate scripts are preserved for compatibility, but **the orchestrator does not require Python**. Copy `agents/`, `plugins/`, `rules/`, `scripts/` and other desired files into `~/.config/opencode/` after reviewing differences; do not overwrite local customizations blindly.
