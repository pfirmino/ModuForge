# M8.6 controlled experimental validation

## Pilot design

Start with a narrow deterministic assembly task that all four research arms can attempt: locate an existing prefab, instantiate it in a fresh scene at a specified world pose, preserve the prefab link, save and verify. Use the same existing Unity project and source asset for each arm. The scene name changes to isolate trials. The operator creates empty fixtures outside measured execution. The model receives only the task brief and scene path; independent saved-state verification runs after termination.

- A: isolated local Qwen3 baseline agent with conventional Unity CLI access and no ModuForge plugin.
- B: identical local model and native CLI access with the official Unity skill enabled.
- C: direct deterministic reusable assembly operation without inference.
- D: normal ModuForge orchestrator and its installed specialists/tools.

The pilot tests experimental instrumentation and isolation. It does not establish a statistical speedup. Subsequent cases must cover component/reference assembly, gameplay scripting and Play Mode validation, full prototype workflows, missing/incompatible assets, interrupted execution, and fresh repeated trials. Alternate arm order and separate cold/warm runs. Record model versions, host hardware, timing, token availability, permissions, resource measurements, tool failures and human interventions; measure cost at equivalent output quality. Keep developer feedback and unavailable measurements explicit.

The runner `tools/unity_comparative_benchmark.py` creates independent empty scenes in the designated existing project, keeps baseline configs isolated, runs each arm sequentially and applies the same independent saved-state contract. Receipts record actual exit status separately from acceptance. No task solution is provided to an AI arm. Arm C uses the existing general scene operation directly.

## Pilot findings — 2026-12-31

The first two rounds were instrumentation checks and are excluded from the controlled comparison. In round 1 the OpenCode child inherited an incorrect `PWD` from the framework directory, so the three AI arms did not start in the intended context. In round 2 the corrected project context allowed Arm D to pass, but A/B had a permission action named `bash` instead of the supported `shell`. Both baseline profiles were corrected before round 3. The raw failure outcomes remain in their respective evidence directories. Third-party skill content in instrumentation traces has been redacted for publication while retaining its hash and the tool event.

| Arm | Controlled pilot outcome | Execution seconds | Observed tokens | Peak host GPU memory (GiB) |
| --- | --- | ---: | ---: | ---: |
| A | Failed, empty saved scene; OpenCode ended after step start | 18.447 | Unavailable | 10.19 |
| B | Failed, invalid Unity CLI flags; empty saved scene | 222.406 | 39,129 | 10.19 |
| C | Passed all eight saved requirements | 0.147 | 0 | 10.17 |
| D | Passed all eight saved requirements, local assembly specialist | 50.002 | 26,958 specialist tokens, partial | 10.18 |

All four cases used the same existing Unity project, source prefab fingerprint, expected scene content, acceptance checks and local Qwen3 model for the AI arms. No operator intervention occurred between launch and termination. The workstation used a 24 GiB RTX 3090, OpenCode 2.0.24 and Unity 6000.6.3f1. Whole-host and whole-GPU samples were captured at approximately one-second intervals; they include the Editor, resident Ollama model, and other host workloads. Estimated GPU energy from sampled power is supplied separately from unavailable total system energy. The brief, raw OpenCode events, exact saved-state contract, independent verifier output and resource samples are retained. The zero-token deterministic arm still ran with the model resident from the prior arm, so its measured VRAM must not be interpreted as a deterministic dependency. Timing excludes fixture creation and records verification separately.

Arm A produced no completed model step or actionable error, so its token usage and exact underlying cause are unknown. Arm B attempted `-projectPath` and `--projectPath` with the native Unity CLI, receiving unknown-option errors. It was offered the official skill but did not invoke it in this controlled run. Arm D used the existing typed placement workflow and independently saved the specified scene. Its specialist trace is archived separately from outer orchestration usage, which is incomplete in the OpenCode event log. The next increment is to capture direct routing usage and specialist receipts automatically, followed by equivalent wiring and gameplay cases, cold/warm separation, repeated trials and a controlled aggregation. No savings claim is justified from this one placement scenario.

Evidence: [initial instrumentation](benchmarks/m8-comparative-pilot-2026-12-31/summary.json), [working-directory repeat](benchmarks/m8-comparative-pilot-repeat-2026-12-31/summary.json), and [controlled pilot](benchmarks/m8-comparative-pilot-controlled-2026-12-31/summary.json).

### Nested metering repeat

A fresh ModuForge-only run (Pilot04D) passed all eight saved-state checks in 39.833 seconds with 0.164 seconds of independent verification. The direct usage ledger captured 25,596 input/output tokens across title generation, routing, assembly and orchestrator exchanges. The separate specialist event trace reported 10,955 tokens including cache fields and three tool calls. Those events overlap the direct ledger and must not be added to it. The outer OpenCode event stream omitted completion-token fields, but its orchestrator exchange appears in the direct ledger. The route receipt and specialist trace were automatically matched to the target scene, and resource samples recorded approximately 10.18 GiB peak whole-GPU memory. No operator intervention occurred. [Metering repeat](benchmarks/m8-comparative-token-repeat-2026-12-31/summary.json).

All 48 Python regression tests passed, including working-directory propagation and observed-token parsing. The comparative runner is ready for broader scenario development. M8.6 stays open until the remaining comparative evidence and owner review are complete.

## Component attachment and runtime comparison — 2026-12-31 to 2027-01-01

