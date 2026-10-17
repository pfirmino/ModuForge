# Unity Autonomous Development Harness (starter)

This is a bounded, inspectable starter—not a guarantee of fully autonomous Unity operation. It uses OpenCode for planning/coding and delegates Unity actions to your already-working `unity-cli` integration. Exact test/build commands are intentionally left unconfigured because `unity-cli` command names differ by installation.

## Files and placement

Copy these into the **Unity project root** (the folder containing `Assets/`, `Packages/`, and `ProjectSettings/`):
- `AGENTS.md`
- `.opencode/skills/*/SKILL.md`
- `tools/`
- create `BRIEF.md`

If you use a separate OpenCode global configuration, keep these files in the project root anyway so the agent instructions travel with the repo. OpenCode discovers project skills under `.opencode/skills/<skill-name>/SKILL.md`.

## Setup

1. Back up/commit your current work; inspect `git status`.
2. Copy the files into the Unity project root. Do not place them under `Assets/`.
3. Create `BRIEF.md` with gameplay requirements, controls, visual constraints, target platform, and acceptance criteria.
4. Copy `tools/harness_config.example.json` to `tools/harness_config.json`.
5. Edit `project_root` (usually `"."`), `brief_file`, and `opencode_command` to match your installed OpenCode CLI.
6. From the project root, run:
   ```bash
   python3 tools/smoke_test.py
   python3 tools/unity_harness.py --dry-run
   ```
7. Verify the OpenCode CLI invocation manually before a real run:
   ```bash
   opencode --help
   opencode run --help
   ```
   The sample uses `["opencode", "run", "--format", "json"]`; if your version uses a different invocation, update `opencode_command`. The harness appends `-- <prompt>`; test that exact syntax on a disposable branch first.
8. Discover the installed Unity CLI's real test/build commands:
   ```bash
   unity-cli --help
   ```
   Use its help output to configure `unity_test_command` and `unity_build_command` as JSON arrays. Leave them empty until verified. If using Unity's batchmode directly, check Editor path, license, installed build module, and project version first.
9. Run on a **disposable branch or copy** first:
   ```bash
   python3 tools/unity_harness.py --iterations 2
   ```
   Inspect `artifacts/runs/` and `artifacts/harness-status.json`. Increase to 5 only after the small test works.

## Configuration example

Commands must be arrays, e.g. `["python3", "some_check.py"]`. Do not put shell pipes or `&&` inside an array unless you explicitly call a shell (not recommended).

- `unity_test_command`: exact, tested test invocation. Empty means skipped.
- `unity_build_command`: exact, tested build invocation. Empty means skipped.
- `build_artifact`: expected output path; if set, the harness checks it exists after a successful build.
- `max_iterations`: bounded to at most 10 by the script.
- `timeout_seconds`: per command timeout.

## Important limitations

- This loop is intentionally conservative: it does not assume an undocumented Unity CLI syntax and does not parse arbitrary model text as a trusted success signal.
- The current sample `opencode_command` may need adjustment to your installed OpenCode version. Do not assume `opencode run -- <prompt>` is accepted without checking.
- OpenCode can use its connected Unity tools during the agent run, but the Python wrapper cannot independently prove what happened inside the Editor unless configured checks/logs provide evidence.
- For stronger completion gating, add project-specific tests and require test/build commands to pass. The starter only sees configured commands and `artifacts/task-status.json`.
- Always run first on a copy/branch. Model-driven code changes can break scenes, prefabs, or project settings.
