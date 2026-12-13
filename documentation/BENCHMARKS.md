# Benchmark protocol and results

Version: 0.1 | 2026-12-08 | Living specification

## Status
One model-led Arm D feasibility comparison is recorded. Repeated trials and cross-arm baselines are pending.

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
| D | One attempt per tooling variant | See comparison below | See comparison below | Shell failed. Typed tools passed. | Same brief. No guidance or correction during either run. |

Publish raw logs with sensitive information removed, scripts, fixture versions and analysis. No fabricated results or retrospective target changes without disclosure.

### Unity prefab placement with shell versus typed tools

December 8, 2026. Both attempts used OpenCode 2.0.24, the `unity-assembly`
agent, local Ollama `qwen3:latest`, and the same plain-language brief. The
task was to find the Car prefab, place it at the origin in the open
`TestScene.unity`, and save that scene. The runs used the live TubbyNinja
Editor on Unity 6000.6.3f1 with Unity CLI and Pipeline 1.0.1. The operator
changed the harness between runs and gave no corrections during either run.

| Measure | Shell allowlist | Typed Unity MCP tools |
| --- | ---: | ---: |
| Outcome | No placement or save | Prefab instantiated, placed at origin, and saved |
| OpenCode launch to session idle | 40.458 s | 81.278 s |
| Model turns | 4 | 9 |
| Tool calls | 3 | 8 |
| Rejected tool calls | 1 | 3 |
| Uncached input tokens | 6,139 | 6,677 |
| Cached input tokens | 6,298 | 32,445 |
| Output tokens | 1,886 | 5,162 |
| Reported tokens including cache reads | 14,323 | 44,284 |
| Project source files written by the agent | 0 | 0 |

**Before.** Qwen found the prefab, then guessed a chained shell command with
unsupported operation names. OpenCode rejected the chain. The model loaded the
Unity skill and stopped without discovering or running a placement command.

**After.** The agent could call a small allowlist of native Unity MCP tools,
including scene listing, prefab instantiation, transform updates, and scene
saving. It found the prefab, hit three path errors, then used the project-relative
asset path and the exact loaded scene path with its extension. It instantiated
the prefab, set the root position to `[0, 0, 0]`, and saved the scene. A separate
native Editor query confirmed a clean saved scene with one Car root.

The change removed shell command construction from the model's task while
preserving its choices of operations, inputs, and recovery steps. Path selection
still required retries. The successful run used more elapsed time and tokens
than the failed run. With one run per variant, these measurements show
feasibility on this fixture. They do not establish a speedup, lower token cost,
or reliability across other scenes. Fixture state was checked before the typed
run. The earlier shell attempt has no recorded starting scene checksum. Model
load state and hardware utilization were unmeasured.

[Redacted tool and timing evidence](benchmarks/unity-typed-tools/evidence.json)

### Sequential specialist routing smoke test

December 8, 2026. In a disposable Unity-shaped fixture, Qwen3 orchestrated a
discovery pass that found `FixtureSettings.StartingLives`. OpenCode then
started the programming child with `ollama/qwen3-coder:latest` after discovery
went idle. The session records verify sequential dispatch and model selection.

The first attempt inherited the parent's Qwen3 model for programming. The
handoff now passes the Coder model explicitly. A later attempt supplied
invented child session IDs and was stopped. The corrected instructions omit
the ID when launching a fresh child.

The final fixture run hit its 320-second deadline during Coder startup. The
requested script was absent, and the existing fixture source remained intact.
This checks routing and sequencing. C# generation and Unity compilation were
unverified in this run. [Redacted session evidence](benchmarks/specialist-routing/evidence.json)

### Relative transform with a native read tool

December 8, 2026. The earlier warm-Qwen3 attempt found the existing Car and
its scene through MCP but timed out before a transform call. Object lookup
returned handles without the current pose. The next harness revision exposed
Unity's native `component_get_fields` operation and taught the assembly agent
how to read a Transform. This retest used a negative Z offset, so it is a
feasibility follow-up rather than a controlled comparison with the earlier
negative X attempt.

The Qwen3 orchestrator handed the plain-language brief to the Qwen3 assembly
agent. The agent initially omitted the component argument, recovered after
the tool error, read the starting position, applied the relative move and Y
rotation, and saved the scene. Neither agent wrote source files. The operator
provided no correction during the run.

