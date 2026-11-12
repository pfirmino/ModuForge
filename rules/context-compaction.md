---
description: Context compaction, project-local continuity, and strict 65K token budget for OpenCode/Ollama.
---

# Context compaction and recovery (65,536 tokens)

- OpenCode native `compaction.auto` and `compaction.prune` are enabled; `compaction.reserved: 16000` reserves room for output/compaction. Treat this as an approximate safety margin, not a precise 75% trigger.
- Do not implement a token-count polling plugin or automatically start another agent. Native compaction handles history when supported by the installed OpenCode version and model usage metadata.
- When a milestone changes, before a manual `/compact`, or when a long stage is about to pause, update **only the current Unity project's** `.artifacts/SESSION_STATE.md` using `docs/templates/SESSION_STATE_TEMPLATE.md` as a guide. Only agents permitted to write artifacts may update it; QA may write a separate report/handoff instead if its boundary forbids edits.
- Preserve concise verified facts: current agent, milestone/requirement IDs, objective, modified files/scenes, selected reuse paths, Unity Editor state, actual tests/results, blockers, and exact next action. Never store secrets, full logs, entire source files or the full catalog.
- After compaction or a new session, read SESSION_STATE.md, the active milestone from implementation-plan.json, and only needed catalog chunks. Reverify Editor state, changed paths, and stale hashes; summaries are not evidence of a passing test.
- Prefer 1 chunk (10 records) at a time. Never concatenate all chunks or all C# source into a single prompt. Persist analysis/reuse decisions after each chunk. Use CLI utilities for path counts, JSON validation and filtering, returning compact counts and errors only.
- Limit logs and search output (`rg -n ... | head -n 60` only where truncation is acceptable); write full diagnostic output to project-local .artifacts and report its path. Do not truncate required inventory or validation data.
- Load only skills needed for the current action. Avoid rereading global rules, repeated bootstraps, unchanged skill files, or the entire GDD on each tool call.
- If the context is close to capacity, stop expanding inputs, save a handoff, invoke OpenCode's native `/compact` manually if needed, then resume from the saved artifact paths.
- If native auto-compaction fails with a local model/provider, report the exact error; do not pretend the model retained lost context.