The next scenario reuses `Assets/M85RegressionPlanter.prefab` and the previously generated, existing `Assets/Scripts/M6/M6MixedFollow.cs` fixture in ModuForgeM5Specialists. Each arm starts with separately saved scenes containing a linked `BenchmarkFollower` instance and a stationary `BenchmarkTarget` five units away. A pre-task verifier checks both roots, transforms, source hashes and the absence of the follow component. Every AI arm receives the same attachment and Inspector wiring brief, with only the fixture scene name varying. The independent verifier checks the exact script, unique component, GameObject reference, speed and stopping distance, prefab preservation and saved scene. It then runs actual Play Mode movement and stopping-distance measurement if the saved checks pass. The deterministic arm calls the existing reusable operation directly.

The first deterministic trial passed all 18 saved-state checks and measured speed 1.99999785 units/s with final separation 0.75 units, stationary target and no runtime errors. The first ModuForge trial reached the 300-second deadline after loading scene-composition and finding the source script. It never issued an attachment tool call. The saved contract failed at component presence and runtime validation was skipped. The runner stopped the sequence, and the operator cancelled the specifically identified orphan child processes after the timed-out trial ended. The incomplete token ledger (7,277 reported tokens) excludes the interrupted generation. The exact reason that generation took so long is unresolved; the evidence establishes the missing completion and tool call, not a Unity API error.

The harness now reuses its bounded structured wiring route for a focused attachment-plus-wiring request involving one explicitly named existing C# asset and one scene. It discovers the unique script path, obtains actual scene hierarchy, constrains the local Qwen3 argument selection to those observed values and runs the existing typed Editor action with verification. It does not provide a task-specific script to the model. The runner also terminates the timed-out process tree, including detached children, before any further trial. This corrects a real cleanup defect observed in the first trial.

In the fresh repeat, ModuForge passed all 18 saved checks in 20.602 seconds with 6,975 recorded local-model tokens and independent runtime verification in 7.684 seconds. The actual runtime measured speed 2.0 units/s, minimum/final separation 0.75 units, stationary target, correctly linked reference and no runtime errors. The deterministic repeat passed in 0.113 seconds and runtime verification in 7.587 seconds. The first timeout and corrected repeat are distinct experimental revisions and must remain separate in statistical analysis.

[Initial wiring evidence](benchmarks/m8-comparative-wiring-2026-12-31/summary.json) and [fresh repeat](benchmarks/m8-comparative-wiring-repeat-2027-01-01/summary.json).

The conventional baseline in the corrected wiring round also reached the 300-second timeout without a completed model step or tool call. The independent saved-state contract rejected it, and the runner automatically cancelled its detached OpenCode child server. A subsequent process check confirmed both test PIDs had exited while the Unity Editor remained ready. The skills-only arm is isolated in a separate fresh scene after the timeout; its receipt is recorded under the same scenario.

The prior placement diagnostic launch (Pilot05) was excluded because the OpenCode CLI rejected uppercase `WARN` as a log-level argument before any local inference. The corrected launcher uses lowercase `warn`, separates event output from diagnostics, and records baseline agent profiles. Both baseline profiles now receive generic native CLI command discovery guidance, while only the skills arm can load the specific pinned `unity-cli` skill directly. No exact task commands are supplied to either model. This is a revised baseline instrumentation profile, so results from before and after the changes are labeled separately.

### Completed wiring comparison

| Arm | Saved and runtime acceptance | Execution seconds | Observed tokens |
| --- | --- | ---: | ---: |
| A | Failed; five-minute timeout, no emitted tool use; runtime skipped | 300.126 | Unavailable |
| B | Failed; invalid CLI argument, unnecessary installation attempts denied; runtime skipped | 48.448 | 40,844 including reported cache reads |
| C | Passed 18 saved checks and runtime movement | 0.113 | 0 |
| D | Passed 18 saved checks and runtime movement | 20.602 | 6,975 direct-ledger input/output tokens |

The skills-only baseline loaded the pinned Unity CLI skill, attempted `unity --project-path ... command editor.playmode start --project-path ...` and received an unknown-option error. `unity --version` then confirmed the installed CLI was available (1.0.1). It nevertheless attempted two installation shell commands, which the profile denied, and returned manual installation instructions instead of performing the requested attachment. No installation command ran. Its final scene remained in the verified starting state. Its resource and raw event receipts are recorded in [the skills-only trial](benchmarks/m8-comparative-wiring-skills-2027-01-01/summary.json); skill text is redacted from the publication trace with a hash retained. The original OpenCode JSONL is retained locally in `/tmp`.

The conventional baseline's automatic cancellation was directly verified. Its specific two OpenCode PIDs were absent, GPU activity had returned to idle, and the Unity Editor was ready before the remaining trial. This demonstrates the timeout cleanup correction on a real timeout. The saved-state and runtime checks differentiate failed baseline attempts from successful ModuForge and deterministic assembly. The 51-test Python regression suite passed. M8.6 remains open for broader procedural and programming tasks, model/skill baseline control revisions, repeats and comparative analysis. The two success cases show this particular existing-script operation is feasible; timing and token fields from different instrumentation scopes should not be combined into a statistical savings claim.

Publication copies of OpenCode diagnostic logs omit repetitive INFO/DEBUG/TRACE watcher output and retain warning/error and unstructured CLI diagnostics. Raw hashes and local archive paths are recorded alongside each filtered log.
