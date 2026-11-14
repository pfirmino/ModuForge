# Flat delegation patch (2026-11-14)

Full harness based on `opencode_harness_workspace_safe.zip`. Changes:

- Orchestrator: strict preflight and serial PLAN -> IMPLEMENT -> TEST -> QA; only primary agent can call Task.
- All bundled worker agent definitions: explicit leaf-only/no nested delegation. Implementation, planning, QA and art pipeline are `mode: subagent` rather than `mode: all`.
- Preserve Qwen3 planner and Qwen3-Coder assembler model frontmatter.
- Include updated `id`/`setup` plugin versions; workspace guard avoids crashing if `directory` is undefined and returns BLOCKED instead.

## Install

Back up `~/.config/opencode` first. Merge the `agents/` and `plugins/` files into `~/.config/opencode/` (and any other harness components you want to update). Do not replace your current working workspace guard blindly: the `setup` API in your installed OpenCode may require an alternate way to access the current workspace. Validate `unity_workspace` independently before using orchestrator.

Start a **new** OpenCode session from your Unity project root, call `unity_workspace`, then select `unity-orchestrator`. Never copy sample `~/UnityProjects/MyGame` paths from the unity-cli skill.

This is a configuration/instruction fix, not a runtime-tested gameplay implementation. Subagent depth and agent compliance still depend on the installed OpenCode runtime.
