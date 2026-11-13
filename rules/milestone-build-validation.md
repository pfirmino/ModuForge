> **Release/extended QA only (opt-in).** This full Player-build gate is NOT required for routine scene assembly milestones. See `rules/assembly-first.md`.

# Mandatory milestone build and QA gate

A milestone MUST NOT become `COMPLETE`/`completed`/`done` until the independent QA gate has a validated PASS for the **same project revision and milestone**. Implementation cannot approve its own work. QA writes only under `.artifacts/qa/`; the user or explicitly authorized state updater changes milestone status after reviewing QA PASS.

## Mandatory checks for every milestone

1. Compilation: wait for import/compilation to finish; verify zero C# compiler errors with run-specific evidence. `unity recompile` if supported; otherwise use verified Unity CLI/editor commands or Editor log with a run timestamp. No Editor connection or incomplete compilation = BLOCKED.
2. Scene and prefab integrity: inspect the actual milestone scene(s) via Unity Editor APIs; required components, serialized references, missing scripts, scene-in-build and prefab links must pass. Unavailable Editor = BLOCKED.
3. Tests: run required EditMode and PlayMode tests; record counts, result files and exact failed tests. If a required test is absent, unrun or unverifiable, BLOCKED (or FAIL when executed and failing).
4. **Full Unity Player build**: run an explicit target-platform build, not only script recompilation. Capture command, target, output path, process exit code, Unity BuildReport verdict (or equivalent authoritative build result), logs, and produced artifact evidence. Require exit 0, successful build report, existing nonempty artifact and zero compilation/build errors for this run. A log grep or exit code alone is insufficient.
5. Requirements: independently verify every acceptance criterion against evidence. Runtime behavior needs PlayMode/smoke evidence; build success alone does not prove gameplay.

QA writes `.artifacts/qa/milestone-<id>-validation.json` conforming to `docs/templates/MILESTONE_VALIDATION_SCHEMA.example.json`, plus raw build/test/scene logs under `.artifacts/qa/milestone-<id>/`. The report includes project revision (git HEAD plus dirty-tree fingerprint or equivalent), timestamp, milestone ID, required gate statuses, evidence paths, and defects.

Run `python3 ~/.config/opencode/scripts/validate_milestone_gate.py --project-root . --milestone-id <id>` before approving completion. The validator checks report shape, all mandatory PASS statuses, build exit code, build verdict, artifact existence and evidence paths. This is a **consistency gate**, not a substitute for actually running Unity or independently checking the evidence.

Failure, missing evidence, stale revision, unknown state or unavailable build support = FAIL/BLOCKED; never PASS. Implementation or Art fixes defects; QA re-runs all affected gates. Never auto-mark milestones complete, auto-switch agents, or bypass manual approval.

## Unity CLI commands

First inspect the installed CLI's `unity build --help`, `unity recompile --help`, `unity logs --help` and `unity pipeline editors`. Command flags vary by version; do not assume unsupported flags. Example, **only if confirmed by `--help`**:

```bash
unity build "$PWD" --target StandaloneLinux64 --output-path "$PWD/Builds/Validation/TubbyNinja" --format json
```

Capture stdout, stderr, exit status and a current-run BuildReport/authoritative verdict. The target must match the milestone's approved platform, not automatically Linux for every project. Building a project with an already-open Editor may require a supported Editor-integrated build path or user-approved batch-mode isolation; do not kill the Editor without approval.
