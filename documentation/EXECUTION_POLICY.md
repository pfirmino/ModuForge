# Execution and anti-loop policy

Version: 0.1 | 2026-12-08 | Living specification

## Modes
Assembly Mode is default. Allow read-only discovery and approved deterministic assembly/configuration actions. No arbitrary source writes, module edits, new gameplay code or network AI. Enforce at controller/tool boundary, not prompt only. Development Mode requires explicit user approval, isolated workspace and separate budget; test and review new module before reuse.

## State machine
`planned -> discovering -> preflight -> assembling -> validating -> awaiting_user -> accepted`.
Any stage can enter `blocked_missing`, `blocked_incompatible`, `budget_exhausted`, `failed` or `cancelled`. Preserve evidence and checkpoint. Resume only from explicit user decision or approved bounded recovery. Do not automatically regenerate GDD or restart milestone.

## Proposed initial limits per assembly milestone
```json
{"max_total_tokens":12000,"max_retries":2,"max_tool_calls":40,"timeout_seconds":600,"max_search_refinements":3,"allow_new_code":false,"stop_on_repeated_error":true}
```
Tune with M1 data; budgets are cumulative across agents. Compilation/build may need separate explicit time allowance, not silent extension. Count retries after initial attempt. Stop earlier if normalized error signature repeats without changed relevant state or measurable progress. No recursive agent delegation.

## Recovery
One targeted correction at a time, based on evidence; only configuration or approved assembly changes in Assembly Mode. Re-run affected checks only. If no supported fix, stop and present options: substitute module, reduce scope, authorize development, or manual intervention. Roll back failed mutations to checkpoint without discarding unrelated user work.

## Security and evidence
Allowlist commands/paths, validate typed inputs, restrict network and writes, avoid arbitrary shell execution in assembly. Use local-only inference endpoints; verify no cloud fallback. Log timestamps, model, token counts, tool results, state transitions and user approvals. Success requires validation evidence and human milestone acceptance.
