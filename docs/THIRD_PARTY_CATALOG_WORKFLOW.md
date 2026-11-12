# Chunked third-party catalog workflow (v2)

The catalog is no longer a single `.artifacts/third-party-packages.json`. It is stored under `.artifacts/third-party-catalog/`. Each chunk contains **1–10 file records**; full chunks have exactly 10. This preserves context for local 65K-token Qwen models.

## 1. Project-local source list

In the Unity project, create `.artifacts/THIRD_PARTY_PACKAGES.md` with one path per bullet, e.g.:

```markdown
- `Assets/CharacterEditorPackage`
- `Assets/OtherVendorAssets`
```

The catalog utility supports explicit paths beginning `Assets/` or `Packages/`. It does not infer packages from plugin preview text. Symlink directories are not traversed; they are reported as errors. The utility does not modify Unity assets.

## 2. Planning inventory

Run from the Unity project root:

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py inventory --project-root .
python3 ~/.config/opencode/scripts/third_party_catalog.py validate --project-root .
```

The inspector then reads and analyzes C# contents one chunk at a time, persisting descriptions and statuses in each chunk. Run `validate` after changes. `scanStatus=complete` certifies the file-path inventory, not that all C# contents were analyzed; run `analysis-validate` to check every C# analysis status.

## 3. Planner reviews every chunk

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py review-init --project-root .
```

This initializes `.artifacts/third-party-catalog/reuse-review.json`, keyed by every manifest chunk. For each file, set `decision` to `selected`, `rejected` or `deferred`, and add `reason`. Selected files also require `requirementIds`, `intendedUse`, and verified `evidence`; add `dependencies` and `integrationNotes`. After all 10-file chunks have been reviewed:

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py review-validate --project-root .
```

The planner writes `.artifacts/implementation-plan.json`, `.artifacts/milestone_state.json`, `.artifacts/handoffs/planning.md`. Every selected file must appear in milestone `reuseAssets[]` or `unassignedSelections[]` with a reason. Validate:

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py plan-validate --project-root .
```

## 4. Implementation handoff

`unity-implementation` reads `implementation-plan.json` and each active milestone's `reuseAssets[]`, checks paths and SHA-256 hashes, inspects only relevant `sourceChunk` files, then reuses/wraps components and assembles scenes using verified Unity CLI operations. Art-owned entries go to `art-pipeline`. QA independently validates actual results.

## Resuming and limits

- `inventory` preserves descriptions/analysis for unchanged file hashes, invalidating changed files.
- `review-init` preserves decisions for unchanged file hashes. If the GDD or requirements change, review decisions must be reconsidered; the validator checks their hashes.
- Do not paste all catalog chunks into Qwen's context. Read one at a time, write progress, then move on.
- No Python agent orchestrator or automatic phase switching is introduced.
