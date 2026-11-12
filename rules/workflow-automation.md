# Unity automated milestone cycle (opt-in)

The `unity-orchestrator` primary agent coordinates the existing four worker agents via native OpenCode Task delegation. This is an **agent-managed** loop, not a daemon and not a guaranteed autonomous scheduler. OpenCode session/tool availability and model behavior can interrupt the cycle. Do not claim the TypeScript plugin itself drives agent execution.

- Only activate when user explicitly selects `@unity-orchestrator`.
- Keep QA independent and read-only with respect to gameplay and acceptance criteria.
- Do not edit project milestones to COMPLETE; stop at READY_FOR_APPROVAL.
- Require all six gates: compilation, sceneIntegrity, editModeTests, playModeTests, playerBuild, requirements.
- QA must execute a real Player build and verify exit code, authoritative verdict and artifact. Any missing evidence is BLOCKED.
- Run `node ~/.config/opencode/scripts/validate_milestone_gate.mjs --project-root "$PWD" --milestone-id M1` (replace M1). Gate checks evidence consistency, **not authenticity**; QA independently verifies it and current revision.
- Retry at most 20 cycles per milestone and 3 times per identical failure fingerprint. Stop if no meaningful progress after 3 identical failures. Never silently loop indefinitely.
- Persist `.artifacts/workflow/state.json` after every cycle (milestoneId, iteration, failureCounts, lastQaReport, status, updatedAt); checkpoint `.artifacts/SESSION_STATE.md` for compaction. Persist minimal context only.
- Do not run `git reset --hard`, `git clean`, force pushes or destructive project operations.
- If tools or permissions block work, report BLOCKED and ask for action. Never bypass sandbox restrictions.
