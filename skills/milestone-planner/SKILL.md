---
name: milestone-planner
description: Sequentially review every 10-file third-party catalog chunk against the GDD and persist exact reuse selections in implementation milestones.
---

# Milestone Planner — exhaustive chunk review, bounded context

## Preconditions (fail closed)
Read `.artifacts/GDD.md`, `.artifacts/requirements.json`, `.artifacts/project_state.json` and `.artifacts/third-party-catalog/manifest.json`. Require manifest `schemaVersion=2.0`, `chunkSize=10`, `scanStatus=complete`, all packages/chunks present and source list unchanged. Run:

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py validate --project-root .
python3 ~/.config/opencode/scripts/third_party_catalog.py review-init --project-root .
```

`review-init` creates/preserves `.artifacts/third-party-catalog/reuse-review.json` with one review entry **per file** in every chunk. It preserves previous decisions only for unchanged file hashes. It does not mark pending entries reviewed.

## Required sequential loop — EVERY chunk
Read manifest chunk paths in package/order sequence. **Do not skip any chunk**, including chunks containing only images, animations or prefabs. For each chunk:

1. Load **only that chunk** (max 10 records), the concise GDD/requirement index and relevant source/project evidence; never load all chunks into model context.
2. Evaluate each file against the GDD. Inspect contents/Unity metadata where needed. Decide `selected`, `rejected` or `deferred`, with a short factual reason. `deferred` is allowed for genuinely irrelevant or uninspectable files, but not to bypass evaluating a likely required component.
3. For every `selected` file, record exact `path`, `sha256`, `requirementIds`, `intendedUse`, verified `evidence`, `dependencies` and `integrationNotes`. A name alone is not evidence. Include prefab, animation, texture, audio and script candidates, not just `.cs`.
4. Persist the 10-file decisions to the matching entry in `reuse-review.json`, set chunk `status=reviewed` **only after all file decisions are recorded**, and move on. Keep summaries short; do not paste complete source into the session.
5. Maintain a compact running selection summary outside the model context; preserve decisions on disk. On interruption resume at the first pending/stale chunk.

Once all chunks have been visited, run:

```bash
python3 ~/.config/opencode/scripts/third_party_catalog.py review-validate --project-root .
```

A failed review gate is `BLOCKED`; do not write/update milestone plans. Never mark chunks reviewed simply to satisfy validation.

## Produce the implementation plan
Only after review validation PASS, create/update:
- `.artifacts/implementation-plan.json` — explicit machine-readable milestone tasks and **selected reuse files**.
- `.artifacts/milestone_state.json` — milestone order, statuses, acceptance criteria and `implementationPlanPath`.
- `.artifacts/handoffs/planning.md` — concise handoff including manifest/review paths, validation results and selected reuse summary.

Each milestone in `implementation-plan.json` MUST include:
- `id`, `title`, `requirementIds`, `dependsOn`, `sceneTargets`, `prefabTargets`, `tasks`, `acceptanceCriteria` and `tests`.
- `reuseAssets[]`: exact `path`, `sha256`, `type`, `requirementIds`, `intendedUse`, `integrationStrategy` (`reuse|extend|adapt`), `dependencies`, `integrationNotes`, `evidence`, `sourceChunk` and `verificationStatus`.
- `newAssetsNeeded[]` and `blockers[]` when appropriate.

Include relevant assets even if they will be integrated later by Art Pipeline; identify `ownerAgent` (`unity-implementation` or `art-pipeline`) per reuse entry. Use placeholders when final art is unavailable. Record explicit `noSuitableReuseFound` with reasoning for uncovered requirements. Never invent source paths or claim a component is already wired into a scene without Unity evidence.

## Coverage gate
All GDD requirement IDs must map to at least one milestone. Every selected reuse record in the review ledger must appear in at least one milestone's `reuseAssets[]`, or be explicitly excluded with a reason in `unassignedSelections[]` of the implementation plan. Validate this set equality manually or with a deterministic utility. Report BLOCKED for missing chunks, missing review decisions, stale hashes, unassigned selected files, or requirements without milestone coverage. Never claim planning PASS based only on existence of milestone_state.json.

## Final deterministic plan validation
After writing the implementation plan, run `python3 ~/.config/opencode/scripts/third_party_catalog.py plan-validate --project-root .`. It checks chunk review coverage, selected-file assignment, source hashes, and GDD requirement IDs. If it fails, correct the plan; do not report PASS.

## Build and QA acceptance gate for each milestone
Every planned milestone MUST include a target build platform, build artifact expectation, compilation check, scene/prefab integrity checks, required EditMode and PlayMode tests, and explicit acceptance criteria. Add `qaValidationRequired: true` and `requiredGates: ["compilation","sceneIntegrity","editModeTests","playModeTests","playerBuild","requirements"]` to each milestone in `.artifacts/implementation-plan.json` and `.artifacts/milestone_state.json` where compatible with existing schema. Milestone status is not COMPLETE until independent QA produces a current-revision PASS report and the user/authorized workflow approves it. Preserve the chunked third-party reuse pipeline and selected `reuseAssets[]` entries.
