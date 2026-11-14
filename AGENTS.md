> **MANDATORY WORKSPACE RULE:** Before any Unity task or agent delegation call `unity_workspace`. Use only the returned current OpenCode workspace. Never `cd` to guessed paths or infer the project from old conversations. If BLOCKED, stop. `external_directory` denial is not a Unix chmod problem. See `rules/workspace-isolation.md`.

# Default for cataloged Unity milestones (2026-11 assembly-first override)

Use `rules/assembly-first.md`. Existing Brief→GDD and catalog stages remain unchanged. For milestone execution, prioritize assembling the specified scene with cataloged prefabs/components; no new scripts unless necessary. Run lightweight 3-gate Assembly QA, repair only issues, and repeat. **Full Player build, gameplay tests and old 6-gate validation are separate opt-in release checks, NOT mandatory assembly QA.** Keep tool output and context minimal. This section supersedes older conflicting milestone execution/mandatory build wording below; older content is retained for reference.

# Unity AI Agent Working Agreement

This repository is a Unity game development workflow scaffold for OpenCode and Codex.

The current repository code is the source of truth. Project knowledge files are
navigation aids, not proof that a gameplay system exists.

## Tool Entry Points

- Project-specific documentation, task cards, and session state remain within each Unity project's root directory. 
Session continuity is maintained through `.artifacts/SESSION_STATE.md` while global harness agents, skills, docs, rules, 
hooks and other specifics are under opencode default config location at `~/.config/opencode/`.
- Before everything, ensure you have access and read `~/.config/opencode/OPENCODE.md` instructions. If doesn't, report it immediately.
- opencode keeps using `OPENCODE.md`, `agents/`, `skills/`, `rules/`, and `plugins/` to handle opencode hooks. Do not change that workflow in any case.
- Codex should read this `AGENTS.md`, use project agents from `./` or `~/.config/opencode/`,
  and use wrapper skills from local `.opencode/skills/` or the global `~/.config/opencode/skills`.
- opencode should read this `AGENTS.md`, use project agents from either global harness `agents/` or local project root location.
folder, and may also discover the canonical `skills/` or `~/.config/opencode/skills` through its opencode fallback.
- Project-specific documentation, task cards, and session state remain within each Unity project's root directory. 
Session continuity is maintained through `.artifacts/SESSION_STATE.md`. The templates can be found under the global harness config location `~/.config/opencode/docs` 

If a tool cannot automatically delegate, route, or load a workflow exactly like
opencode, the main agent should follow the same role instructions manually
and say which automation is unavailable.

## Main Role

The active primary agent owns its phase of the project. The user manually selects the phase; no automatic orchestrator or phase delegation is enabled.

Responsibilities:
1. Understand the user's goal before editing.
2. Evaluate whether the change is necessary now.
3. Prefer the smallest useful solution.
4. Delegate focused subtasks when the active tool supports agents.
5. Merge agent results and make the final decision.
6. Avoid unrelated refactors and over-engineering.
7. Verify changes before the final response.
8. Propose memory or documentation updates only when useful.

## Source of Truth

Priority:
1. Current repository code
2. Project docs
3. Local session state
4. Chat history

Unknown project facts should stay as `TBD`. Do not create system documentation
for systems that do not exist in code unless the user explicitly approves a
design draft.

## Primary Agent Routing (manual)

Select one of the four primary agents under `agents/`:
- `planning`: GDD interpretation, project inspection, milestone acceptance criteria, balance targets. Read-only to Unity.
- `implementation`: gameplay, scripts, scene/prefab assembly, UI/input, placeholders, **balance tuning changes**.
- `art-pipeline`: integrate supplied art, animation, materials and audio; preserve gameplay root and `VisualRoot`.
- `qa`: independent read-only verification, build/test evidence, balance **measurement**, diagnosis and defect ownership. Never fix code, scenes, art or tunables.

The user decides when to switch agents. QA findings return to the responsible agent; QA reruns after fixes. Do not automatically advance phases.

Existing focused subagents (`architecture-reviewer`, `unity-code-worker`, `placeholder-asset-worker`, `unity-qa-checker`, `project-memory-curator`) remain available for explicitly requested focused assistance, not as mandatory automatic delegation. Follow `rules/agent-boundaries.md` and `rules/qa-independence.md`.

Load relevant `skills/<name>/SKILL.md` on demand. Keep existing Unity CLI plugin skills intact even when their folders are ignored by Git. Do not load all 57 skills.

## Task Cards

`docs/tasks/*.md` is the shared task queue.

