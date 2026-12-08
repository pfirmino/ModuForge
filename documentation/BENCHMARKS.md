# Benchmark protocol and results

Version: 0.1 | 2026-12-08 | Living specification

## Status
Model-led benchmark results are pending.

## Experimental arms
A: local Qwen conventional coding; B: same local models with skills only; C: deterministic modular assembly without AI; D: ModuForge local assembly.

Use identical supported briefs, acceptance tests, starting projects, hardware and comparable permissions. Pin versions, quantization, seeds where supported, context limits and budgets. Include unseen briefs, incompatible modules and missing capabilities. Separate cold/warm model loads. Run at least ten repetitions for initial feasibility if practical; choose larger sample after pilot variance. Report failures, timeouts and human interventions, not just successful runs.

## Model-led run protocol

For AI-assisted arms, give the local agent the task, fixture location, constraints,
and observable acceptance criteria. The agent must discover relevant assets,
choose tools, determine command arguments, and execute the task. Shared harness
skills, documentation, and reusable tools may teach general Unity operations.
Record the harness revision available to the agent at the start of the run.

The operator must never author or provide the task solution, an executable
script prepared for the task, or a sequence of exact commands for the model
to replay. A reusable tool must serve other tasks and expose an operation that
the agent can choose and parameterize. If an intervention supplies the
solution, exclude that attempt from the AI-assisted arm and record the
intervention with the trace. Independent verification may inspect the result
after the agent stops. Keep its implementation outside the agent's inputs.
For Arm C, run the deterministic baseline separately from the same starting
fixture and time it directly.

## Metrics
Cumulative input/output tokens, peak context, wall time including model switches and tests, peak VRAM/RAM, API charges, estimated energy, human effort, module authoring/maintenance effort, discovery recall, build success, critical requirement pass rate, retries and frame-time percentiles. Measure which workflow steps are automated and total elapsed time through acceptance, including human-assisted steps. Record human effort as context, with no reduction target. Report unavailable metrics as null. Compare cost at equivalent quality and amortize library effort across reuse scenarios.

## Proposed targets (revise after baseline)
70% fewer cumulative tokens, 40% less elapsed time, 95% successful builds, 90% overall requirements and 100% critical requirements, zero paid inference, fit within 24 GB VRAM, 60 FPS on defined fixture. Targets not guaranteed. Report sample sizes and uncertainty.

## Run record template
| Field | Value |
|---|---|
| Run ID / date / arm | TBD |
| Brief / fixture hash | TBD |
| Model tags / quantization / versions | TBD |
| Hardware / OS / Unity / OpenCode | TBD |
| Input / output / cumulative tokens | Not measured |
| Peak context / VRAM / RAM | Not measured |
| Time / model load / energy | Not measured |
| Human minutes / interventions | Not measured |
| Tests / build / requirements | Not run |
| FPS / frame-time percentiles | Not measured |
| Stop reason / evidence paths | TBD |

## Results
| Arm | Runs | Tokens | Time | Success | Human effort |
|---|---:|---|---|---|---|
| A | 0 | — | — | — | — |
| B | 0 | — | — | — | — |
| C | 0 | — | — | — | — |
| D | 0 | — | — | — | — |

Publish raw logs with sensitive information removed, scripts, fixture versions and analysis. No fabricated results or retrospective target changes without disclosure.
