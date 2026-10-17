Continue the Unity task using AGENTS.md and the relevant skills.

First inspect the current plan, git diff/status, and latest test/build logs. Do not repeat successful work unnecessarily. Identify the highest-priority unmet acceptance criterion or the most recent concrete failure. Make one focused improvement, run the relevant verification, and update artifacts/implementation-plan.md and artifacts/task-status.json with evidence.

Do not claim success without command evidence. Do not perform destructive operations or install dependencies without approval. If blocked by missing Unity modules, CLI syntax, license, editor state, or unclear requirements, stop and document the exact blocker and next action.

At the end of this iteration, output a concise machine-readable JSON object on its own line:
{"status":"continue","summary":"...","next_action":"..."}
or
{"status":"done","summary":"...","next_action":""}
or
{"status":"blocked","summary":"...","next_action":"..."}
Set status to done only when acceptance criteria are verified, relevant tests pass, configured build passes, and final review is complete. Set blocked when progress requires human intervention. The harness also checks actual command exit codes; this JSON alone does not prove tests passed.


## Skill-Aware Continuation

Before repairing a failure or beginning a new implementation phase:

1. Reassess which installed Unity skills apply.
2. Load the relevant skills using OpenCode's native skill tool, including `unity-cli` for applicable Unity CLI operations.
3. Follow their troubleshooting and validation procedures.
4. Rerun the relevant checks and record the actual results.
5. Never report unverified completion.

