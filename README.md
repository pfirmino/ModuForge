# Updated four-agent OpenCode Unity harness

This is the existing harness adapted for **manual** primary-agent selection. Original rules, plugin, existing agents, project docs, and all Unity CLI vendor skills are retained. No Python orchestrator is included.

## Install
This repository uses the **global** OpenCode layout (`~/.config/opencode/`): `agents/`, `skills/`, `rules/`, `plugins/`, `AGENTS.md`, `OPENCODE.md`, and `opencode.json`. Merge into your existing configuration; back up customized files first.

## Primary agents
- `planning`: requirements, milestones, balance targets.
- `implementation`: gameplay/scene/prefab work and balance tuning.
- `art-pipeline`: integrate supplied art/audio.
- `qa`: independent, read-only validation and balance measurement.

Switch primary agents manually. No hooks automatically delegate or advance phases. The existing OpenCode V2 `plugins/unity-harness.ts` keeps session bootstrap and task hints. The plugin's original absolute `@opencode/plugin` import is retained for compatibility with the supplied environment; adjust it if your installation differs.

## Skill directories and Git ignore
Existing `skills/` content is preserved, including official Unity CLI plugin skills that are listed in `.gitignore`. **Do not remove those ignore entries.** The 18 new custom skills are separate and not excluded by the existing ignore patterns.

## QA boundaries
QA may inspect, test, build, and report. It must not modify implementation, art, balance tunables, or acceptance criteria. Planning sets targets, Implementation tunes, QA measures. See `rules/qa-independence.md`.

## Testing
Validate plugin loading with your installed OpenCode V2 runtime; this ZIP was inspected and structurally checked, but Unity Editor and your local OpenCode runtime are not available here.

---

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