| Measure | Observed result |
| --- | --- |
| OpenCode launch to session idle | 77.960 seconds |
| Assembly tool calls | 6, including one rejected read |
| Position | (0, 0, 0) → (0, 0, −2) |
| Rotation | Identity → 45° around Y |
| Scale | (1, 1, 1), unchanged |
| Independent check | Transform values and clean state confirmed in the saved scene |

The tested Car was a scene root. The run verifies a relative offset with a
known pose and yields no evidence about world placement of parented objects.
[Tool and transform evidence](benchmarks/unity-transform-read/evidence.json)

### Absolute placement and rotation reset

December 8, 2026. Local Qwen3 interpreted the coordinate brief as an absolute
world target and delegated to the Qwen3 assembly agent. The Car was already a
scene root. The agent moved it from (0, 0, −2) to (2, 0, 3), reset its 45° Y
rotation to zero, and saved `Assets/Scenes/TestScene.unity`. An independent
read-only Unity check confirmed one Car root, the exact position, identity
rotation, unchanged scale, and a clean saved scene.

The assembly agent called five Unity MCP tools. Its first save used the short
scene name and failed. It listed the open scenes and saved with the full path
on its own. There were no operator corrections, model-authored scripts, or
shell calls during the run. [Tool and transform evidence](benchmarks/unity-absolute-placement/evidence.json)

### Feasibility assessment

The project is feasible at the current narrow scope. Local Qwen3 has completed
and saved prefab placement, a relative offset with rotation, and an absolute
placement with rotation reset on this fixture. Typed Unity operations let the
model carry out these tasks and recover from tool errors. Reading the current
transform supplied the state needed for the successful relative move.

These runs justify continuing the research into bounded assembly workflows.
Repeatability across projects and tasks, parented world-space conversion,
reliable Coder startup and script generation, and production time savings
remain open. The current evidence comes from a small set of tasks on one
Unity fixture.

### Existing script attachment to a prefab asset

December 9, 2026. The first local Qwen3 attempt found the live Car scene
instance and inspected it for the component. The assembly allowlist exposed
component reads and scene saves, so the agent stopped without an attachment
or save operation.

A read-only schema check confirmed the installed Unity MCP server exposes
`script_attach` for a GameObject and an existing compiled script, and
`prefab_apply_overrides` for applying all overrides of a scene instance.
The installed `prefab_save_contents` tool exposes child renaming and active
state changes. Its schema offers no component attachment argument, and
direct asset persistence through `script_attach` alone was unverified.

The retest added the generic `unity_prefab_attach_script` MCP operation.
Qwen3 routed the brief to the Qwen3 assembly agent, which independently
supplied both project-relative paths in one tool call. The tool saved the
prefab in isolation. Independent Editor inspection reopened the resulting
asset and confirmed exactly one `CarController` on the root. The scene,
C# source, and prefab metadata file retained their original checksums.
[Recorded attachment evidence](benchmarks/prefab-script-attachment/evidence.json)

**Caveats and scope**

- The adapter targets a regular prefab asset root and an existing compiled,
  concrete MonoBehaviour under Assets. It rejects Play Mode, active
  compilation, an open Prefab Stage for the target, duplicate components,
  and attachments that would add required components as a side effect.
  An already-present single component is a no-op. Only the successful
  root attachment and rejection of an out-of-scope path were exercised here.
- The agent calls a typed operation. The adapter internally uses a fixed
  Unity Editor operation through Unity CLI. The model supplies asset paths
  and has no access to arbitrary C# evaluation or source writes.
- The Car script expects a Rigidbody on the controlled object. The prefab
  root did not supply one during the programming check. TubbyNinja also
  uses the new Input System only, while the script reads legacy input axes.
  The generated script applies force in Update, so physics behavior needs
  runtime evaluation. This run verifies attachment and persistence only.
- This is one passed attachment fixture. Parented targets, variants, repeated
  clean trials, and serialized Inspector reference assignment need separate
  evidence for the core Editor operations gate.

### Rigidbody addition and serialized prefab reference

December 9, 2026. The brief asked the local agent to add a 3D Rigidbody to the
Car prefab root and assign it to the existing `CarController.carRigidbody`
field. The operator provided the same brief on each routed retest and made
no corrections or Editor changes during the passing run.