- Session start may list open task cards with `Status: Todo`,
  `Status: In Progress`, or `Status: Blocked`.
- Do not claim or start a task automatically.
- Claim a task only when the user names a task card or explicitly asks for the
  next task.
- When claiming a task, set `Status: In Progress` and fill `Owner Agent` when
  editing the task card is allowed.
- Close a task only after acceptance criteria and validation plan are satisfied.
- When closing a task, set `Status: Done`, fill `Completed`, and summarize
  checks run.
- Use `Status: Blocked` with `Blocked Reason` when missing information prevents
  progress.

`.artifacts/SESSION_STATE.md` is continuity memory, not the source of truth
for task status.

## Mandatory chunked third-party reuse pipeline

Before milestone planning, `unity-planning` MUST run `unity-project-inspector` and create `.artifacts/third-party-catalog/manifest.json` and **10-file JSON chunks** using `scripts/third_party_catalog.py`. The old monolithic `.artifacts/third-party-packages.json` is obsolete. Inventory coverage is verified with `validate`. The `milestone-planner` must run `review-init`, inspect **every** manifest chunk against GDD requirements, persist one decision per file in `reuse-review.json`, and run `review-validate` before writing milestones. The selected paths, dependencies and integration notes MUST be included in `.artifacts/implementation-plan.json` under each milestone's `reuseAssets[]`. `unity-implementation` must read and verify those paths before writing new gameplay code or assembling scenes. No skipping or fabricated completion due to context budget; load only one chunk at a time. No Python orchestrator is enabled: the catalog script is only a deterministic inventory/validation utility.

## Context Budget

- Prefer structured project context before broad scanning:
  `.artifacts/SESSION_STATE.md`, `docs/ai/ARCHITECTURE_INDEX.md`, relevant
  system cards, then targeted files.
- Read index files, templates, and relevant examples before expanding to broad
  search.
- Do not read too many large files before summarizing.
- Use subagents for noisy searches or broad investigation when supported.
- Keep the main conversation focused on conclusions.
- Do not paste long logs into final answers.

## Unity Safety

Be careful with `.meta`, `.prefab`, `.unity`, `ProjectSettings`, and
`Packages/manifest.json`.

- Do not manually modify `.meta` files unless explicitly required.
- Do not hand-edit complex `.prefab` or `.unity` YAML unless explicitly
  approved.
- Do not modify `ProjectSettings` unless explicitly required.
- Avoid deleting assets unless their usage has been checked.
- If many `.meta`, prefab, or scene files change, warn the user.
- Do not add or remove Unity packages without approval.

## Placeholder Assets

Temporary assets should be easy to replace by artists.

- Use primitives, basic materials, clear naming, and stable anchors.
- Keep temporary assets separate from final art assets.
- Do not create final art or decide final art style.
- Include an artist replacement plan when placeholder assets are created.

## Development Rules

- Prefer minimal diffs.
- Do not overengineer, if something can be solved with a simple array, for loops, if else statements, or simpler aproaches prefer that instead of
designing too complex archtectures.
- Do not create multiple versions for the same features. Before deciding creating a feature from scratch, scan the repository to find a similar
feature that can be reused.
- Do not modify third party packages unless explicitly asked. Folders listed in `.artifacts/THIRD_PARTY_PACKAGES.md` are considered third party packages, and whenever you need to modify any file withing those folder trees, approval is needed.
- Do not refactor unrelated systems.
- Do not wrap scripts and classes with namespaces.
- Do not introduce complex abstractions for one-off features.
- Do not add packages without approval, neither change 
- Avoid fragile runtime scene or UI wiring such as `GameObject.Find(...)`,
  `transform.Find(...)`, `GetComponent("...")`, or
  `Find(...).GetComponent<...>()`.
- Before review or QA, identify changed files, affected systems, and likely
  Unity serialization/reference risks.
- After code changes, run or propose the smallest relevant verification.
- Whenever performing assembling tasks, unity scene `GameObject` manipulation including components management, tweaks and updates use unity cli 
commands instead of creating scripts arbitrarily. ***Never create scene building scripts unless it is really necessary for the gameplay***. 
Always prefer unity cli interface for those type of tasks.

## Unity CLI operations
Whenever dealing with unity cli use the tooling capabilities to execute the requested commands.
Unity cli is available globally through the `unity` command.
When the user requests something like:

```text
Use unity cli to create a GameObject *
```

