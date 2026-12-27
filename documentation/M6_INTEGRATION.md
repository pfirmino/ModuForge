# M6 multi-agent integration

Status: passed and approved by the project owner on 2026-12-27.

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

## Acceptance status

| Gate | Evidence |
|---|---|
| Sequential specialist handoffs | Two fresh mixed workflows passed all fifteen stages |
| Runtime correction | Existing failed follow component corrected and reverified by the local coder |
| Checkpoints and guarded resume | Live pause/resume preserved asset fingerprints; injected interruption regression passed |
| Shared execution and resource accounting | Cross-session contention rejected before writes; time, measured tokens, tools and stage limits recorded |
| Failure isolation | Invalid plans rejected before scene creation; failed audio verification blocked the HUD and final runtime stages |
| Repeatability | Two independent fresh scenes passed the strengthened stillness gate |
| Owner acceptance | Approved on 2026-12-27 |

The integrated slice supports one follower with a stationary target, extra
primitive roots and one task of each additional specialist type. The typed
planner uses existing capabilities; broader arbitrary gameplay dependency
graphs are future development. All fixture scenes use
ModuForgeM5Specialists until the project owner explicitly designates another
Unity project.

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

## Automatic runtime recovery — 2026-12-27

An explicit repair request may target one existing scene and C# asset.
The first live recovery attempt reproduced a zero-distance failure and
compiled a local coder correction, but failed its retest because the
coder retained a snap-to-target branch. The harness strengthened the
general stopping-radius invariant and required inspection of all
position assignments. The next unattended run reproduced the failure,
corrected the source, recompiled and reverified the saved references
and runtime. Movement was exactly 2 m/s; final and minimum separation
were exactly 0.75 m, with no errors. The total was 54.530 s and 23,900
observed tokens. Automatic runtime correction is verified for this
representative movement failure. See [recovery receipts](benchmarks/m6-recovery-2026-12-27/).


## Mixed specialist coordination and resource controls — 2026-12-27

The first broad combined plan was unreliable with the small local model:
invented IDs, duplicated base roots, invalid colors, wrong asset paths, and
unresolved audio choices caused preflight rejection. The controller now
extracts the explicit scene and source paths deterministically, decomposes
the brief into per-specialist bounded contexts and derives dependency edges
from named scene roots. The planner chooses tasks and discovered assets;
existing assembly, M5 audio, VFX, material, animation and UI Toolkit tools
perform and verify each operation. Unverified dependencies block later
stages.

The first complete planning attempt reached audio after successful material,
shader, particle and animation gates. Its short clip was audible and looped,
but the observation window ended before the verifier's 0.4 s mute check.
The minimum observation window is now 0.65 s. The next attempt passed the
original gates, but source inspection discovered oscillation around the
stopping radius. The original distance-band test did not establish
stationary behavior. The verifier now requires a continuous 0.6 s interval
with positional drift at most 0.02 m. A subsequent unattended correction
of that oscillating script compiled but failed the strengthened retest.
The programmer guidance was tightened to prohibit reversal and hysteresis
in a one-way approach. Two fresh full workflows then passed:

| Metric | Final | Final repeat |
|---|---:|---:|
| Verified stages | 15 | 15 |
| Elapsed seconds | 223.134 | 241.157 |
| Observed tokens | 29,025 | 35,110 |
| Recorded tool calls | Not instrumented in this run | 239 |
| Movement speed (m/s) | 2.00000048 | 1.99999762 |
| Final distance (m) | 0.749223 | 0.748930931 |
| Sustained positional drift (m) | 0.010654 | 0.007983 |
| Runtime errors | 0 | 0 |

The final repeat reused the existing dog prefab, used local visual review,
authored and imported one script, created the three extra props, checked
a material and pulsing shader, emitted 20 particles, verified looping
vertical motion and sound routed through the packaged SFX group, checked
the packaged HUD counter and progress update, then verified saved follower
bindings and actual movement. The HUD displayed 1 / 3 and progress 1/3.
No operator made project changes after a brief was submitted. These runs
used the existing project's configured render pipeline; the M5 URP evidence
remains a separate acceptance result.

### Checkpoints and resource limits

Each integrated run persists its plan, stage receipts, usage and tool
ledgers and scoped asset hashes under the OpenCode state directory.
Atomic checkpoints survive process exit. Explicit pause at a verified
boundary and resume by checkpoint identifier retain completed stages and
cumulative budgets. A live pause after saved validation and separate
resume passed with unchanged asset fingerprints, 465 observed tokens,
32 recorded tool calls and 13.058 s cumulative active time. A regression
test injected an interruption in a read-only stage and verified continuation
without replanning. Changed assets and interrupted mutations of uncertain
completion are rejected to avoid duplicating writes.

A host-wide filesystem lock serializes routed workflows; actual competing
OpenCode input was rejected before creating its requested scene or C# file.
The existing Ollama service has OLLAMA_MAX_LOADED_MODELS=1 and
OLLAMA_KEEP_ALIVE=5m. The repeat receipts show at most one resident model at
stage boundaries. The experimental mixed workflow limits are 1,800 s,
100,000 observed tokens, 500 recorded tool calls and 20 stages; ordinary
follow workflows use 200 tools and eight stages. The programmer child is
monitored during execution, direct requests use remaining deadlines,
and mandatory Editor restoration is allowed after a limit is reached.
Exact provider-wide billing-equivalent token limits remain unavailable:
accounting is based on returned usage records and an active model response
can contribute tokens before its usage is reported. Other applications
that call Ollama or Unity directly are outside the routed workflow lock.
The project owner approved M6 on 2026-12-27 at the documented
representative scope. [Benchmark receipts](benchmarks/m6-recovery-2026-12-27/).