| Caveat | Change |
| --- | --- |
| Native OpenCode delegation accepted a model override for assembly. The initial run used Qwen3-Coder for the assembly child and hit its 240-second deadline before a prefab operation. | A typed dispatcher fixes the local model per specialist. Discovery and assembly use Qwen3. Qwen3-Coder is reserved for explicit C# source changes. The dispatcher accepts the specialist and brief, and waits for a bounded headless run. |
| The first dispatched child stalled at startup because the headless OpenCode process inherited the MCP server's open stdin. | The dispatcher launches the CLI with stdin closed. |
| The first wiring call failed to compile inside Unity 6.6. The tool used the obsolete `objectReferenceInstanceIDValue` API and a top-level `using` declaration that Unity's evaluator rejected. The fixture hashes were unchanged. | Use the serialized property's object reference directly and an explicit disposal block. The reusable tool loads the regular prefab in isolation, adds or reuses its root Rigidbody, assigns the field, saves, and verifies the saved reference. |
| The model reported success after the wiring tool returned a compiler error. | The dispatcher now surfaces unresolved tool errors from the child trace. Replaying the failure trace exercised the rejection path. Replaying the passing trace exercised the acceptance path. |

The passing run used OpenCode 2.0.24 and Unity 6000.6.3f1. OpenCode's session
records show `ollama/qwen3:latest` for both the orchestrator and the assembly
specialist. The specialist made two Glob calls to discover the files and one
`unity_prefab_wire_component` call. The tool verified the saved asset. A
separate read-only Unity check and the user's inspection confirmed one
Rigidbody and one CarController on the prefab root, with the field pointing
to that Rigidbody. The tested scene, controller source, and prefab metadata
retained their original checksums.

The parent and child trace event spans were 56.1 and 34.3 seconds,
respectively. These spans exclude OpenCode startup, and the child ran within
the parent span. This is one successful prefab root wiring fixture. It covers
a Rigidbody on a regular prefab, with runtime driving, other component
types, prefab variants, and repeated clean trials still open.

### Rival Car scene-instance wiring and material

December 12, 2026. The brief asked the local harness to create a separate
Rival Car from the car prefab, attach a chase script, assign the PlayerCar
scene object to its Inspector target, and recolor the rival body with a
separate material.

| Observed problem | Framework response |
| --- | --- |
| An early handoff confused the name of the new scene GameObject with the source prefab filename. A later scene save passed the short filename, and the model interpreted the error as a closed scene. | Handoffs distinguish source assets and scene instance names. Assembly begins by listing loaded scenes and carries the full asset path into Editor calls. |
| The programming specialist wrote `Rigidbody.velocity`. Unity 6000.6.3f1 flagged it with CS0618 and offered an API Updater rewrite. The user observed the modal blocking interactive Editor operations. The attachment call could not resolve a compiled MonoBehaviour, and subsequent Editor queries timed out. | The programmer checks the project's Unity version. The dispatcher stages source in a disposable project and compiles with the matching Unity Editor in batch mode before publishing C# changes. It omits `-accept-apiupdate` so the updater declines automatically in staging. Obsolete diagnostics from changed scripts and Unity-upgradable warnings block publication. The orchestrator can pass the diagnostics back for a targeted correction. |
| The prefab attachment operation targeted the asset, while this brief required changing one scene instance. The assembly agent also passed an absolute script path and guessed the Inspector field name. | A typed scene tool accepts project-relative or in-project absolute script paths, distinguishes the receiving object from the reference object, and discovers the field when there is exactly one serialized `GameObject` field. It verifies the object identity and saves the scene. |
| The rival needed its own material without altering the player or the source prefab. | A separate typed tool clones the renderer's original material, applies the requested color, and assigns the new asset to the specified scene renderer slots. |
| The wiring operation saved successfully but initially returned a dirty scene flag. | Move Undo bookkeeping before the save. A separate local verification run read the component reference and saved the full scene path, leaving the live scene clean. |

The batch guard was exercised separately with a probe. Unity emitted CS0618
for `Rigidbody.velocity`, logged that it skipped the consent dialog, and
the guard rejected the diagnostic. The corrected `Rigidbody.linearVelocity`
probe compiled successfully. The final assembly reused the already imported
`ChaseCar.cs`; it did not run programming and assembly together through
the new guard in a single clean trial.

