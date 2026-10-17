Implement the brief in BRIEF.md in this Unity project. Follow AGENTS.md and the unity-brief-planner, unity-docs-research, unity-implementation, unity-test-build, and unity-final-review skills.

Start by inspecting the repository and Unity version. Research official, version-appropriate Unity docs. Write artifacts/implementation-plan.md before implementation. Then implement, test, build if configured, review, and iterate on actual failures. Use the connected Unity CLI integration where suitable; discover its exact syntax rather than guessing. Preserve unrelated user changes. Keep a record of commands and evidence under artifacts/runs/. Do not claim success without verification.

Write/update artifacts/task-status.json with acceptance criteria and evidence. Use JSON status "done" only after all configured checks pass and final review is complete. Finish with a concise summary and a final JSON line:
{"status":"done|continue|blocked","summary":"...","next_action":"..."}


## Required Unity Skill Workflow

Before planning or changing the project:

1. Inspect the available skills exposed through OpenCode's native skill tool.
2. Load `unity-cli` if available before performing Unity CLI or Editor operations.
3. Load the relevant task-specific Unity skills before implementing features.
4. Follow the official skills' prerequisites and workflows.

For every implementation phase, state internally which skill instructions apply, load them, and follow their workflow. Do not merely mention skill names in your response.

Use the Unity CLI for supported Editor interaction, tests, and builds when appropriate. Do not assume that invoking a CLI command succeeded; inspect its exit status and output.

If a required skill cannot be discovered or loaded, do not pretend it was used. Explain the limitation and use the best documented alternative.

### Unity CLI command validation

- Before using an unfamiliar Unity CLI command, inspect its schema with `unity command --query <command> --detail full --format json`.
- For searching C# script assets, use `unity command find_assets --type MonoScript --search_in Assets --format json`.
- Do not use `Script` as the `find_assets` type; the verified type is `MonoScript`.
- Do not use `create_asset` to create `.asmdef` files. That command instantiates Unity objects; create assembly definition files through normal project-file operations instead.
- Before running tests, check discovery with `unity command list_tests --mode editor --format json` and `unity command list_tests --mode playmode --format json`.
- If a command fails because of an invalid parameter or type, inspect the schema and correct the command. Do not repeat the same invalid command.
- After modifying scripts or test configuration, verify Unity compilation and test discovery before treating the task as complete.
