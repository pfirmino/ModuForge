# Deterministic 2D Unity + OpenCode harness

This is an **additive update** to the previous full harness. It retains the existing Unity CLI skills, Brief→GDD, third-party catalog (10 records/chunk), other agents, and 65K OpenCode compaction settings.

## Installation

1. Back up `~/.config/opencode/`; merge this archive's global harness into that directory. **Do not overwrite local provider credentials, permissions, or custom settings without reviewing diffs.**
2. Copy `unity-project-overlay/Assets/Editor/Deterministic2D/` into your Unity project's `Assets/Editor/Deterministic2D/`. Unity imports and compiles it; this is a project-local editor extension, not an OpenCode plugin.
3. Copy `unity-project-overlay/.artifacts/assembly/active.example.json` to `<project>/.artifacts/assembly/active.json`, replacing example paths/types with real catalog entries. The sample is illustrative and will fail if its assets do not exist.
4. Run `unity pipeline editors` and ensure Editor is ready and not in Safe Mode. Discover `unity command script eval` support using your installed Unity CLI. Run from a regular shell first; Bubblewrap must expose Unity's runtime endpoints.
5. Execute: `bash ~/.config/opencode/scripts/2d-cli.sh /path/to/project assemble`, then `... validate`. Read `<project>/.artifacts/qa/assembly-report.json`.
6. Run `node ~/.config/opencode/scripts/qa-gate.mjs /path/to/project` to check report structure and PASS status.

## API surface

`Deterministic2D.Entry.Assemble()` / `Validate()` / `Compilation()` are static Editor methods callable through Unity CLI `script eval` on compatible versions. `Assemble()` creates/updates objects and serialized references and saves the scene. `Validate()` is read-only on scene content (opening a scene can change Editor selection/state) and writes compact QA JSON. Only explicitly listed required references are checked; optional nullable fields are not flagged.

**Compilation:** `CompilationStatus.cs` subscribes to Unity compilation events and records errors. A missing report, in-progress compilation, or unobserved compilation produces BLOCKED. To obtain fresh compilation evidence, trigger a recompilation with the supported CLI command or Unity Editor, wait for completion, then validate. Domain reload can interfere with event capture; do not treat stale evidence as fresh. This implementation is a foundation, not a guarantee of comprehensive compiler history.

**Tests:** Existing Unity test runner workflows remain opt-in. `scripts/2d-tests.sh` is only a command-discovery helper, **not** a complete test runner; test CLI syntax differs by installation. Player build and gameplay tests are separate gates, not required for structural assembly PASS.

**Context:** `node scripts/chunk-context.mjs <project-root> <file> .artifacts/chunks/<name> 12000` splits UTF-8 source documents into <=12KB chunks and writes a SHA256 manifest. Read manifest and selected chunks only. For structured catalog, continue using the existing 10-file JSON chunker; never split a JSON record in the middle.

**Scope:** Basic 2D scene composition: prefab instances, GameObjects, components, transforms, and serialized GameObject/component references. Does not automatically solve complex Input Actions, animation graphs, Tilemaps, prefab variants, Addressables, or gameplay correctness; use existing specialized Unity skills and targeted scripts for those. Idempotence applies to named hierarchy paths, not arbitrary user-created duplicates. Back up scenes / use Git before batch changes.

**Security:** The JSON spec is data, not executable code. Restrict edits to project-relative paths and approved scene/prefab assets. No automatic installation, network access, deletion or code execution from catalog metadata.

## Optional automated testing and Player builds

`UNITY_EDITOR_BIN=/path/to/Unity bash scripts/2d-tests.sh /path/to/project editmode` runs the Unity Test Framework in batch mode, writes XML and a compact JSON verdict. Run `playmode` separately if required. Install Unity Test Framework and ensure tests are configured. **Close the interactive Editor first**: Unity generally prevents two Editor processes from opening the same project simultaneously. This is intentionally separate from assembly QA.

`bash scripts/2d-build.sh /path/to/project <arguments supported by unity build --help>` captures CLI Player-build stdout/stderr and exit status. Exit 0 alone produces `REVIEW_REQUIRED`, not PASS: inspect actual build verdict and output artifact. These opt-in gates are not invoked by routine assembly.