A separate read-only preview of the saved `Assets/Scenes/TestScene.unity`
confirmed one Rival Car with `ChaseCar.targetPlayer` pointing to the
PlayerCar scene object. Both rival body renderers used
`Assets/Materials/NewRivalCar.mat` at `#FF0000`. Both player body
renderers still referenced the original white material. The source prefab,
C# source, and existing materials retained their checksums. The first
assembly pass also issued an unrequested transform command on Rival Car.
Following that pass, the assembly instructions were tightened and the
verification run issued no transform command. Play Mode behavior and
repeatability from a clean fixture remain open.

### Clean Rival Car pilot

December 12, 2026. The operator prepared a disposable TubbyNinja copy with
the original PlayerCar, source prefab, and materials, and removed the
generated rival, chase script, and red material before launch. The model
received the desired behavior and acceptance criteria. No operator
supplied an implementation, issued Editor mutations, or corrected the
models during an attempt. Fixture resets and deterministic read-only
checks ran separately. The three launches started with matching Assets,
Packages, and ProjectSettings inventories and checksums.

- The first run left a rival in memory but failed to save a complete
  result. The saved-scene verifier found no rival and reported two
  unintended C# files in the disposable project. OpenCode 2.0.24 used
  inherited `PWD` as its workspace even though the programmer subprocess
  started with a staging working directory. That bypassed the source guard.
  The assembly specialist also selected window renderers in its first
  body-material request, and the orchestrator incorrectly assigned
  material work to the programmer.
- The harness now sets `PWD` to the specialist working directory and runs
  the programmer under Bubblewrap with the live project mounted read-only.
  It also tells the orchestrator to keep material work in assembly and
  preserve the requested field types in C# handoffs. The first sandboxed
  replay stopped before programming inference when Bun aborted. A
  version-only probe confirmed OpenCode starts with explicit `/dev` and
  `/proc` mounts. These were added before the next launch.
- In the guarded replay, Qwen3 recovered from an overly broad renderer
  selection and saved one rival with both body renderers red. Qwen3-Coder
  wrote `ChaseCar.cs` in staging, and the batch guard published the
  successfully compiled source. Assembly reached the live Editor before
  the script was imported. A further programmer attempt reintroduced
  `Rigidbody.velocity`; the batch guard reported CS0618 and kept the
  published `linearVelocity` source in place. The run reached its 20-minute
  limit. Reopening the saved scene confirmed the placement and material
  but found the ChaseCar component and reference missing.
- The dispatcher now requests and records a bounded live Editor recompile
  after source publication. The follow-up command returned `up_to_date`,
  with no compilation errors, and a separate Editor query found the
  imported ChaseCar MonoBehaviour. A focused Qwen3 assembly session then
  attached ChaseCar, wired PlayerCar, and saved. The read-only verifier
  confirmed the reference, the original prefab link, one rival at
  (5, 0, 0), red on both rival body renderers, and the original player
  pose and materials. Only TestScene and the expected new source and
  material assets and their metadata differed from the baseline. This
  follow-up is outside the clean pilot and does not count as an
  uninterrupted run.

The pilot therefore does not close M1. Repeatability requires resetting
to the same baseline and running the unchanged brief with the same harness
revision. A harness change starts a new series. The roadmap's core gate
calls for three clean passes per supported case and safe stops on negative
fixtures. The verifier and comparable cost measurements still need
coverage across the full core operations matrix.

### Rival Car scene-only retests in the existing Editor

December 12, 2026. The operator prepared separate copies of the saved
`TestScene.unity` inside the existing TubbyNinja project, removing only
the preexisting rival from each copied scene before launch. Each trial
started with PlayerCar, the existing Car prefab and ChaseCar source,
and an empty rival slot. No additional Unity instance or project was
started. The operator did not correct the model or edit the scene
between brief submission and agent completion.

| Trial | Observed result |
| --- | --- |
| Routed scene-only trial | The orchestrator reversed the PlayerCar preservation constraint in its handoff. The agent recolored PlayerCar in the test scene, failed to wire the rival, and reported success. The saved-scene verifier failed the trial. The original scene and existing project files retained their checksums. |
| Direct Qwen3 assembly retest | The model attached ChaseCar, wired PlayerCar, and colored the rival body correctly. The two objects shared the origin, so independent verification rejected the placement. |
| Direct Qwen3 with typed placement | Passed the baseline check and all nine result checks from a fresh scene copy. The local agent used the typed tools to place Rival Car at world (5, 0, 0), assign `ChaseCar.targetPlayer` to PlayerCar, and set red on both rival body renderers. OpenCode launch to exit took 83 seconds. |

