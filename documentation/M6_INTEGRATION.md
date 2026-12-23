# M6 multi-agent integration

Status: in development, 2026-12-23.

## Objective

Coordinate local specialist capabilities from one natural-language brief.
The orchestrator must validate each dependency before the next stage,
preserve scene and asset scope, and provide evidence of the final behavior.
Model capability benchmarks begin with one OpenCode brief. The harness
owns execution and recovery after submission.

## First integrated slice

The initial supported workflow creates a new scene, discovers or generates
a colored 3D prototype, authors an explicitly requested C# follow
component, binds a stationary target and verifies the resulting movement.

| Stage | Responsibility | Evidence gate |
| --- | --- | --- |
| Planning | Qwen3 | Typed scene, object, target, placement, source path and movement parameters; unused output paths |
| Scene | Assembly tools | New saved scene loaded in the selected editor |
| Prototype | Local discovery, Qwen3 and Qwen-VL | Existing asset or generated prefab, rendered review and saved linked scene placement |
| Programming | Qwen3-Coder | Exactly one authorized new C# file, imported into a reloaded live Unity assembly |
| Assembly | Deterministic Unity tools | Target creation and serialized reference assignment using the verified prefab and compiled script |
| Runtime | Deterministic verifier | Distance decreases, reaches the specified stopping range, stays there, and target remains stationary |

The source-only candidate workspace contains no complete Unity project
and launches no second Editor. The actual designated project is available
read-only to the programming specialist. The candidate is published only
after scope checks and compiled in that same live project. If importing
fails, the harness removes its own unchanged candidate and halts dependents.

The controller records the plan, per-stage status, receipts, error, elapsed
time and available token usage in a dedicated evidence directory. It
checks a cumulative boundary budget of 60,000 observed tokens, 1,200 seconds
and seven stages. These initial integration budgets are experimental.
They do not preempt an in-flight specialist. Missing telemetry must be
reported as incomplete. Model transitions unload a different resident
model and record residency before and after each stage; the Ollama service
must also enforce one loaded model. A cross-session execution lock,
complete per-call accounting and hard in-flight budget enforcement remain
later M6 work.

## Next increments

- Generalize the planner to typed dependency graphs for audio, VFX,
  materials, animation and UI and restrict each stage to its declared scope.
- Add durable checkpoints and safe bounded recovery for interrupted workflows.
- Enforce shared token/time/tool budgets and one-model residency across
  concurrent requests.
- Verify one mixed specialist brief from a clean scene and a failure case
  that blocks dependent edits, including a repeat run.
- Obtain owner acceptance after the full M6 integration evidence is recorded.

All fixture scenes use ModuForgeM5Specialists until the project owner
explicitly designates another Unity project.

## First test results

The first routing attempt failed to recognize “moves the dog toward” and
fell back to the legacy classifier, which reported a plan without saved
artifacts. The legacy source guard briefly created a temporary staging
directory and removed it; no second Editor or persistent test project
was opened. The routing pattern was corrected before the next launch.

The second launch passed planning, new scene creation, prototype
generation and visual review, source generation and actual live
compilation, and target assembly and wiring. Its runtime stage timed out
on the background ticking command. It retained the verified artifacts.
The updated controller unloads the coder before deterministic assembly,
and supports a read-only replay that validates existing saved references.
The first replay request was blocked by a quoted-request prefix mismatch
before mutation. The corrected replay passed with measured speed
2.000001 m/s and final distance 0.749559 m. The scene, prefab, and script
hashes were unchanged. These are two runs, not a single uninterrupted
build and verification.

See [first integration evidence](benchmarks/m6-first-workflow-2026-12-23/).

The fresh-destination repeat discovered and visually verified the same
existing prefab, created its new scene and reached Qwen3-Coder. The 600 s
child deadline expired after the agent wrote and read back its candidate,
while the agent continued tool use. The source was withheld and no dependent
assembly or Play Mode run occurred. The prior scene, script and prefab
remained unchanged. The harness now gives the coder up to 900 s (bounded
by remaining workflow time with a 180 s reserve for compilation and later
stages), preserves failed candidate source in temporary diagnostic evidence
and records stage elapsed time. That deadline change was exercised in a fresh uninterrupted repeat. The
programmer and live compilation passed, but the runtime probe rejected
the generated movement because the component snapped to the target when
within the stopping threshold. No operator edits were made.

Observed usage: build 34,448 tokens over 675.72 s, replay 388 tokens over
17.402 s, blocked repeat 21,813 tokens over 669.481 s. These count the
available router and child-provider usage records; outer reporting,
in-flight interrupted requests and unreported overhead are excluded.
Large coder cold loads repeated after a server startup timeout.

## Deadline-correction repeat

The fresh repeat used M6FollowDemoRepeat2.unity and
M6FollowTargetRepeat2.cs. All stages through assembly passed in one
OpenCode launch, including reuse of the existing prefab, visual review,
new script publication, live compilation and verified Inspector wiring.
The final verifier measured 2.00000024 m/s but a final distance of 0 m,
instead of 0.75 m. The generated component assigns the target position
when it reaches the stopping threshold. It therefore fails behavior
acceptance even though compilation is clean. The controller correctly
reports failure and restores Edit Mode. The original scene, partial
repeat, original script and shared prefab hashes are unchanged.

The 383.162 s run recorded 46,694 observed tokens. The programmer
stage completed in 253.693 s. The deadline issue did not recur, but
the new programming defect remains to be handled through a bounded
workflow recovery.

## Stopping-distance correction

The programmer guidance now describes distance invariants, independent
units, bounded movement and a single completion read. A behavioral
failure with a verified target reference, stationary target and no
runtime errors can trigger one local programmer correction within the
same fresh workflow. The harness supplies measured runtime evidence,
stages the existing source, preserves its metadata and checks live
compilation, saved references and runtime behavior again. Replay stays
read-only. The experimental cumulative budget is 1,800 seconds,
100,000 observed tokens and eight stages, including one possible repair
and retest. The runtime acceptance thresholds remain unchanged.

| Attempt | Result | Elapsed (s) | Observed tokens |
|---|---|---:|---:|
| Repeat3 | Budget exhausted after successful compilation and repeated reads | 594.822 | 111,639 |
| Repeat4 | Saved-reference gate blocked by unrelated dirty loaded scene | 601.014 | 38,958 |
| Repeat4 replay | Passed; exactly 0.75 m separation | 20.326 | 396 |
| Repeat5 | External-directory search denied in isolated programmer workspace | 245.394 | 24,434 |
| Repeat6 | All six stages passed in one uninterrupted launch | 279.657 | 28,761 |

The saved verifier now checks the loaded target scene directly, while
preserving the dirty-scene guard when opening a different scene. The
source-only programmer receives an explicit relative-path boundary
after asset discovery and prototype reuse have completed.

Repeat6 used the existing M5 specialist project and fresh scene/script
paths. Local Qwen3, Qwen-VL and Qwen3-Coder completed planning,
prototype reuse and review, source production, compilation, assembly,
reference verification and Play Mode. Measured speed was 1.99999988 m/s
and final separation 0.745094061 m, within the original runtime tolerance,
with no errors and a successful Edit Mode restore. No operator
intervention occurred after submission. The automatic programming repair
branch was unnecessary in this passing run and remains unverified by a
live recovery test.