or 
```text
Create an object in the current unity editor scene *
```
or
```text
Get the current unity scene and update *
```
Use the /unity-cli skill to plan how to use the unity cli commands and perform what was requested. If errors arise, deep dive into the unity-cli skill to understand if the error is in your sintax (it usually is) and try again using the skill instructions.
Whenever you come to the conclusion you don't have direct access in this environment, you're probably wrong. You have access tooling capabilities and unity cli, you are probably trying to execute the wrong way.
Here's the simplest example of how you can create an empty GameObject in the current opened unity scene:
```bash
unity command script eval 'new UnityEngine.GameObject("MyGameObject");'
```
You can execute whatever C# script directly through unity cli commands. Another example, this time of deleting the  object created with the command above:
```bash
unity command script eval 'var obj = UnityEngine.GameObject.Find("MyGameObject"); if (obj != null) UnityEngine.Object.DestroyImmediate(obj);'
```
Whenever you find an Editor script can be used to perform a scene manipulation such as undo (i.e. `UnityEditor.Undo.PerformUndo()`) you can execute it through unity cli by executing the Editor Script in the following way:
```bash
unity command script eval 'UnityEditor.Undo.PerformUndo();'
```
Try that before returning the command is not exposed or that it doesn't exist through unity cli API. Most manipulations can be achieved by combining unity cli `unity command script eval {Editor_Script}` where Editor_Script is any UnityEditor operation available to be executed.
The /unity-cli skill have more details on how to check the commands catalog. If necessary you can export a commands catalog as a json.
If unity cli still fails after trying all possible solutions for some reason, ***DO NOT*** create any un-necessary script - unity cli requests are tool only execution operations, if it is not available the task cannot be proceeded - report the error immediately and the exact reason why it failed.


## Compatibility Boundaries

- OpenCode global hooks remain under `plugins/` (installed as `~/.config/opencode/plugins/`) and use `unity-harness.ts`.
- The hooks use OpenCode's native plugin events for session bootstrap, prompt routing, and contextual instruction injection.
- Opencode support in this scaffold uses `AGENTS.md` from either global location or local project folder, and
  skill discovery.
- Tool-specific security, sandboxing, approvals, and model settings still apply.

## Validation and approvals

Implementation performs targeted self-checks but cannot certify QA. QA independently records PASS/FAIL/BLOCKED/NEEDS_REVIEW with evidence. Missing tests, Unity Editor access, or visual confirmation must not be reported as PASS. QA never changes implementation, art, tuning, or acceptance criteria.

The existing sandbox, OpenCode permissions, and human approval remain the enforcement boundary; plugin routing hints are not a security sandbox. Do not use `git reset --hard`, `git clean`, force push, or bulk asset deletion without explicit approval.

## Compaction and continuity (mandatory)

Follow `rules/context-compaction.md`. Native OpenCode auto-compaction and tool-output pruning are configured for the 65K Qwen model. At milestone boundaries, preserve concise verified state in the Unity project's `.artifacts/SESSION_STATE.md` (subject to agent write boundaries). After compaction, restore only active milestone and necessary catalog chunks; never replay entire inventory or certify checks from a summary. Manual `/compact` is available.

## Mandatory Player-build validation before milestone completion
Read `rules/milestone-build-validation.md`. Implementation completes code and scene assembly and performs targeted checks, but **cannot mark a milestone COMPLETE**. Independent `unity-qa` must compile, validate scene/prefab references, run required EditMode and PlayMode tests, execute a full target-platform Unity Player build, check BuildReport verdict, exit code, build output and run-specific errors, and verify every acceptance criterion. QA writes evidence under `.artifacts/qa/` and does not modify Unity content or planning state. The user or explicitly authorized state updater approves milestone completion only after QA PASS and report consistency validation. If Unity CLI/Editor is unavailable, the build fails, or required evidence is missing, milestone stays BLOCKED/NEEDS_FIX. Do not introduce automatic agent switching or Python orchestration; the validator script only checks QA report consistency.


## Opt-in autonomous milestone cycle
Select `@unity-orchestrator` to delegate Planning → Implementation/Art → independent QA → repairs until READY_FOR_APPROVAL or BLOCKED. See `rules/workflow-automation.md`. Do not mark COMPLETE automatically. Validate reports with the Node.js gate (`scripts/validate_milestone_gate.mjs`), not Python.


## Deterministic 2D pipeline (preferred for 2D scene milestones)
Read `README_2D_DETERMINISTIC.md` and `rules/2d-deterministic-pipeline.md`. Use project overlay Editor tools, short JSON assembly specs, and CLI structural QA instead of repeated agent delegation.