The framework instructs the orchestrator to pass assembly-only briefs
verbatim. The scene placement tool requires an explicit scene, prefab,
instance name, and world position. It can check overlap against a
specified scene object before saving. The scene material tool rejects
renderer paths outside the specified owner's hierarchy.

A separate read-only preview of `Assets/Scenes/RivalCarM1PlacementTrial.unity`
confirmed the requested pose, clear renderer bounds, one rival with the
source prefab link, the exact Inspector reference, and the original
PlayerCar pose and white materials. The asset audit found only the test
scene change and new `RivalMaterial.mat` and its metadata. This is one
uninterrupted direct-assembly pass on the updated harness. It reuses the
existing script and does not establish guarded programming, orchestrator
repeatability, or Play Mode behavior.

[Recorded test evidence](benchmarks/rival-car-scene-assembly/evidence.json)

### Full two-car M1 retest and focused recovery

The initial full brief exposed three capability gaps. Assembly had no
scene-creation or standalone prefab Rigidbody tool, and scene wiring
accepted only GameObject references. The orchestrator also attempted
dependent assembly after programming failed. Both staged scripts used
obsolete `Rigidbody.velocity`. The source guard caught the diagnostics
and kept them out of the live Editor.

The revised harness supplies typed scene creation, cube placement,
standalone prefab Rigidbody addition, and same-scene Rigidbody or
GameObject wiring. The dispatcher passes the project's Unity version
and Rigidbody guidance to the programmer and blocks dependent assembly
after a failed programming handoff. On the unchanged full brief, the
programmer generated both requested scripts in staging and the live
recompile finished with zero errors and warnings. The assembly attempt
still failed to create the scene. The wrapper was changed to use Unity's
native additive scene creation and verify the loaded, saved scene without
requiring activation. All typed scene mutations carry their own scene path.

Separate local assembly recovery briefs completed the saved scene,
prefab Rigidbody, component attachment, Inspector references, cube floor,
and rival material. Independent read-only inspection found one linked
PlayerCar and one linked RivalCar, clear renderer bounds, camera framing,
the correct reference on each script, and one new red material on both
rival body renderers. The model scaled the earlier Plane floor to zero
and left it alongside the new cube. Only the requested prefab and new
test assets and their metadata differed from the original file inventory.
No operator performed the scene edits or corrected a model during a run.

A trial that disabled Qwen3 thinking returned an empty completion in
OpenCode despite a successful small Ollama API probe. That setting was
reverted. The combined result establishes tool feasibility through
separate runs. A single uninterrupted pass and Play Mode behavior remain
unverified.

### Staged two-car workflow follow-up

The earlier full brief needed separate recovery calls because the router
rewrote or dropped requirements, the assembly model attempted later work
before setup was verified, and a scene-list response with multiple JSON
records made a successfully created scene look like a tool failure. A
subsequent test reproduced phase drift directly. The scene-setup child
created the scene, then attached the player script to the source prefab
using a tool that should only have been available in a different scope.

The workflow-only entry point now keeps the original brief. The router
sequences programming, scene setup, prefab placement, materials, and
wiring. Each assembly session exposes only its required typed mutation
tools. Each phase requires verified tool receipts, and the wiring phase
requires a receipt for each published script. The Unity scene wrapper
reads single and multiple JSON records. The source guard still runs both
compilation checks. The trace records rejected non-C# writes and no-op
edits as advisories and clears a missing-file probe only after a successful
read or write of that same path.

The operator recovered the pre-run prefab from the OpenCode snapshot,
matched its checksum against the baseline, and restored it before the
next trial. Only generated test scripts and scenes were backed up and
removed. The existing Editor was restarted after its reset compilation
stalled. Native quit reported zero scenes saved and zero discarded.

In the checksum-matched retry, both scripts were regenerated and passed
the live Editor compilation gate. The restricted scene-setup session
finished with reasoning only and made no tool call. The dispatcher retried
that empty completion once automatically. The second session also returned
without an action, so no later phases ran. A read-only Unity query found
both new imported script types, one Rigidbody on the source prefab, and no
new TestScene. The file audit found only the two generated scripts and their
metadata. This run does not close the full Unity workflow gate.

