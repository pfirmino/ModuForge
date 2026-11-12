---
name: unity-project-inspector
description: Mandatory deterministic third-party inventory in 10-file JSON chunks, resumable C# analysis and Unity project inspection.
---

# Unity Project Inspector — chunked catalog v2

## Boundaries
Run from the Unity project root (`Assets/`, `Packages/manifest.json`). Read the **complete** `.artifacts/THIRD_PARTY_PACKAGES.md` from disk; injected plugin excerpts may be truncated. Only inspect listed third-party directories. Do not modify third-party source, Unity scenes, prefabs, assets, settings, or `.meta` files. Allowed writes: `.artifacts/third-party-catalog/**` and `.artifacts/project_state.json`. Never execute `require('fs')` inside a generic JavaScript evaluator; use OpenCode tools or approved Bash/Python.

## Stage A — deterministic inventory (MANDATORY)
Run the harness utility from the Unity project root (adjust path to the installed global harness):

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py inventory --project-root .
python3 ~/.config/opencode/scripts/third_party_catalog.py validate --project-root .
```

The stdlib-only utility reads the full package list, checks paths, inventories all eligible regular files (including extensionless; excluding `.meta` and generated caches), computes content hashes, and writes:

- `.artifacts/third-party-catalog/manifest.json`: source-list SHA-256, scan coverage, package entries and **every chunk path**.
- `.artifacts/third-party-catalog/packages/package-NNN/chunk-NNNN.json`: **at most 10 file records**, including names, paths, types, hashes, descriptions and analysis statuses.

The utility preserves unchanged analyzed records by content hash and invalidates changed files. Do not manually construct the complete catalog in the LLM context. If the utility is unavailable, report BLOCKED rather than silently reverting to a monolithic catalog. Any listed package/path errors or mismatched file sets block planning.

## Stage B — analyze C# in bounded chunks
Iterate **all** chunk paths in `manifest.json`, one at a time. For each chunk, read only its C# files (at most 10), update their records with concise, verified source descriptions, classes/components, dependencies and evidence; set `analysisStatus=analyzed`. If a file cannot be analyzed, set `analysisStatus=error` with a reason; never invent findings. Non-C# assets may remain `uninspected` with neutral type descriptions. Persist each chunk immediately, keeping its file count and file paths unchanged. Do not load all chunks into context at once. Resuming: read the manifest, inspect only uninspected/changed C# records; never assume a stale description remains valid.

Use `validate` after writing each batch. PASS for C# analysis requires every C# record `analyzed`, zero C# errors, and no stale file hashes. The utility validates inventory consistency; the agent must additionally count and verify C# analysis statuses before claiming completion.

## Stage C — Unity state and reuse evidence
Use verified Unity CLI inspection commands to examine relevant scenes, prefabs, scripts, components, input, dependencies and compile status. Record grounded findings and unknowns in `.artifacts/project_state.json`. A disconnected Editor is BLOCKED for checks that require it; do not claim successful scene inspection.

Inspect likely reusable gameplay code and asset dependencies in their corresponding chunks; do not recommend reuse based solely on filenames. For large packages, keep brief notes per chunk rather than full source dumps. No implementation edits.

## Output and gates
- `manifest.json` with `scanStatus=complete` and all packages accounted for.
- All referenced chunk files parse as JSON and have 1–10 file records, with no missing/extra/duplicate paths.
- All `.cs` records analyzed with factual descriptions or inspection is BLOCKED.
- `.artifacts/project_state.json` with evidence, unknowns and Unity inspection status.
- Run `validate` again before handoff. Report package/file/C# counts, analyzed C# count, blocked paths and the exact manifest location.

The old `.artifacts/third-party-packages.json` is **obsolete**. Do not create it or use it as evidence. The milestone planner must independently traverse the manifest and all chunks.
