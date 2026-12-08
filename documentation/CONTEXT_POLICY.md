# Context and token policy

Version: 0.1 | 2026-12-08 | Living specification

## Requirements
Context window is a per-request capacity; cumulative tokens are the total processed across requests and agents. Track both. Never use maximum context as a target. Include system prompts, tool definitions/results, history, image tokens and generated reasoning/output where reported.

| Task | Proposed maximum context allocation |
|---|---:|
| Brief/GDD | 8192 |
| Milestone planning | 4096 |
| Discovery/selection | 2048 |
| Assembly configuration | 4096 |
| Visual inspection | 8192 |
| Failure diagnosis | 2048 |
| Authorized module development | 16384 |

These are starting allocations, not verified fit or cumulative budgets. Reserve output capacity; measure tokenizer-specific overhead. If mandatory overhead exceeds allocation, stop or revise policy with approval.

## Context manager
Use fresh task sessions, compact structured handoffs, bounded tool outputs and targeted file ranges. Persist requirement IDs, selected paths, versions, decisions, evidence and next action outside model context. Never transfer full histories. Do not summarize away critical contracts or failures. Avoid automatic compaction loops; record compaction if used.

## Accounting
Capture provider-reported input/output tokens per call, including repeated context; record cached tokens separately if exposed. Track estimated values separately and mark unavailable fields null. Monitor VRAM and model load time. Abort before estimated next call exceeds remaining budget; cancel in-flight work when supported, record any overshoot. No silent truncation.

## Acceptance
Stress-test large package trees, long logs, image input and model switches. Verify bounded outputs, preserved requirements, budget stop and no hidden paid fallback.