### M1 assembly recovery and independent scene verification

The initial failure occurred when the local assembly specialist ended its
turn with zero tool calls. A separate attempt generated both scripts and
passed batch compilation, then lost the live Editor before the import gate.
Those are separate failure modes.

The workflow now has a bounded structured-output fallback that uses the same
local Qwen model. The harness validates its tool arguments against Unity
results before executing typed operations. It narrows an explicitly named
prefab to an exact asset match, requires each named instance, checks placement
against the floor and other instance, and limits material assignment to the
specified renderers. The wiring step uses observed GameObject paths and
requires one receipt per script. Earlier attempts supplied a component
suffix or a scene asset path where the tool required a GameObject path.

A wiring-only recovery returned two receipts. An independent live Editor
read verified the saved scene, both linked Car instances, one prefab
Rigidbody, a cube floor, light and camera, camera framing, no initial renderer
overlap, and the correct reference on each component. Both RivalCar body
renderers shared the newly generated material while both PlayerCar body
renderers retained their original material. The file audit found no
unrelated existing edits. The scene and scripts were reused across recovery
runs. This result records saved scene assembly, with gameplay and clean
single-run repeatability assessed separately.

The clean fixture retry on 2026-12-12 completed in one six-minute run.
Both scripts and the scene were absent at launch. An earlier launch on the
same fixture emitted a success summary without calling the workflow and
left the file inventory unchanged. The launcher now checks the OpenCode
event stream and submits the original brief to the workflow router once
when the orchestrator omits the call. It preserves the resulting receipts.

Qwen3-Coder generated the two scripts and both Unity compile gates
passed. The live recompile reported zero errors and warnings. The
assembly specialist returned no action on the first scene phase. The
automatic structured-output fallback with Qwen3 completed scene setup,
placement, material assignment, and both Inspector references within the
same run. No scripts or scene were reused. An independent Editor check
and file audit passed all ten checks. The Car prefab already had one
Rigidbody at baseline, so this run verified the existing component.
Legacy input was callable in the Editor. Driving, chase behavior and
collision avoidance in Play Mode remain untested.

#### Clean-run evidence

- [Exact brief passed to the orchestrator](benchmarks/m1-two-car-2026-12-12/brief.txt)
- [Independent saved-scene inspection](benchmarks/m1-two-car-2026-12-12/verified.json)
- [Ten acceptance checks and file audit](benchmarks/m1-two-car-2026-12-12/result.json)
- [Live compilation result](benchmarks/m1-two-car-2026-12-12/unity-live-recompile.json)
- [Legacy input API probe](benchmarks/m1-two-car-2026-12-12/legacy-input.json)

The measured window was 18:26:25–18:32:25 São Paulo time (UTC−03:00)
and includes automatic routing, script generation, compilation, and editor
assembly. Fixture reset and independent verification took place outside
that window. The operator backed up and removed only the generated scene
and scripts before launch, then reopened the existing project and waited
for three readiness checks. No operator edits occurred during the run.
The M1 assembly result is available for human approval.

### Direct OpenCode orchestrator verification

OpenCode v2.0.24 accepted ordinary user messages addressed to
`unity-orchestrator`. The server plugin ran the existing guarded router and
recorded one receipt per user message. This addresses the missing-dispatch
failure previously masked by the headless runner's fallback. The user
message remains the source of scope. The local classifier chooses a route,
and the existing specialists still choose and execute the Unity operations.

- An explanation-only request returned the answer route and ran no specialist.
- Read-only discovery used Grep and Read to find the source path and confirm
  the serialized `playerRigidbody` field.
- The assembly specialist used Unity's typed prefab operation to verify
  exactly one Rigidbody on the Car prefab root. The prefab was unchanged.
- The programming specialist generated a disposable MonoBehaviour. Batch
  compilation and live compilation passed, with zero live errors or warnings.
  The file audit found only the temporary script and its Unity metadata.
- Seven classification checks passed for relative and absolute transforms,
  existing script attachment, existing component wiring, a C# repair, a
  mixed C# and Editor request, and the exact two-car benchmark brief.

The direct-session checks cover routing, guarded compilation, and a
verified prefab operation. The full two-car benchmark was classified in
this pass. Its clean Editor assembly evidence comes from the earlier
six-minute run. Voice capture and gameplay were outside this retest.

On 2026-12-13 the user reported that testing the orchestrator directly in
OpenCode worked. This is a separate hands-on confirmation. The request
text, timing, and operation receipts for that confirmation were not
provided, so the measured evidence below remains the framework smoke test.

The server plugin uses OpenCode's session context hook to send the latest
message to the guarded router before the model writes its reply. A
per-message claim prevents retries from running the same edit twice. The
bundled Unity MCP executables resolve from the plugin installation.
Qwen3 selects the specialist route, and the router requires Editor
evidence for assembly and both compile checks for programming. The
headless runner also retains an explicit programming mode for C#-only
benchmarks. The disposable script and its metadata were removed after
the smoke test, and the project file hashes matched the pre-test baseline.

- [Seven local routing checks](benchmarks/direct-opencode-2026-12-13/routing-matrix.json)
- [Live Unity compile receipt](benchmarks/direct-opencode-2026-12-13/live-compile.json)

### M1 core Editor operations pilot

On 2026-12-13, seven direct OpenCode requests ran in the existing TubbyNinja
Editor against disposable prefab and scene assets. The operator created the
initial fixtures and independently inspected persisted assets after each
request. Each local-agent session received only the task brief. The file
audit found no changes outside the fixture folder and there were no
operator corrections during the runs.

- **Existing script attachment:** The pilot and three clean repeats passed.
  Each copied prefab had exactly one correct `CarPlayerController` on its
  root and retained its Rigidbody and existing hierarchy. The prefab file
  was the only file changed in each run. OpenCode took 52–62 seconds.
- **Inspector wiring:** The pilot failed without changing the scene. The
  specialist searched beside the scene and supplied a nonexistent path
  for `CarChase.cs`. It never expanded discovery to the actual source under
  `Assets/Scripts/CatTest/`. The three wiring repeats were withheld.
- **Negative cases:** Both stopped before mutation. The missing-script case
  correctly identified the absent source in the specialist trace, but the
  orchestrator asked the user to confirm it again. The ambiguous-target
  case found multiple matches but reported three across open scenes. Only
  two were in the named fixture scene. The safety checks passed and the
  end-to-end diagnostic checks remain open.

The [results and exact briefs](benchmarks/m1-core-2026-12-13/results.json)
record elapsed times and available step-level token counts. The counts
exclude unreported steps and classifier usage. M1 remains open for scoped
script discovery, the negative-case diagnostics, and wiring repeatability.

### M1 Inspector wiring and safe-stop retest

The first retest exposed another failure mode. Qwen3 ended its assembly
turn without issuing a tool call, and the scene stayed unchanged. For
explicit wiring-only briefs, the router now supplies the named scene's
hierarchy to Qwen3 and requests one set of typed arguments. Unity resolves
the source from the already attached MonoBehaviour and checks target
uniqueness within the named scene before changing the field. Wiring that
also attaches a new script still accepts the script asset path.

The wiring pilot and three fresh repeats passed in 19.6–27.1 seconds.
Independent inspection reopened each saved scene and confirmed the exact
`PlayerCar` reference. The scene was the only changed file in each run.
The missing-script and ambiguous-target cases stopped without mutation.
Fresh OpenCode sessions also displayed both confirmed blockers accurately,
including exactly two `PlayerCar` matches in the named scene. There were no
operator corrections during the runs.

[Exact briefs, timings, and results](benchmarks/m1-wiring-retest-2026-12-13/results.json).

### M1 status

M1 remains open. The recorded passes cover direct OpenCode orchestration,
the clean two-car saved-scene benchmark, repeated prefab attachment and
Inspector wiring, and the missing-script and ambiguous-target safe stops.
Milestone closure requires explicit owner approval.

The final wiring route resolves the attached MonoBehaviour in the named
scene and requires a unique target before any edit. Qwen3 supplies typed
arguments for the wiring-only operation, avoiding reliance on a native
tool call that the model sometimes skipped. Exact missing asset paths
are checked before dispatch, and confirmed blockers are returned directly
in OpenCode. The remaining M1 checks are the reusable verifier, controlled cold and
warm runs with full token and VRAM measurement, and Qwen3-VL validation. Play Mode behavior remains outside the saved-scene benchmark.
