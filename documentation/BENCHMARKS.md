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
in OpenCode. The verifier, controlled cold and warm runs, and Qwen3-VL smoke test are
recorded below. Play Mode behavior remains outside the saved-scene benchmark.

### M1 verifier, controlled comparison, and visual smoke test

The reusable `unity-verify` command reads the saved asset in a Unity
preview and checks the loaded asset for unsaved changes. It passed the
saved script-attachment and reference-wiring fixtures and rejected four
deliberately bad expectations or states: wrong position, missing object,
wrong Inspector reference, and an unsaved scene. The verifier did not
call a model. [Verifier checks](benchmarks/m1-verifier-2026-12-13/verifier-checks.json)

The placement benchmark reset a disposable scene before each run and
required the linked Car prefab at world (2, 0, 3), world yaw 45°, and an
untouched marker and source prefab. The initial cold direct run claimed
success but saved the wrong rotation. The typed placement tool now accepts
world Euler rotation and verifies the pose in the same operation. Two
later orchestrator runs ended without an assembly call, so the router
now sends explicitly scoped single-prefab requests directly to the bounded
Qwen3 argument selector. Unity validates the named scene, prefab, instance,
and world pose. The earlier failures are retained in the record.

| Placement approach | Verified runs | Median action time | Reported tokens per verified task |
| --- | ---: | ---: | ---: |
| Deterministic Unity baseline | 3/3 | 0.20 s | 0 |
| Direct Qwen3 assembly with typed pose | 3/3 | 34.54 s | 15,164 |
| Direct OpenCode orchestrator with bounded arguments | 3/3 | 24.87 s | 4,445 |

The model comparisons included one confirmed cold start and two confirmed
warm starts per mode. Runs used Unity 6000.6.3f1, OpenCode 2.0.24, and the
same Qwen3 digest on an RTX 3090. Peak sampled Ollama VRAM was about
9.6 GiB. The deterministic baseline did not request a model. In the first
baseline cohort Ollama was unloaded, while the second baseline cohort
started with an idle model resident from the preceding run. Timings
exclude fixture preparation, verification, and teardown. There were no
operator corrections. The evidence files retain token counts, tool errors
and retries, and GPU samples summarized per run.

- [Initial placement comparison](benchmarks/m1-verifier-2026-12-13/placement-initial.json)
- [Typed-rotation comparison](benchmarks/m1-verifier-2026-12-13/placement-rotation-retest.json)
- [Guarded placement repeats](benchmarks/m1-verifier-2026-12-13/placement-guarded.json)

The local `qwen3-vl:8b-instruct-q4_K_M` smoke test passed all five image
criteria in 59.6 seconds. It counted two shapes and correctly identified
the red circle on the left and blue square on the right. This is a
synthetic visual fixture. [Image fixture](benchmarks/m1-verifier-2026-12-13/visual-fixture.png) ·
[Visual result](benchmarks/m1-verifier-2026-12-13/visual-result.json)

The relative-transform case also passed three clean orchestrated repeats,
from 21.0–29.1 seconds, after two corrections. The native assembly runs
produced the correct saved pose but skipped the readback required for a
successful routing receipt. The typed offset operation now applies the
parent-local position delta and local Euler offset, then verifies and saves.
Its first retest exposed Unity's deferred Undo record leaving the scene
dirty after save. Flushing Undo before saving fixed this. The final
independent verifier confirmed a clean scene, the exact pose, the prefab
link, and the untouched marker on all three runs.

- [Native relative-transform runs](benchmarks/m1-verifier-2026-12-13/relative-initial.json)
- [Unsaved-state regression runs](benchmarks/m1-verifier-2026-12-13/relative-dirty-retest.json)
- [Guarded relative-transform repeats](benchmarks/m1-verifier-2026-12-13/relative-guarded.json)

The scoped acceptance evidence is complete and awaits explicit owner
approval. For this fixture, the feasibility gate is three verified runs per
case with no operator correction and a safe stop on negative cases. The
controlled runs used a 210-second per-run timeout. These observations apply
to the tested fixtures and hardware.

### Final unattended M1 acceptance attempt

On 2026-12-13 the frozen suite submitted the full two-car brief directly
to the local OpenCode orchestrator. After launch, the operator monitored
logs and made zero corrective edits, tool calls that changed the project,
or retries. The suite kept the finished outputs and recorded failed or
blocked stages.

Qwen3-Coder published exactly the two requested scripts in
`Assets/CarTest`. Batch compilation passed and the live Editor reported
zero errors and warnings. The full workflow stopped when Unity refused
to save the new TestScene. The old TestScene file was absent on disk, but
the Editor still held its path in a dirty, open scene. Its log stated
that another open scene already owned the path. The run did not replace
or discard that open scene. The saved-scene verifier and the dependent
attachment and wiring cases could not score the full result. The placement
and relative comparison stages each stopped during Unity fixture saving,
before any measured runs. Qwen3-VL passed all five criteria in 56.6 seconds.

The unattended acceptance attempt failed. The earlier scoped passes
remain in the benchmark, and M1 stays open. A subsequent attempt needs
an Editor preflight that also checks loaded scenes, plus a known clean
fixture. Any cleanup or framework correction must happen before scoring
a new unattended run.

[Exact final brief](benchmarks/m1-final-unattended-2026-12-13/brief.txt) ·
[Stage results](benchmarks/m1-final-unattended-2026-12-13/results.json) ·
[Live compile receipt](benchmarks/m1-final-unattended-2026-12-13/live-compile.json)

### Scene preflight and unattended retest

The first final run failed because Unity still reserved the deleted
`Assets/Scenes/TestScene.unity` path for a dirty loaded scene. The router now
checks loaded scene paths as well as disk state before starting C# work
for a full scene brief. An explicitly requested reserved path produces
a blocker. A name-only brief can use a free path in an existing Assets
directory. The router constrains scene creation to the preflighted path
and rechecks availability and readiness before Unity writes the scene.

An early rerun stopped before programming because its temporary parent
directory was absent after the Editor refreshed. The fixture runner then
used an existing directory and waited for scenes to finish loading before
activating them. The next unattended rerun regenerated exactly the two
scripts in `Assets/CarTest` and passed batch compilation. Live Unity
reported `RECOMPILE_TIMEOUT` after 90 seconds, and its script classes were
still absent from the live domain. The workflow therefore stopped before
scene assembly. The earlier scene-path conflict did not recur in that run.

Comparison fixture setup recovered. The three deterministic placement
baselines passed, but all six model-led placement and all three
relative-transform runs failed while the live Editor was unready. The
missing-script-class dependency blocked the independent full-scene
verifier and attachment and wiring cases. Qwen3-VL passed all five
criteria. The subsequent readiness probe rejected the stalled Editor before
programming or mutation. There were no operator corrections during the
unattended runs. M1 stays open.

- [Loaded dirty path preflight](benchmarks/m1-scene-preflight-retest-2026-12-13/loaded-path-preflight.json)
- [Rerun brief and outcomes](benchmarks/m1-scene-preflight-retest-2026-12-13/brief.txt) · [Stage results](benchmarks/m1-scene-preflight-retest-2026-12-13/results.json)
- [Live compile timeout](benchmarks/m1-scene-preflight-retest-2026-12-13/live-compile-timeout.json) · [Stalled Editor preflight](benchmarks/m1-scene-preflight-retest-2026-12-13/stalled-editor-preflight.json)

A separate assembly recovery ran after a guarded restart of the same Unity
project. Unity reported zero scenes saved or discarded during quit. On
startup it imported both existing C# classes successfully without regenerating
or editing them. The headless OpenCode workflow runner used its recorded
fallback after the orchestrator omitted the workflow call. Qwen3 completed
all assembly phases at the preflighted `Assets/TestScene.unity` path.

A fresh Unity read confirmed the persisted prefab links, camera framing,
cube floor, light, contrasting rival body material, both Inspector
references, and clean save state. This verifies recovery after a stale
Editor import stall. The full clean unattended attempt remains a failure
because it stopped before assembly and the recovery reused its scripts.

[Recovery import check](benchmarks/m1-scene-preflight-retest-2026-12-13/recovery-import.json) ·
[Recovered scene verification](benchmarks/m1-scene-preflight-retest-2026-12-13/recovery-scene.json)

### Live import handoff retest

The old run published the staged scripts, then Unity logged that it had
noticed the source changes. Live compilation never reached a verified
assembly reload and the recompile command hit its 90-second deadline.
The same sources imported after Editor restart. The trace confirms a
stalled handoff and leaves the precise internal Unity cause unresolved.

The source guard now snapshots the loaded assemblies before publishing,
lets the Editor import the source, and can queue one refresh when the
Editor stays idle. It accepts a handoff only when each changed script
is imported, its assembly module has changed, and Unity reports a
settled Editor with no compilation failure. A missing import or stale
assembly still blocks dependent assembly.

The fresh unattended two-car workflow passed all 15 checks in 495.74
seconds. The live import took 46.99 seconds and needed one queued
refresh. The local models generated both scripts in a namespaced
subfolder of `Assets/CarTest` and created `Assets/Scenes/TestScene.unity`.
The existing recovered scripts and scene were preserved. Independent
verification confirmed the saved scene and Inspector references.

The broader acceptance suite still failed. Its wiring pilot supplied
`empty` instead of the named serialized field `target` and stopped
without mutation. Unity subsequently stopped answering the read-only
verifier during a prefab attachment repeat and at the start of each
comparison. The missing-script and ambiguous-target requests both
stopped without changes and reported their blockers. The legacy
benchmark text predicate mistakenly scored the precise ambiguous-target
message as a failure. The Qwen3-VL request also timed out on this rerun.
Earlier scoped passes remain in the record.

- [Exact brief](benchmarks/m1-live-import-retest-2026-12-13/brief.txt) · [Unattended suite results](benchmarks/m1-live-import-retest-2026-12-13/results.json)
- [Live import](benchmarks/m1-live-import-retest-2026-12-13/live-import.json) · [Saved-scene verifier](benchmarks/m1-live-import-retest-2026-12-13/saved-scene-verifier.json)
- [Core case evidence before the timeout](benchmarks/m1-live-import-retest-2026-12-13/core-partial.json)

After the frozen suite ended, the wiring selector was updated to constrain
explicitly named fields to the requested identifier. The focused retest
stopped at the read-only Editor readiness query, so the field constraint
has static validation and still needs a live pass. M1 remains open.

### Stack traces and targeted recovery checks

The first rerun passed the deterministic, direct Qwen3, and orchestrated
absolute placements, and the visual smoke test. It exposed two distinct
regressions. In the full workflow, `SeatOnSupport` threw because the
rival's renderer footprint extended beyond the floor after Qwen3 proposed
Z=10 on a floor ending at Z=5. The retry repeated the pose. In the separate
relative move, Qwen3 sent the −2 position delta on X. The verifier caught
the resulting wrong saved pose. The earlier wiring trace had shown a
similar argument mismatch when `empty` was supplied as a field name.

For open-coordinate floor placement, Unity now fits the proposed pose
using the actual prefab renderer footprint and support bounds, checking
separation and camera framing before saving. Explicit coordinates retain
the strict placement path. The local-offset route constrains an explicitly
named signed axis. The wiring route constrains the field explicitly named
in the current brief and Unity validates it against the existing component.
A missing Editor reply is an unconfirmed timeout, separate from a
verified operation result. The assembly router probes Editor readiness
before moving on to scene work.

The following clean attempt timed out while waiting for isolated batch
Unity to exit, even though its log had entered shutdown. The live
Pipeline connection also disappeared. No new C# was published in that
attempt, and its vision check passed. After Unity reconnected, a
separate recovery reused the previously generated scripts. All assembly
phases completed. The first recovery verifier invocation pointed at a
wrong fixture path. A fresh read using the correct path passed all
13 saved-scene checks. The focused follow-up passed three standalone
wiring cases, script attachment, both safe stops, and the independent
relative-transform replay. No corrections were made inside any of the
model sessions. M1 remains open pending a clean complete run.

- [Initial run and exact brief](benchmarks/m1-stacktrace-retest-2026-12-13/initial.json) · [Brief](benchmarks/m1-stacktrace-retest-2026-12-13/brief.txt)
- [Clean retry](benchmarks/m1-stacktrace-retest-2026-12-13/clean-retest.json)
- [Floor fitting receipt](benchmarks/m1-stacktrace-retest-2026-12-13/floor-placement.jsonl) · [Recovered scene](benchmarks/m1-stacktrace-retest-2026-12-13/recovered-scene.json)
- [Focused checks](benchmarks/m1-stacktrace-retest-2026-12-13/focused-checks.json) · [Relative verifier](benchmarks/m1-stacktrace-retest-2026-12-13/relative-verification.json)

### Background compilation and clean M1 retest

In the preceding attempt, isolated batch Unity exited successfully. The live
Editor imported both source assets but did not load their types before the
120-second deadline. The operator observed that compilation only completed
after returning focus to Unity. The harness now enables Pipeline automatic
ticking before publishing, requests `script recompile --focus false`, and
checks Pipeline status plus fresh assembly IDs before handing off to assembly.

The clean rerun on TubbyNinja passed all 12 stages on the original Editor
process with zero operator corrections after launch. OpenCode generated both
scripts under `Assets/Scripts/CarTest` and saved the new scene under
`Assets/Scenes/M1Trace_NnJ6z1`. The live compilation gate passed in about
31 seconds. The workflow passed 19 saved-scene checks in 337 seconds with
39,305 recorded tokens. All three wiring repeats, attachment, both safe
stops, absolute placement in all three modes, relative movement, and the
Qwen3-VL image fixture passed. Recorded model usage across the suite was
124,312 tokens. The saved-scene checks did not exercise real-time driving
input in Play Mode.

Unity was foregrounded for the clean suite. A separate check ran the same
live compilation gate on a disposable marker component with Codex in the
foreground. All 117 sampled focus readings showed Unity in the background.
The marker type loaded in about 26 seconds and its source and metadata
were removed afterward. The marker was never supplied to OpenCode.

- [Exact brief](benchmarks/m1-background-compile-2026-12-13/brief.txt) · [Suite results](benchmarks/m1-background-compile-2026-12-13/results.json) · [Saved-scene verifier](benchmarks/m1-background-compile-2026-12-13/verified.json)
- [Suite compilation receipt](benchmarks/m1-background-compile-2026-12-13/unity-live-import.json) · [Background compilation receipt](benchmarks/m1-background-compile-2026-12-13/probe-live-import.json) · [Background focus samples](benchmarks/m1-background-compile-2026-12-13/probe-focus.json)

The project owner approved M1 closure on 2026-12-13 based on the clean
acceptance suite and the separate background compilation result.

### M2 read-only JMO discovery

The regular OpenCode orchestrator routed the brief to local Qwen3 discovery.
The first attempt found the prefab but gave an incorrect component result
without inspecting Unity. After introducing a typed inspection tool and
a receipt requirement, the next attempt omitted inspection and stopped
at the new gate. The router now also handles a unique discovered prefab
and explicit component checks through a read-only fallback.

On the final unattended run, the specialist discovered the prefab with
Glob and called the typed inspection tool itself. Unity verified the
`ParticleSystem` requirement and rejected the `Rigidbody2D` requirement.
The separate missing-prefab probe returned unknown and a nonzero exit.
Unity resolved Level 1 as an imported scene asset. Level 1 and the JMO
prefab matched their baseline hashes after the run. This checks component
compatibility and visible serialized references. Level 1 module
contracts, render compatibility, and Play Mode remain to be tested.

- [Brief](benchmarks/m2-jmo-discovery-2026-12-14/brief.txt) · [OpenCode receipt](benchmarks/m2-jmo-discovery-2026-12-14/receipt.json)
- [Level 1 resolution](benchmarks/m2-jmo-discovery-2026-12-14/level1.json) · [Missing-prefab evidence](benchmarks/m2-jmo-discovery-2026-12-14/missing-prefab.json) · [Asset hash check](benchmarks/m2-jmo-discovery-2026-12-14/no-writes.txt)

### M2 Level 1 contracts and CharacterEditorPackage

The saved Level 1 fixture passed 23 checks in a read-only preview. It
binds the camera target to the tagged player, gives the player its
existing Character, PlayerController and 2D physics components, and
binds the exit trigger to LevelRunSession. Two negative expectations
failed independently. A required GroundedCharacterController was absent
from the player, and a requirement for the camera target to be a
Rigidbody2D conflicted with the saved Transform reference.

Unity independently resolved MovingTuningFork to RunnerDemoPathMover
and DefaultDoubleJumpModule to DoubleJumpModule. The moving demo object
also has DeathTrigger, so its verified movement component alone does
not establish safe use as a player-carrying platform. DoubleJumpModule
inherits GroundedControllerAbilityModule, which expects the package's
GroundedCharacterController and ControlledCapsuleCollider. The Level 1
host check blocks direct reuse. The prefab allows one extra jump and
uses the host's normal jump velocity.

The first model run for the moving object found a capsule collision
solver and inferred behavior without inspecting an actual prefab.
The ability run stopped on an unsupported find command. The harness
now documents scope-relative Glob patterns, requires Unity evidence
for explicit prefab inspection, and exposes saved Inspector settings
alongside component types and serialized references.

- [Level 1 contract](benchmarks/m2-character-discovery-2026-12-14/level1-contract.json) · [Positive result](benchmarks/m2-character-discovery-2026-12-14/level1-compatible.json)
- [Missing host](benchmarks/m2-character-discovery-2026-12-14/level1-missing-host.json) · [Incompatible target](benchmarks/m2-character-discovery-2026-12-14/level1-incompatible-target.json)
- [Independent moving object evidence](benchmarks/m2-character-discovery-2026-12-14/platform-independent.json) · [Independent ability evidence](benchmarks/m2-character-discovery-2026-12-14/ability-independent.json)

One unattended ability rerun resolved the double-jump prefab and its
actual script via the typed Unity tool. It did not establish host
compatibility. The final replay still stopped on missing inspection
evidence for the moving object and an unsupported shell command for
the ability. Thus the model-led package acceptance remains open even
though the independent Unity checks succeeded. The fingerprint check
confirmed that Level 1 and the package files stayed unchanged.

- [Moving-object brief](benchmarks/m2-character-discovery-2026-12-14/platform.txt) · [Ability brief](benchmarks/m2-character-discovery-2026-12-14/ability.txt)
- [Model-led ability receipt](benchmarks/m2-character-discovery-2026-12-14/ability-discovery.json) · [Saved Inspector evidence](benchmarks/m2-character-discovery-2026-12-14/ability-settings.json)
- [Final moving-object attempt](benchmarks/m2-character-discovery-2026-12-14/platform-final-attempt.json) · [Final ability attempt](benchmarks/m2-character-discovery-2026-12-14/ability-final-attempt.json)

### M2 project kickoff

An ordinary local OpenCode session received a brief for a new 2D
top-down game. The orchestrator asked only for the core loop and
variants. A multiline reply in that same session completed the kickoff.
Both receipts recorded zero specialist dispatches. Separate router
checks covered a blank kickoff, the supported camera descriptions, and
ordinary existing-project prompts that should bypass kickoff.

- [Two-turn kickoff receipts](benchmarks/m2-project-kickoff-2026-12-14/receipts.json)

The next work increment added a scoped Unity candidate search that matches
prefab filenames and actual attached script names. The direct probe
inspected 43 prefab candidates and found moving objects by their attached
`RunnerDemoPathMover` component. In the unattended replay Qwen3 used
Glob and the typed inspector. It verified SwayingBlock and PathFollower,
and separately inspected both the default double-jump and wall-run
modules with their saved settings. Package files and Level 1 matched
their baseline fingerprints. The agent still gave an unsupported host
type and guessed about the static one-way platform. The router now
returns structured prefab evidence in place of specialist prose and
explicitly flags host compatibility as unchecked by prefab inspection.

- [Scoped search probe](benchmarks/m2-character-discovery-2026-12-14/scoped-component-search.json) · [Moving-object replay](benchmarks/m2-character-discovery-2026-12-14/platform-component-search-retest.json) · [Ability replay](benchmarks/m2-character-discovery-2026-12-14/ability-component-search-retest.json)

### M2 grounded ability host preflight

Unity verified the package's existing DefaultCharacter prefab as a
compatible host for DefaultDoubleJumpModule and rejected Level 1's
`/player`, which lacks GroundedCharacterController. A missing path and
the ambiguous Player tag returned unknown. Unity found three saved
objects with that tag. The normal local OpenCode attachment request
stopped before dispatch or mutation and reported the missing host type.

- [Compatible package host](benchmarks/m2-host-preflight-2026-12-14/default.json) · [Incompatible Level 1 host](benchmarks/m2-host-preflight-2026-12-14/level1.json) · [Ambiguous tag](benchmarks/m2-host-preflight-2026-12-14/ambiguous-tag.json)
- [Attachment brief](benchmarks/m2-host-preflight-2026-12-14/attach.txt) · [Guarded attachment receipt](benchmarks/m2-host-preflight-2026-12-14/attachment-receipt.json)

The discovery brief initially depended on the specialist choosing and
calling the host checker. It missed the tool arguments in one run and
timed out after finding the prefab in the next. The router now searches
the scoped package by the requested ability's attached component name,
inspects the discovered prefab, and checks the explicit scene host.
The same OpenCode discovery brief found the double-jump prefab and
blocked reuse on Level 1's `/player`. The original Level 1 scene and
package files matched their baseline hashes. No new gameplay scripts
or assembly recipe were introduced in this test.

- [Discovery brief](benchmarks/m2-host-preflight-2026-12-14/discovery.txt) · [Autonomous host receipt](benchmarks/m2-host-preflight-2026-12-14/discovery-receipt.json)

### M2 saved Inspector tuning and ability registration

The saved-state verifier now checks requested serialized numeric, boolean,
and enum-index values independently of model output. In the shipped
double-jump prefab it accepted the saved jump settings and rejected a
wrong value, an absent field, and a numeric expectation for a boolean.

The package's character controller initializes AbilityModuleManager,
which instantiates the prefabs in `m_AbilitySlots`. The registration recipe
uses that same serialized array. A disposable copy of DefaultCharacter
started with 11 slots and no double-jump registration. The harness write
timed out, but a fresh read found the requested prefab registered once
in slot 12. The repeat was a verified no-op, and an independent comparison
confirmed all other slots retained their relative order. Level 1 and
the package source prefabs matched the initial hashes. On a fresh copy,
the final router returned verified receipts for both the successful first
write and the no-op repeat. This verifies
saved registration for a regular host prefab, with runtime activation
and scene-host assembly requiring separate evidence.

- [Final first-write receipt](benchmarks/m2-ability-recipe-2026-12-14/final-install.json) · [Final repeat receipt](benchmarks/m2-ability-recipe-2026-12-14/final-repeat.json)
- [Recipe brief](benchmarks/m2-ability-recipe-2026-12-14/brief.txt) · [Before](benchmarks/m2-ability-recipe-2026-12-14/host-before.json) · [Registered and repeat receipt](benchmarks/m2-ability-recipe-2026-12-14/recheck.json) · [Slot order](benchmarks/m2-ability-recipe-2026-12-14/order.json)
- [Inspector expectations](benchmarks/m2-ability-recipe-2026-12-14/inspector-expectations.json) · [Positive check](benchmarks/m2-ability-recipe-2026-12-14/inspector-pass.json) · [Wrong value](benchmarks/m2-ability-recipe-2026-12-14/inspector-wrong-value.json) · [Missing field](benchmarks/m2-ability-recipe-2026-12-14/inspector-missing-field.json) · [Wrong type](benchmarks/m2-ability-recipe-2026-12-14/inspector-wrong-type.json)

### M2 generated-script Inspector tuning

The local programmer generated a standalone movement fixture and the
normal router recorded successful batch compilation and live import.
The interactive report exceeded the test deadline after the verified
programming receipt had been recorded. An independent prefab reload
passed 12 checks, including the default and overridden values and the
target reference. The generated fields lacked nonnegative Inspector bounds.
Both movers stayed at x=0 in the behavior test because the generated
component added an unrequested Rigidbody dependency. Its Step method
also did not use the explicit timestep. The programmer instructions now
address Inspector bounds, timestep behavior, and undeclared dependencies.

- [Initial brief](benchmarks/m2-generated-tuning-2026-12-14/initial-brief.txt) · [Programming receipt](benchmarks/m2-generated-tuning-2026-12-14/programming.json) · [Saved Inspector checks](benchmarks/m2-generated-tuning-2026-12-14/saved-settings.json) · [Bound check](benchmarks/m2-generated-tuning-2026-12-14/bounds.json) · [Behavior check](benchmarks/m2-generated-tuning-2026-12-14/behavior.json)

The repair replay used the same saved prefab and the local programmer
dispatcher. Qwen3-Coder preserved the serialized names and changed only
the disposable script. Batch compilation and live import succeeded.
All 12 saved-state checks passed and the prefab hash matched the original.
Both fields had a nonnegative Inspector bound. From x=0, a zero step
kept the default mover stationary, a one-second step moved the default
and tuned instances to x=2 and x=4, and a large step stopped them at
x=9 and x=7 with the target at x=10. Unity exercised the generated
`Step(float)` method directly in isolated prefab contents. Level 1 and
the source character prefab matched their original hashes.

- [Repair brief](benchmarks/m2-generated-tuning-2026-12-14/repair-brief.txt) · [Programming receipt](benchmarks/m2-generated-tuning-2026-12-14/repair-programming.json) · [Saved-state replay](benchmarks/m2-generated-tuning-2026-12-14/repair-saved-settings.json) · [Bounds and behavior](benchmarks/m2-generated-tuning-2026-12-14/repair-behavior.json)

### M2 registered ability in Play Mode

A disposable scene instantiated the character prefab from the verified
registration replay. The package manager created exactly one
`DoubleJumpModule`, resolved it by its registered name, and bound it to
the fixture's own controller. The probe sent one press through the
package's `ButtonInput.SetOverride` API while the character was airborne.
Within an advancing frame, the extra-jump count went from one to zero
and upward-axis velocity reversed from −44.72 to +13.33 units per
second. The probe observed the jump effect and budget consumption. It
did not sample the short-lived active flag during that frame. The test
exercises the package input interface, not physical keyboard mapping.

The Pipeline connection briefly disappeared during entry to Play Mode.
A subsequent query confirmed the isolated scene and advancing frames.
The first probe had an Editor callback type error and did not send
input. The corrected probe passed. Play Mode was stopped, and the
Editor returned to Level 1 with its previous Play Mode start setting.
The source character prefab, the registered disposable prefab, and
Level 1 matched their pretest hashes.

- [Runtime result](benchmarks/m2-ability-runtime-2026-12-14/result.json) · [Probe setup](benchmarks/m2-ability-runtime-2026-12-14/probe.json) · [Restored Editor](benchmarks/m2-ability-runtime-2026-12-14/final-editor.json) · [Asset hash check](benchmarks/m2-ability-runtime-2026-12-14/unchanged.txt)

### M2 colocated contract acceptance replay

Three ordinary local OpenCode requests discovered the source scene's
colocated contract and checked the saved player, camera, and exit
bindings. The compatible source passed 23 preflight checks. The
router copied the existing scene into a new disposable asset and the
copy passed the same 23 saved-state checks. The missing-reference
case had an empty camera target. The incompatible-reference case
pointed the camera target at itself instead of the player. Both
stopped before creating a destination scene or metadata.

The first replay's receipts were correct, but model-generated summaries
invented extra failures and misreported the incompatible target as
empty. The router now formats the result directly from the verifier
receipt. The final replay passed, and both negative reports named
only the camera target failure with the actual saved value. Source
scene and script hashes and the two negative input scenes stayed
unchanged. The validated recipe materializes an existing assembly as
a disposable copy. Blank-scene construction remains M3 work.

- [Level 1 sidecar](benchmarks/m2-contract-acceptance-2026-12-14/Level1.moduforge.json) · [Positive receipt](benchmarks/m2-contract-acceptance-2026-12-14/valid.json)
- [Missing reference](benchmarks/m2-contract-acceptance-2026-12-14/missing.json) · [Wrong reference](benchmarks/m2-contract-acceptance-2026-12-14/incompatible.json) · [Asset hash check](benchmarks/m2-contract-acceptance-2026-12-14/unchanged.txt)

The project owner approved M2 closure on 2026-12-14. The kickoff,
generated Inspector tuning, and registered ability runtime results are
recorded above alongside the final contract replay.

### M3 playable-slice preflight

Normal local OpenCode verified five existing assets before any scene
write. Unity confirmed the player prefab's root component types and tag,
the platform collider, and the compiled camera, session and exit scripts'
serialized reference types. The blocked fixture used a nonexistent
platform and an incorrect camera target type. The router reported exactly
those failures and made no scene changes. Level 1 and the five source
assets retained their original hashes. This is preflight evidence.
The blank-scene assembly and independent Play Mode gate are pending.

- [Positive contract](benchmarks/m3-slice-preflight-2026-12-14/TubbySlice.json) · [Positive receipt](benchmarks/m3-slice-preflight-2026-12-14/TubbySlice-receipt.json)
- [Blocked contract](benchmarks/m3-slice-preflight-2026-12-14/BlockedSlice.json) · [Blocked receipt](benchmarks/m3-slice-preflight-2026-12-14/BlockedSlice-receipt.json)

### M3 full brief routing replay

The original full build brief reached the read-only discovery agent.
The trace shows successful skill, candidate and glob calls followed by a
denied `ls -R Assets` shell call. The general route classifier treated
preliminary discovery as the entire task. The reported temporary-directory
permission explanation was not established by that trace.

A dedicated intent check now recognizes an explicit blank-scene playable
build before general routing. It does not widen discovery permissions.
The unchanged brief reached the dedicated route at the normal local
OpenCode entry point. The router returned `M3_BUILD_NOT_AVAILABLE`
at capability preflight and made no scene or metadata. All 1,856
protected source asset hashes matched their baseline. Blank-scene
assembly and an unattended Play Mode verifier are still pending.

- [Exact brief](benchmarks/m3-routing-retest-2026-12-14/brief.txt) · [Original tool trace](benchmarks/m3-routing-retest-2026-12-14/original-tool-trace.jsonl) · [Replay receipt](benchmarks/m3-routing-retest-2026-12-14/receipt.json)

### M3 blank-scene playable slice

The normal local OpenCode route discovered the reviewed recipe alongside
the requested output. In two separate runs it started with a blank
disposable scene, used the existing player and platform prefabs, linked
the existing camera, session and exit components, and passed 25 saved
scene checks independently. The automated Play Mode check used a
virtual keyboard and observed movement, jumping, camera follow and
the session entering Victory through the exit. The clean repeat also
verified obstacle clearance, sampled no errors during the input probe,
and confirmed the Editor returned to Level 1 afterward. No gameplay
source was generated.

The negative replay used a recipe referencing a missing platform.
Asset preflight reported the precise missing path and stopped before
creating either a scene or its metadata. The original Level 1, source
prefabs and scripts, and Player Settings matched their pretest hashes.
This evidence covers the reviewed TubbyNinja 2D side-scrolling recipe.

- [Initial brief and result](benchmarks/m3-playable-slice-2026-12-14/initial-brief.txt) · [Initial receipt](benchmarks/m3-playable-slice-2026-12-14/initial-receipt.json)
- [Recipe contract](benchmarks/m3-playable-slice-2026-12-14/TubbySlice.m3.json) · [Clean repeat receipt](benchmarks/m3-playable-slice-2026-12-14/positive-receipt.json) · [Missing dependency receipt](benchmarks/m3-playable-slice-2026-12-14/negative-receipt.json) · [Asset hashes](benchmarks/m3-playable-slice-2026-12-14/unchanged.txt)

### M3 visible prototype colliders

The 2D recipe assigns Unity's square sprite and URP Sprite-Unlit-Default
material to the ground and obstacle. The saved-state verifier checks
their assigned asset paths, enabled sprite renderers, and matching
box dimensions. The assembly guidance calls for visible primitives
for solid prototype colliders, including a cube and BoxCollider for
a 3D box.

The normal replay stopped before scene creation because the open
M3WatchReplay scene had unsaved edits. An isolated Unity preview using
the same assembly code rendered the ground and obstacle and confirmed
that both renderer bounds matched the physical box bounds. Level 1,
source prefabs and project settings matched their baseline hashes.

The foreground replay passed all 31 saved-state checks, including the
square sprite and unlit material on each box collider. The auto-timed
input cleared the obstacle, the camera followed, and the run reached
Victory with no captured probe errors. The harness restored the previous
scene. The earlier replay also reached Victory, but the separate
`x > 4` requirement failed when the exit triggered at x=3.978.
The verifier now checks actual obstacle clearance and the session's
Victory state. This lets a valid collider overlap complete the test
without requiring the player to travel past an arbitrary coordinate.

- [Preview renderer evidence](benchmarks/m3-playable-slice-2026-12-14/preview-visibility.json) · [Original watch failure](benchmarks/m3-playable-slice-2026-12-14/original-watch-failure.json) · [Passing visible replay](benchmarks/m3-playable-slice-2026-12-14/visible-watch-receipt.json)

The final replay used the normal unattended entry point without the watch
pauses. The current recipe passed 31 saved-state checks and the full Play
Mode interaction. The missing-platform replay stopped before creating a
scene or metadata. Level 1, the relevant source prefabs and scripts, and
Player Settings matched their pretest hashes.

- [Final unattended receipt](benchmarks/m3-playable-slice-2026-12-14/final-positive-receipt.json) · [Final missing dependency receipt](benchmarks/m3-playable-slice-2026-12-14/final-negative-receipt.json) · [Protected assets](benchmarks/m3-playable-slice-2026-12-14/final-unchanged.txt)

The project owner approved M3 closure on 2026-12-14 for the reviewed
TubbyNinja 2D assembly recipe and its unattended verification.

### M4 first shared package

Two fresh Unity 6000.6.3f1 consumers independently installed
`com.moduforge.gameplay.character` 0.1.0 through Unity Package Manager
from the same ModuForge folder. Each compiled and loaded the package
as a local dependency and passed focused Editor checks for Inspector
defaults, horizontal acceleration, input clamping, braking, and
preserved vertical velocity. The probe invoked the compiled component's
fixed-step method directly. A scene-driven Play Mode fixture and local
OpenCode discovery and assembly remain pending before validation.
TubbyNinja did not supply source or participate in this package test.

- [Consumer A](benchmarks/m4-shared-package-2026-12-14/ConsumerA.json) · [Consumer B](benchmarks/m4-shared-package-2026-12-14/ConsumerB.json) · [Editor probe](benchmarks/m4-shared-package-2026-12-14/ModuleProbe.cs)

After the shared-package test, the character package moved to
`packages/2d/gameplay/characters/com.moduforge.gameplay.character`.
The original receipt still records the pre-move install location.

### M4 gameplay, effects and UI package seed

A fresh Unity 6000.6.3f1 project installed all six ModuForge packages
together through Unity Package Manager as local dependencies. Five new
modules passed focused Editor checks. The 2D shuttle moved in a
controlled Physics2D simulation step. The 3D occupancy component
reported the first entry and final exit when the probe called its
callbacks. The sprite flash restored the original tint after a repeat,
the particle effect emitted its configured count, and the HUD mapped
progress into the bar's range and displayed a counter.

These checks establish package compatibility and focused component
behavior. Scene-driven Play Mode, rendered effects and UI layout,
and unattended OpenCode reuse remain separate acceptance checks.
The new modules remain draft. The verification project was separate
from TubbyNinja.

- [Result](benchmarks/m4-library-seed-2026-12-14/result.json) · [Checks](benchmarks/m4-library-seed-2026-12-14/checks.txt) · [Unity Editor probe](benchmarks/m4-library-seed-2026-12-14/LibraryProbe.cs)

### M4 baseline prototype components

A clean Unity 6000.6.3f1 project installed all eight local ModuForge
packages together and compiled the 2D and 3D baseline components.
The focused Editor probe loaded both actors and cameras, constructed
the default Input System actions, and verified the shared UI Toolkit
screen. It exercised starting a run, a pickup-gated exit, pause
blocking interactions, resume, single-use pickup, victory, restart
reset, and failure. The same objective accepted the 2D and 3D actors
on separate runs. The first attempt stopped on an undefined output
variable in the Editor probe. The corrected probe passed.

The scene composition JSON files describe the primitives, placement
and bindings to use for later assembly. This run verifies compiled
components and direct Editor behavior. Unattended blank-scene
composition and full Play Mode acceptance are pending for both
templates. TubbyNinja assets and code were outside the test.

- [Receipt](benchmarks/m4-prototype-components-2026-12-14/result.json) · [Checks](benchmarks/m4-prototype-components-2026-12-14/checks.txt) · [Unity probe](benchmarks/m4-prototype-components-2026-12-14/LibraryProbe.cs)

### M4 portals, moving platforms and physics primitives

A disposable Unity 6000.6.3f1 consumer resolved all twelve local
packages. The installation process timed out after writing its resolved
package manifests. A fresh Unity process opened the same consumer and
passed focused checks on the resolved packages.

Unity verified a 2D portal transfer that preserved momentum and blocked
an immediate return. A 3D portal moved a Rigidbody and cleared momentum
when configured to do so, and it moved a CharacterController while
preserving its enabled state. The 3D shuttle moved a kinematic body in a
controlled physics step. The primitive factories produced visible square
and circle sprites with aligned 2D colliders and Rigidbody2D, and visible
cube and sphere meshes with matching 3D colliders and Rigidbodies.
The probe called trigger callbacks directly. Scene-driven Play Mode
and OpenCode placement checks for these variants remain pending.

- [Receipt](benchmarks/m4-portals-and-physics-2026-12-14/result.json) · [Checks](benchmarks/m4-portals-and-physics-2026-12-14/checks.txt) · [Unity probe](benchmarks/m4-portals-and-physics-2026-12-14/LibraryProbe.cs)

### M4 capsule players and prototype vehicles

A disposable Unity 6000.6.3f1 project installed both vehicle packages
alongside the existing library. Unity enforced a CapsuleCollider2D
when adding the 2D player and a capsule-shaped CharacterController
when adding the 3D player. The source Level 1 scene was outside this test.

Unity authored and reloaded both vehicle prefabs. The 2D side-view car
saved its sprite body, cabin, wheels, input adapter and Rigidbody2D.
The 3D car saved its primitive mesh body, cabin, wheels, input adapter
and Rigidbody. The Editor probe verified horizontal acceleration in
2D and forward throttle with steering in 3D. Both preserved a seeded
vertical velocity. The exact verified prefab assets and metadata were
copied into their shared packages. Keyboard and gamepad input and a
scene-driven driving lap remain untested in this benchmark.

- [Receipt](benchmarks/m4-prototype-vehicles-2026-12-14/result.json) · [Checks](benchmarks/m4-prototype-vehicles-2026-12-14/checks.txt) · [Unity probe](benchmarks/m4-prototype-vehicles-2026-12-14/VehicleProbe.cs)

### M4 blank prototype router

On 2026-12-14, the deterministic Unity router assembled and verified the
packaged 2D side-view and 3D third-person scenes in a disposable Unity
6000.6.3f1 project. Each passed three clean destinations with no
operator correction during an individual run. The final 2D run passed
42 saved checks in 10.29 seconds. The final 3D run passed 36 saved
checks in 10.30 seconds. Times cover the router, assembly, saved scene
verification, Play Mode, and Editor restoration.

The shared Play Mode verifier supplied virtual keyboard input and sent
submit events to the actual UI Toolkit buttons. Both dimensions passed
movement, jump and obstacle clearance, camera follow, pickup and HUD
progress, pause and resume, victory and restart, and hazard failure and
restart. Each run restored the previous scene and Play Mode start scene.
The original fixture scene and its metadata retained their hashes.
Retargeting a verified scene stopped at preflight with all four existing
output files unchanged. A separate fixture without the 3D controller
package stopped at preflight with the same Assets hashes and an empty
destination folder.

The early batch-mode probes timed out at movement because the virtual
keyboard was subject to Game View focus rules. The probe now sets input
routing for the duration of the check and restores the previous values.
The 2D restart check waits for the physics transform to reflect the
spawn reset before judging the outcome.

This result covers the deterministic router. The local OpenCode/Qwen
invocation was blocked by automatic approval review under the current
AGENTS policy. Model token use and end-to-end OpenCode behavior were
unmeasured. Camera orbit and pickup effects still need acceptance
coverage.

[Structured receipts](benchmarks/m4-blank-prototype-router-2026-12-14/receipts.json)

### M4 camera orbit and pickup effects

On 2026-12-14, two fresh 2D scenes and two fresh 3D scenes completed
assembly, saved-scene checks, and the full Play Mode interaction through
the deterministic Unity router without operator corrections during the
runs. The saved verifier passed 44 checks per 2D scene and 38 per 3D scene.
Virtual mouse input orbited the 3D camera by about 27 degrees while the
player stayed at spawn. Reversing input restored the original heading.
The pickup event triggered the player sprite flash in 2D and emitted
particles at the pickup in 3D. The verifier observed both effects
returning to idle. It also repeated the movement, jump, HUD, pause,
victory, hazard and restart checks with no Play Mode errors.

The missing-controller case stopped before creating any outputs. The
original scene and its metadata retained their hashes in the positive
fixture.

**Blocked test.** Automatic approval review rejected launching
`opencode run --standalone --agent unity-orchestrator --model ollama/qwen3:latest`.
It cited the active `No Ollama or Qwen routing` instruction. The command
never started in this batch. The later [OpenCode acceptance run](#m4-unattended-opencode-acceptance)
verified the entry point after the routing policy was clarified.

[Structured receipts](benchmarks/m4-orbit-and-effects-2026-12-14/receipts.json)

### M4 unattended OpenCode acceptance

On 2026-12-14 the OpenCode entry point completed both M4 briefs with
`unity-orchestrator` and `ollama/qwen3:latest`. Each successful run
received one brief pointing at a fresh destination in the disposable
Unity project. No operator actions occurred between launch and the final
OpenCode response. The hook claimed the turn once, routed the supported
recipe to the deterministic assembly and Play Mode checks, and delivered
the verified receipt in OpenCode. These supported recipes needed no
programming or specialist model dispatch. The run verifies the OpenCode
entry point and the harness. It does not measure model-led scene assembly.

The 2D case passed 44 saved checks in 14.93 seconds, and the 3D case
passed 38 in 12.40 seconds. Times cover the full OpenCode invocation. Both passed
the full interaction suite, including pickup effects and 3D camera orbit
where applicable. The original scene and metadata kept their hashes.
Ollama usage events were captured where the stream exposed them. They
do not give a complete measurement of primary model token usage.

The first OpenCode pair reached the router but stopped at preflight with
`EDITOR_NOT_RUNNING`. Both receipts showed zero outputs. The disposable
Editor was reopened and its readiness verified before submitting new
briefs. This setup occurred between runs.

[Structured OpenCode and Unity receipts](benchmarks/m4-opencode-acceptance-2026-12-14/receipts.json)

### M4 saved-scene replay and palette transfer

On 2026-12-15, the original disposable project was unavailable, so
OpenCode rebuilt the 2D and 3D baselines in the persistent
`ModuForgeM4Replay` Unity project. A replay brief initially fell through
to discovery and returned manual instructions. A dedicated replay route
now accepts the quoted brief format, verifies the saved scene, reuses
the Play Mode probe, and checks that the scene and panel file hashes
stay unchanged. Watch mode holds the start and result screens for
viewing. The replay batch passed 44 saved checks for 2D and 38 for 3D,
plus the full Play Mode suite for each. Unity restored the home scene.

The first general material request stopped because the target scene was
closed. Opening it manually resolved that prerequisite, but the next
attempt still produced no verified assignments. A direct Unity transfer
established a reference render. Before the unattended retest, the six
manual materials were reverted and the target was closed.

The new palette route reads the saved 2D sprites in a preview scene and
matches the 3D meshes by hierarchy path. It opens the target when
required, clones each mesh's existing shader and material settings into
a scene-local material, copies the color, saves, and reopens a preview
to verify each saved assignment. Play Mode, unsaved scene edits,
ambiguous or missing matches, and an existing output palette block the
transfer before material creation.

One OpenCode brief triggered the retest without operator intervention.
Unity confirmed that the harness opened the closed target and verified
all six distinct materials. The source scene kept its file hash, and
the captured camera image matched the manual reference byte for byte.
The Unity operation passed. OpenCode did not display its final reply
because the invocation timed out with a socket transport error.

[Structured replay and palette receipts](benchmarks/m4-saved-replay-and-palette-2026-12-15/receipts.json)

### M5 colored primitive prefab pilot

On 2026-12-15, local OpenCode generated and placed a primitive monkey
prefab in a disposable copy of the M4 scene. Duplicate part names had
blocked the first plan before any asset writes. The harness now assigns
unique names, requires an explicit RGB color per part, and verifies
saved material assignments and the ground pivot before placing a linked
instance. A second scene reused the existing prefab without design or
material creation.

The mechanical checks passed, but the rendered silhouette did not meet
the recognizable-object gate. One result used a yellow head. Natural
brown and tan materials were saved on later attempts, but the mesh
proportions and visible facial landmarks remained poor. The facial-depth
check rejected the next buried-face plan and requested one revision.
The revised plan passed that numeric check and saved a 12-part prefab,
but the render still did not read as a monkey. Keep the M5 visual
acceptance gate open. Placement verification alone does not establish
subject recognition.

[Structured pilot receipts](benchmarks/m5-object-prototype-pilot-2026-12-15/receipts.json)

### M5 Qwen3-VL visual rejection

Local OpenCode evaluated the existing Brown Monkey prefab from the
failed visual pilot against a fresh destination scene. Unity rendered
the front, three-quarter, and rear views. Qwen3-VL accepted the brown
palette but rejected recognition, landmark visibility, and part
coherence. OpenCode reported the blocker and the destination scene
retained its SHA-256 hash. This verifies the negative acceptance
path. An accepted control and a visually successful generated monkey
remain open.

[Structured Qwen3-VL verdict](benchmarks/m5-visual-gate-2026-12-15/qwen3-vl-review.json)

### M5 parent-relative monkey retest

The specialist replaced absolute part coordinates with parent bounds,
named attachment points, local offsets, full dimensions, and explicit
colors. The resolver expands mirror pairs and mirrors descendants
such as pupils. Early runs exposed a missing mirrored-parent frame,
centered mirror pairs, and detached geometry from excessive offsets.
The resolver now inherits mirror frames, spaces centered pairs, and
bounds attachment offsets.

The final Unity build verified a 12-part prefab and its saved materials.
The first visual response was truncated. The retried Qwen3-VL review
used the saved prefab and a shorter structured response. It rejected
the silhouette and visibility of the face, ears and tail. OpenCode
stopped at visual verification, and the destination scene retained
its original SHA-256 hash. Visual acceptance remains open.

[Structured receipts](benchmarks/m5-anchored-prototype-2026-12-15/receipts.json)

### M5 graybox review calibration

The rubric now accepts primitive seams, simple proportions and flat
materials, while requiring a view for each named landmark. A first
graybox review returned a false pass despite reporting that the tail
was missing. A second false pass omitted the tail from its observations.
The per-landmark review identified the eyes, ears, muzzle and limbs but
marked the tail missing or unclear. OpenCode blocked placement and the
disposable scene retained its file hash. A fresh design did not reach
rendering because the model tried to build the invisible root as geometry.

### M5 unattended colored monkey acceptance

On 2026-12-15, one local OpenCode brief created a fresh 16-part
`Review Monkey` prefab, verified its materials and pivot, rendered
three views, and submitted them to Qwen3-VL. The reviewer accepted the
silhouette, palette, part coherence, and required landmarks. Unity
saved and verified a linked instance at `(2, 0, -3)` in
`Assets/M5MonkeyFinal.unity`. The operator prepared the disposable
scene before launch and inspected evidence after the run, with no
intervention during generation, review, or placement.

The harness now checks explicitly requested eye and ear pairs, a tail,
and contrasting eye colors before rendering. An earlier successful
model verdict still left the arms hard to distinguish in the rendered
preview. The final rerun used lateral arm sockets and minimum
proportions relative to the torso, producing visible arm geometry.
This is evidence for the tested brief and fixture.

[Final placement receipt](benchmarks/m5-unattended-monkey-2026-12-15/result.json)
[Qwen3-VL verdict](benchmarks/m5-unattended-monkey-2026-12-15/visual.json)

### M5 four-animal batch

Four local OpenCode briefs ran against separate disposable scenes.
The resolver adds a front head and distinct front and rear leg
attachments for quadruped briefs. All four generated colored prefabs
and rendered them for local Qwen3-VL. The dog and pig passed the
model's gate and were placed as linked prefab instances. The monkey
and cow failed visual acceptance, and their destination scene hashes
remained unchanged. The rejected prefabs were retained for inspection.

The monkey verdict missed some facial landmarks visible to a human
in the front render. The cow review marked its limbs and tail
unclear. The accepted dog and pig are rough grayboxes with very short
visible limbs relative to the torso. This batch measures the current
acceptance behavior and does not establish consistent animal modeling
quality.

[Four-animal batch receipts](benchmarks/m5-animal-batch-2026-12-15/receipts.json)

### M5 animal body-plan retest

The generator now selects a body plan before composing parts. The
resolver centers a single head, nose, and muzzle or snout, rejects
duplicate central features, and applies different torso and head
rules for bipeds and quadrupeds. Each accepted run generated a new
prefab, passed local Qwen3-VL review, and saved a linked instance in
its own disposable scene. The monkey was upright and bipedal. The
dog, cow and pig selected the quadruped plan. The dog initially
stopped before writing when its nose was assigned zero thickness.
After adding minimum thickness for a flat detail, the fresh retry
passed. Bird and serpentine plans were checked in the resolver
but were not run through Unity in this batch.

The renders are still rough grayboxes. The monkey has an unrequested
tuft. The cow's dark patches are hard to see at three-quarter view,
and the pig's legs still read as short stubs.

[Animal body-plan receipts](benchmarks/m5-animal-anatomy-2026-12-15/receipts.json)

### M5 shared biped and quadruped grids

On 2026-12-21 the harness added shared cell-based region templates for
biped and quadruped prototypes. Resolver checks verified two or four
legs respectively, level feet, and matching projected dimensions.

OpenCode generated a dog pair from a single design. Both Unity
prefabs saved 13 parts from the shared quadruped grid. The 2D prefab
uses native SpriteRenderers and a depth-derived draw order. Qwen3-VL
independently accepted recognizability, proportions and palette in
both dimensional variants. Unity verified each linked scene instance.

An initial OpenCode invocation failed because its Ollama provider
package was empty. Explicitly specifying the local OpenAI-compatible
adapter resolved the route. The first successful pair exposed a
cylinder-to-ellipse projection mismatch and a visible tail gap in the
2D preview. A fresh unattended pair used a square sprite for a
cylinder's side silhouette and a slightly overlapping tail region.
Both visual verdicts and saved scene checks passed again. The side
view overlaps the near and far leg pairs, and the output is a coarse
graybox. The biped was tested at the resolver level in this batch.

[Initial receipt](benchmarks/m5-shared-grid-2026-12-21/initial.json)
[Corrected projection receipt](benchmarks/m5-shared-grid-2026-12-21/projection.json)

### M5 unattended biped grid validation

On 2026-12-21, local OpenCode generated a monkey design from the
shared biped template and created both the 3D primitive prefab and the
2D side-view sprite prefab. Optional biped landmarks added the ears,
muzzle and hip-level tail requested in the brief. Both prefabs saved
12 parts, both Qwen3-VL proportional reviews passed, and both linked
instances were verified in their respective scenes.

The first run returned a successful OpenCode response. Its 2D arms
and legs merged visually because the primitives shared a flat color
and had nearly coincident side silhouettes. The harness received
a wider staggered stance and near/far limb tints. A second
independent brief generated two new prefabs and passed both visual
and placement gates. The final 2D render shows distinct legs and a
readable near arm. The OpenCode process exited 143 after the router
had saved the complete successful receipt, so its final console
response was unavailable. Neither run received operator edits
between brief submission and saved placement.

[Initial receipt](benchmarks/m5-biped-grid-2026-12-21/initial.json)
[Improved side projection](benchmarks/m5-biped-grid-2026-12-21/clear-limbs.json)

### M5 vehicle, building and vegetation grid expansion

On 2026-12-21 the shared grid resolver added vehicle, building and
vegetation families with family-specific proportion criteria. The
vehicle template maps sideways 3D wheel cylinders to circular side
sprites. Building openings use thin regions on the corresponding walls.
Vegetation uses a trunk and connected crown volumes. The local
specialist chooses the width profile and palette with allowed shapes
from the template. Each generated pair uses one shared design.

Three separate unattended briefs produced a blue car (nine parts),
a flat-roof house (nine parts) and a broadleaf tree (five parts).
All six saved prefab checks and Qwen3-VL reviews passed. Unity also
verified linked instances in all six disposable scenes. The car and
house OpenCode reporting processes exited 143 after their complete
successful router receipts were saved. The tree returned the final
console response normally. The 2D car shows two side-visible wheel
silhouettes because the wheel pairs overlap in projection. The 2D
house shows the side windows and the edge of its front door.

[Car receipt](benchmarks/m5-grid-families-2026-12-21/car.json)
[House receipt](benchmarks/m5-grid-families-2026-12-21/house.json)
[Tree receipt](benchmarks/m5-grid-families-2026-12-21/tree.json)

### M5 remaining specialist acceptance — 2026-12-21

Independent OpenCode briefs used the configured local Qwen3 and Qwen3-VL
models and the normal harness entry points. The operator prepared disposable
scenes and imported test assets, and changed shared harness code between
attempts. No operator authored a task solution or intervened during the
successful runs. Object fixtures were in ModuForgeM4Replay and
ModuForgeM5Specialists under /home/pfirmino/UnityProjects. The latter
also contains the audio, material, effect and animation fixtures.

| Check | Observed evidence |
| --- | --- |
| Furniture and props | Chair (6 parts) and barrel (4 parts), paired prefab saves, visual reviews and scene placements passed. |
| Avian and serpentine | Bird (12 parts) and snake (8 parts), paired reviews and placements passed. The initial bird review overlooked the requested yellow beak. A separate palette role and deterministic requested-color gate corrected this; the fresh bird saved #FFD700 and passed both reviews. |
| Reuse | Existing car pair copied into an independent fixture project, linked into both scenes without changing source prefab or material hashes. A subsequent direct specialist brief verified the existing placements without new design. |
| Audio | Imported tone linked and played; nonzero audio output and sample advancement observed. Existing mixer Master group verified, loop wrap observed, mute restored. Missing group rejected before scene mutation; scene hash unchanged. |
| VFX | Existing particle module emitted 16 particles and cleared; a separate direct entry emitted 12. |
| Material and shader | Target material isolated from its peer; shader compiled and rendered brightness variation from 0.627451 to 1.0 on the Built-in pipeline. Peer materials remained white. |
| Animation | Saved simple vertical-motion clips bound and played; one-shot completed and loop returned and rose again. |
| Direct specialists | Object prototyping, sound designer, sound mixer, VFX/material and animator entries passed focused local OpenCode checks. |

Corrections included enabling Unity's built-in audio and animation modules
in the dedicated fixture, checking dependencies and mixer groups before
mutation, explicitly retriggering short audio in runtime probes, supporting
singular animation durations and distances, and safely opening closed target
scenes for prefab reuse. Runtime probes verified actual playback rather than
only saved references. The initial cross-project reuse console response
claimed extra collider properties unsupported by the receipt; the later
direct specialist response accurately reported reuse. The structured
receipts are the acceptance evidence.

[Structured receipts](benchmarks/m5-completion-2026-12-21/)

These are representative graybox workflows. Novel object families,
advanced audio authoring, mixer snapshots, arbitrary shader graphs,
rigged character animation and multi-specialist orchestration remain
outside the demonstrated fixtures. No comparable token or elapsed-time
benchmark was captured for this batch. M5's representative technical
checks are ready for owner acceptance.

### M5 interactive audio — 2026-12-21

A local OpenCode brief in the existing ModuForgeM5Specialists project
requested a new scene with two separately clickable primitives, different
effects from Casual Game Sounds, looping music from Adventure RPG Essentials,
mixer routing, balanced levels and Play Mode evidence. The initial routing
misclassified the creation brief as discovery; the discovery specialist
eventually found both WAV folders but tried a forbidden shell command and
claimed unverified scene creation. No scene was produced.

A reusable audio-scene route now uses bounded audio-folder discovery and
local Qwen sound-design selection. The consolidated prototyping package
supplies a pointer-raycast audio cue and transient signal meter. The first
two reruns exposed single-item Unity result flattening and invented mixer
group names; an explicit inventory wrapper and exact existing group lookup
resolved these. The next unattended run saved
`Assets/Scenes/M5AudioInteraction.unity` with Overworld music and two
different effects. The first effect was 28 ms long and escaped frame-based
audio sampling even though both click counts were one.

A fresh unattended verification run reused the saved scene with the same
local model-selected clips and levels. Audio-thread peak measurement verified
both effects (0.242477 and 0.712545); the music advanced 137356 samples,
music peak was 0.089461, and mixed listener peak was 0.514366 with listener
volume 1, no pause, and no logged errors. Both pointer raycasts and one
trigger per cube passed. The Unity project had only the Master mixer group;
the independent source levels are 0.30 music and 0.80 each effect.
Distinct mixer buses and physical speaker audibility remain unverified.
No operator edits took place during model runs.

[Structured receipts](benchmarks/m5-interactive-audio-2026-12-21/)

On 2026-12-22 the project owner confirmed audible playback in the interactive
audio test scene. The earlier silent M5SoundLoop fixture had no AudioSource
in the designated project; the interactive scene has three configured
sources and a camera listener. This supplies human confirmation of audio
output for the new scene. Separate Music/SFX mixer buses still remain to
be verified, as does URP runtime validation.

### M5 single-package migration — 2026-12-22

The project owner required all ModuForge-owned Unity components to share a
single package. Fourteen legacy module packages were relocated into the
existing prototyping package, now displayed as ModuForge, version 0.2.0.
The categorized module contracts, source, assemblies and 108 legacy asset
metadata files were preserved. The package manifest now declares the union
of external dependencies. Existing asset path consumers and recipe
preflights were updated.

Unity Package Manager's AddAndRemove operation migrated the existing
ModuForgeM5Specialists project. Unity reported one registered ModuForge
package, all 15 component assemblies loaded, and no compilation in
progress. The Square sprite GUID matched its original metadata.
Both M4 recipe dependency preflights passed. The original interactive
audio brief then ran unattended through OpenCode: the same saved scene
was reused, both clicks registered once, both audio-thread signal peaks
were nonzero, background music advanced 138297 samples, and mixed listener
peak was 0.429702 with no logged errors. The owner had independently
confirmed audible playback before the migration.

This verifies consolidation, installed recipe dependencies and interactive
audio regression in the existing Built-in pipeline fixture.
Full M4 gameplay replay after migration, independent mixer buses and URP
runtime acceptance remain untested in this batch.

[Migration and audio evidence](benchmarks/m5-package-consolidation-2026-12-22/)

### M5 URP rendering acceptance — 2026-12-22

The same ModuForgeM5Specialists project was used for reversible render
pipeline validation. URP 17.6.0 resolved in Unity 6000.6.3f1. A 3D
Universal Renderer asset and a dedicated 2D Renderer asset were created
under Assets/ModuForge/Validation. Graphics and Quality settings were
checkpointed. Existing scenes and their source materials were preserved.

The unattended vehicle brief produced matching 9-part colored prefabs,
both Qwen3-VL reviews passed, and both linked placements were saved.
The OpenCode reporter exited 143 after the complete router receipt had
been saved. Three further unattended M5 specialist briefs passed on
URP: a material update with 1936 matching rendered pixels, a package
pulse shader with center brightness changing from 0.635294 to 0.976471,
and a burst of 24 yellow particles with 182 matching rendered pixels
and subsequent cleanup. Camera render requests captured the actual
scene rendering and checked shader support and runtime errors.

The dedicated URP 2D Renderer also rendered the existing sprite prefab.
The initial separate Qwen-VL review timed out during cold model loading;
Ollama reported the client connection closed before loading completed.
A longer bounded visual request deadline and a smaller 12288-token
visual context addressed the issue. The independent rerun passed
recognizability, proportions and palette, with the prefab hash unchanged.

The harness explicitly assigns URP Sprite-Unlit-Default and
ParticlesUnlit materials, references the single package-owned pulse
shader, and uses SRP render requests for camera capture. The original
Built-in default and all six inherited Quality settings were restored
after testing. The approved audio scene hash was unchanged. URP and
test pipeline assets remain available for reproducing the tests.

[Receipts and rendered images](benchmarks/m5-urp-2026-12-22/)

### M5 independent audio buses — missing-group gate

The interactive audio route now prefers mixers that have both Music and
SFX (or their recognized aliases), and rejects an explicit independent
group requirement when either group is absent. In the current project,
NewAudioMixer has only Master. The unattended OpenCode brief for
Assets/Scenes/M5IndependentAudio.unity stopped before creating the scene;
the missing-group receipt identifies the prerequisite. The existing
approved audio scene is unchanged. Positive independent-bus playback and a reusable mixer template were
subsequently completed in the [independent audio acceptance](#m5-independent-audio-buses--acceptance). The public API can discover and wire existing
groups; the audio-setup-mixers workflow requires group creation in the
Editor UI. No internal group-creation APIs or hand-authored mixer
serialization were used.

[Missing-group receipt](benchmarks/m5-urp-2026-12-22/independent-mixer-blocked.json)

### M5 independent audio buses — acceptance

The earlier missing-group blocker was resolved by preparing a reusable
ModuForge mixer through Unity's Audio Mixer UI, in the same designated
ModuForgeM5Specialists project. The Music and SFX groups are sibling
children of Master. Both Attenuation volume controls were exposed as
`MusicVolume` and `SFXVolume` with a 0 dB default. Unity's AssetDatabase
copied the authored asset into the single ModuForge package at
`Runtime/Audio/ModuForgeMixer.mixer`. The temporary authoring copy was
removed, the project's original Master-only mixer was preserved, and
the earlier approved scene retained its file hash.

The original blocked brief was independently rerun through local
OpenCode and Qwen. The model discovered `02a Town Theme.wav` and
`DM-CGS-01.wav` / `DM-CGS-02.wav`, selected the packaged mixer and
created `Assets/Scenes/M5IndependentAudio.unity`. Unity verified the
three saved references, one initial click per cube, looping music,
and actual mixed audio output. No Codex edits or UI actions took
place during the acceptance run. The one-time UI asset authoring
was framework development before the run.

The reusable Play Mode probe used the public exposed-parameter API
and audio-thread measurement to verify the actual mixed signal:

| Phase | Observed listener peak |
| --- | ---: |
| Music audible, SFX muted | 0.110570 |
| Both buses muted | 0.000000 |
| SFX audible, music muted | 0.712545 |
| SFX clicked while both buses muted | 0.000000 |
| Both controls restored, music audible | 0.052410 |

Both independent controls remained unchanged when the other was
adjusted, the repeated effect cue registered two additional clicks,
and the original controls were restored. No runtime errors were
reported. The packaged mixer is discovered automatically, including
after dependency installation in the normal audio route. A further unattended negative brief explicitly selected the original
Master-only mixer. The route rejected it before creating any scene,
even though the packaged mixer was available.

[Independent audio receipts](benchmarks/m5-independent-audio-2026-12-22/)

The final M5 independent-bus and URP validation gates passed. The project
owner approved M5 closure on 2026-12-22. The next milestone is M6,
sequential specialist coordination and end-to-end verification.

### M6 first integrated prototype and programming slice — 2026-12-23

The initial controller uses a typed Qwen3 plan, sequential verified
handoffs, the existing object-prototyping and visual-review tools,
Qwen3-Coder for one source-only candidate, live compilation, deterministic
target/reference assembly and a focused movement probe. Each stage writes
structured evidence and checks model residency and cumulative observed
usage at boundaries. All Unity work used ModuForgeM5Specialists.

| Run | Result | Observed tokens | Router elapsed |
| --- | --- | ---: | ---: |
| First launch | Legacy route selected incorrectly; textual plan only, no saved artifacts | Not measured | Not measured |
| Corrected initial build | Planning, scene, new prefab and visual acceptance, programmer, live compilation and assembly passed; Play Mode setup timed out | 34,448 | 675.72 s |
| Saved-state replay (first attempt) | Quoted replay prefix missed; unused-scene guard refused mutation | 388 | 12.629 s |
| Corrected saved-state replay | Saved prefab and reference checks passed; speed 2.000001 m/s, final distance 0.749559 m, stationary target, no errors | 388 | 17.402 s |
| Clean-destination repeat | Existing prefab reused and reviewed; new scene saved; coder session timed out before publication; dependent assembly blocked | 21,813 | 669.481 s |

The initial route match was broadened to recognize movement phrasing.
A source-only candidate replaced the full-project source staging path for
this M6 slice; it compiled in the designated Editor. The coder is unloaded
before deterministic assembly and runtime verification to reduce resource
pressure. The replay checks the actual saved reference and measures speed,
stopping distance and sustained stillness in Play Mode without changing the
saved assets. The repeat exposed a further cold-load/child deadline issue;
the controller now reserves time for later stages and permits a bounded
larger programmer deadline, preserves unpublished candidate evidence, and
records per-stage duration. This latest change awaits uninterrupted repeat
validation. No paid model performed the scene or script generation, and
no operator edited the scene or source during the runs.

[Exact briefs and receipts](benchmarks/m6-first-workflow-2026-12-23/)

### M6 uninterrupted repeat after deadline correction

On 2026-12-23 the same integration brief was submitted with fresh scene
and script paths. Planning, scene creation, prefab reuse, Qwen-VL review,
Qwen3-Coder source authoring, live compilation and target/reference
assembly all passed in 383.162 s total. The programmer stage took
253.693 s; the previous process timeout did not recur. Available
usage records total 46,694 tokens.

The final runtime probe failed: measured movement speed was 2.00000024
m/s, but minimum and final distance were 0 m rather than the requested
0.75 m. The locally generated script explicitly assigns the target's
position when the stopping threshold is reached. The harness rejected
completion, restored Edit Mode and preserved the existing test scene,
prior partial scene, original script and reused prefab hashes. The
operator made no edits during the run. See the
[repeat and compilation receipts](benchmarks/m6-first-workflow-2026-12-23/).

### M6 stopping-distance correction and unattended integration — 2026-12-23

| Run | Result | Observed tokens | Router elapsed |
| --- | --- | ---: | ---: |
| Repeat3 | Compilation passed; repeated programmer reads exhausted budget | 111,639 | 594.822 s |
| Repeat4 | Assembly passed; saved-state gate blocked by an unrelated dirty scene | 38,958 | 601.014 s |
| Repeat4 replay | Passed, 0.75 m final separation | 396 | 20.326 s |
| Repeat5 | Programmer external-directory search denied | 24,434 | 245.394 s |
| Repeat6 | All six integrated stages passed in one launch | 28,761 | 279.657 s |

The harness gained stopping-radius and timestep guidance, a bounded
runtime-evidence-driven programming correction, a concise completion
rule, and a source-workspace boundary aligned with prior asset discovery.
Saved-state verification now checks the requested loaded scene while
protecting unsaved work when opening a different scene.

Repeat6 completed planning, scene creation, prototype reuse and Qwen-VL
review, local Qwen3-Coder authoring and live compilation, assembly and
Inspector wiring, saved-reference validation, and Play Mode verification.
Unity measured 1.99999988 m/s and a final separation of 0.745094061 m
against the requested 0.75 m, using the unchanged acceptance tolerance.
No runtime errors occurred, and the Editor returned to Edit Mode.
The run required one brief and no operator intervention.

The automatic correction branch did not execute in the passing run.
Live evidence of that recovery branch remains pending, and M6 is
still in development.

[Integration findings](M6_INTEGRATION.md) ·
[Exact briefs and historical receipts](benchmarks/m6-first-workflow-2026-12-23/).

### M6 autonomous recovery and mixed specialist acceptance — 2026-12-27

| Run | Result | Observed tokens | Router elapsed |
| --- | --- | ---: | ---: |
| Runtime repair attempt 1 | Compiled; snap-to-target behavior remained; retest failed | 27,935 | 144.931 s |
| Runtime repair attempt 2 | Reproduced failure, corrected source, recompiled, saved references and 0.75 m stopping distance passed | 23,900 | 54.530 s |
| Mixed initial execution | Twelve stages passed; short-clip audio verification failed; dependent HUD and final runtime blocked | 36,691 | 252.648 s |
| Mixed repeat with original distance-band gate | Fifteen reported passes; inspection revealed oscillation and insufficient stillness gate | 40,262 | 240.305 s |
| Oscillation repair | Strengthened verifier rejected a compiled correction that retained movement reversal | 37,843 | 74.964 s |
| Mixed final | All fifteen stages passed the strengthened runtime gate | 29,025 | 223.134 s |
| Mixed final repeat | All fifteen stages passed; 239 recorded tool calls | 35,110 | 241.157 s |
| Live checkpoint pause/resume | Saved references and fingerprints preserved; runtime passed | 465 | 13.058 s cumulative |

The planning rejection receipts record incorrect names, scope, paths, and
graph dependencies before mutation. Focused local specialist planning,
deterministic dependencies, a short-audio timing fix and an actual
positional-stillness test resolved the failure modes in the final two
runs. The lock contention test rejected a competing brief before either
requested asset existed. The checkpoint regression suite passed all
five tests. Time and token values are observed harness counts; provider
usage timing and unreported overhead limit exact accounting.

[Exact briefs and historical receipts](benchmarks/m6-recovery-2026-12-27/) ·
[Implementation findings and acceptance scope](M6_INTEGRATION.md).

The project owner approved M6 closure on 2026-12-27 at the documented representative acceptance scope. Sculta integration is now M7; experimental validation moves to M8 and the public MVP to M9.

### Game-design end-to-end acceptance — 2026-12-28

The new-game kickoff contract was propagated through the local
orchestrator; a false-success reporting path and the dispatcher guard
were repaired. The reusable side-view template gained objective
activation, timed and zone speed modifiers, action/status feedback and
shape cues. A failed interaction probe identified the default raycast
layer exclusion; an explicit interaction mask resolved it.

The corrected and final fresh runs passed all 22 design requirements.
The final run passed 59 saved-state checks, no runtime errors, 29.796 s,
870 observed tokens and 35 tool calls. The existing 2D and 3D baseline
suites passed and an unapproved new session was rejected before writes.
The benchmark covers the representative supported 2D design, with
isolated runtime scenarios rather than a continuous player playthrough.
[Evidence and exact workflow receipts](benchmarks/game-design-end-to-end-2026-12-28/).


### M7 Sculta typed prop authoring and Unity import — 2026-12-28

| Run | Result | Observed tokens | Router elapsed | Tool calls |
| --- | --- | ---: | ---: | ---: |
| Blue storage crate | Strict export and visual review passed | 3,921 | 241.281 s | 16 |
| Bench initial | Invalid cutter and unsupported bevel | 10,453 | 121.823 s | 11 |
| Bench schema | Export dimensions incorrect | 7,486 | 52.457 s | 15 |
| Bench envelope | Linear color mismatch in verifier | 6,789 | 77.374 s | 17 |
| Bench color | Mesh and vision passed; active pipeline import guard stopped | 4,697 | 49.145 s | 13 |
| Bench pipeline | Imported, but misleading visual acceptance of floating parts | 8,179 | 84.602 s | 19 |
| Bench contact | All three plans rejected for disconnected geometry | 9,361 | 126.510 s | 17 |
| Bench attachment | Connected 396-triangle, nine-part prefab; visual proportions weak | 11,257 | 84.719 s | 22 |
| Water tank | Connected 148-triangle, three-part prefab; oversized cap | 9,833 | 68.501 s | 22 |

All runs used the existing ModuForgeM5Specialists project, one initial
brief per run, local Qwen3 and Qwen-VL, and no operator task solution or
manual intervention during execution. The importer preserved the active
Built-in rendering pipeline. Actual URP import remains pending. The
automatic visual review overstated the quality of the bench; the
geometric contact check catches the floating parts but does not guarantee
semantic shape quality. Token counts are observed local harness counts,
excluding unreported overhead.

[Exact briefs, environment evidence, mesh plans, receipts and renders](benchmarks/m7-sculta-props-2026-12-28/).
[Integration findings](M7_SCULTA.md).

### M7 Sculta proportion and active URP acceptance — 2026-12-28

| Run | Result | Observed tokens | Router elapsed | Tool calls |
| --- | --- | ---: | ---: | ---: |
| Bench named-axis grid | Invalid intervals and duplicate mirrors | 11,545 | 92.552 s | 17 |
| Bench thinking mode | Four incomplete structured responses | 33,000 | 533.666 s | 17 |
| Bench family | URP import passed; visual material and overlap defects | 8,735 | 87.893 s | 24 |
| Bench refined | Readable connected bench, URP import and local review passed | 8,716 | 70.793 s | 24 |
| Tank refined | URP import passed; wrong base color despite visual verdict | 8,647 | 57.967 s | 24 |
| Tank final | Correct proportions, exact requested palette, URP import and review passed | 8,930 | 42.622 s | 24 |
| Bench final repeat | Same final harness, first-attempt URP and visual pass | 8,918 | 60.100 s | 24 |

Named semantic family options and bounded proportions reduced Qwen3
spatial arithmetic, and role-specific color constraints caught a
false-positive vision result. Both final models were generated, exported,
imported, saved, re-read and rendered unattended through OpenCode with
the configured local Qwen3 and Qwen-VL models. The existing project was
prepared with its existing M5URP3D asset before the briefs. Readback
confirmed Universal Render Pipeline/Lit materials and a clean existing
scene. The two tests cover solid-color parametric prop families only.

[Actual previews, exact briefs and receipts](benchmarks/m7-sculta-urp-2026-12-28/) ·
[Implementation findings](M7_SCULTA.md).

### M7 URP surface-material policy regression — 2026-12-28

The shared material helper was exercised in the existing Unity Editor with
active M5URP3D. An in-memory Standard material was cloned to the exact
`Universal Render Pipeline/Lit` shader, retaining its base texture and
smoothness of 0.37. The helper returned passed=true; no asset or scene was
saved. All 15 framework regression tests passed. This is a targeted tool
verification, distinct from the unattended prop tests above. The older
scene-color assignment, palette transfer and M5 ordinary material creation
routes use the helper; independent end-to-end scene regression evidence
is still required for the broader M7 material audit.

### M7 extended local prototype pipeline and acceptance — 2026-12-28

| Run | Result | Observed tokens | Router elapsed | Tool calls |
| --- | --- | ---: | ---: | ---: |
| Textured bench | UVs/tangents on eight parts, two persistent textures, URP and local review passed | 9,518 | 65.172 s | 25 |
| Scene numeric layout | Rejected out-of-scale layout | 1,718 | 18.848 s | 5 |
| Scene semantic grid | Bake passed; renderer lacked PostProcessData and before/after pixels were identical | 459 | 30.373 s | 10 |
| Scene final | Saved lighting bake and postprocessing passed after renderer repair | 3,153 | 41.368 s | 16 |
| Cottage | Five parts, 184 triangles, exact dimensions, URP and local vision passed | 8,629 | 65.380 s | 24 |
| Compact car | Ten parts, 760 triangles, exact dimensions, URP and local vision passed | 8,879 | 48.966 s | 24 |
| Refinement initial | Linked variant saved but changed preserved lights and did not increase the body bevel | 8,027 | 56.416 s | 18 |
| Refinement scoped | Exactly six mesh overrides, unchanged source and physics settings | 7,780 | 55.582 s | 18 |
| Textured bench repeat | Discovered and reused both existing textures; saved UVs/tangents and manifest | 9,525 | 62.805 s | 27 |
| Environment repeat | Two linked prefabs, twelve lightmapped renderers, grounded/non-overlapping and camera coverage, 383,173 changed pixels | 3,163 | 45.455 s | 16 |
| Occupied output | Rejected before model or tool calls | 0 | 0.000 s | 0 |
| Integrated courtyard | One brief: textured barrel, verified import, cottage reuse, scene assembly, bake and actual postprocessing | 12,112 | 99.901 s | 43 |
| Refinement physics | Actual Play Mode, 180 steps, zero trajectory difference, no runtime errors | — | 6.721 s | — |
| Refinement wired | Linked variant with six changed meshes and one verified inherited reference | 7,777 | 102.637 s | 19 |
| Wired refinement physics | Actual Play Mode, zero trajectory difference, one runtime Rigidbody reference in each instance | — | 13.393 s | — |

Additional independent material audits passed: existing M5 ordinary
material route reached Play Mode with 36,864 visible pixels and no errors;
typed scene color assignment saved an orange URP Lit material; palette
transfer saved twelve matched URP Lit materials after correction of the
dimensional hierarchy matching. Two test scene copies were made before
the material briefs. The BoxCollider/Rigidbody and serialized reference
fixture preparation through OpenCode exposed additional schema and
classification failures. The successful local Qwen3-Coder authoring
receipt verifies live compilation in the existing Editor, and the
final typed wiring receipt confirms the serialized body field. The
wired variant and Play Mode comparison verify actual preservation.

The environment pipeline uses locally generated prototype textures and
readable stylized geometry; visual scores remain bounded and are backed
by measurable checks. Observed token counts exclude unreported provider
overhead. Dashes indicate no token ledger was available for the
deterministic runtime comparison. Historical traces, exact briefs,
model-selected parameters, exports and visual receipts are retained.

[Historical evidence](benchmarks/m7-sculta-pipeline-2026-12-28/) ·
[Implementation and representative acceptance scope](M7_SCULTA.md).


### M7 original orchestration acceptance and repeatability — 2026-12-28

All mixed acceptance briefs ran through OpenCode in the existing
ModuForgeM5Specialists Unity project with Qwen3, Qwen3-Coder and Qwen-VL
and no operator intervention after launch. The operator corrected general
harness code between runs. Exact briefs, model-selected plans, ledgers,
saved contracts and runtime receipts are in the
[historical benchmark](benchmarks/m7-orchestration-2026-12-28/).

| Run | Result | Active router elapsed (s) | Observed tokens | Tool calls |
| --- | --- | ---: | ---: | ---: |
| Planning rejected | Changed follower/reference requirements | 42.244 | 3,898 | 9 |
| Coverage rejected | Missing supplemental specialist tasks | 39.157 | 7,240 | 18 |
| Scene readiness | Placement stopped at unloaded scene | 108.589 | 12,433 | 78 |
| Audio timeout | Saved audio but exceeded probe timeout; no listener | 399.499 | 37,920 | 245 |
| Initial fresh | 14 stages; 22 gameplay checks | 508.174 | 56,908 | 286 |
| Initial repeat | 14 stages; 22 gameplay checks | 518.547 | 38,727 | 299 |
| Pause and resume | 14 stages; 22 gameplay checks; 16 existing fingerprints unchanged | 425.918 | 46,230 | 285 |
| One-tool budget | Safely rejected before output creation | 0.268 | 0 | 1 |
| Shared execution lock | Competing OpenCode request safely rejected | — | — | — |
| Palette audit | Correctly saved yellow material; render verification failed | 352.857 | 33,349 | 149 |
| Final fresh | 15 stages, 59 saved checks, 22/22 gameplay requirements | 451.664 | 38,397 | 309 |
| Final independent repeat | 15 stages, 59 saved checks, 22/22 gameplay requirements | 650.985 | 32,688 | 328 |

The initial successful runs and checkpoint precede the audit correction
for a second explicit material color in the brief. The final fresh and
repeat runs verify the two requested colors independently and configure
lighting before visual verification. The checkpoint controller and
cumulative resource-accounting mechanisms were unchanged by that
correction. The controlled lock holder is a tool-test fixture; the
competing request is an actual OpenCode brief, rejected before routing.
Provider-reported tokens and active router wall time are measured;
the elapsed time spent paused and unreported inference overhead are
excluded. Both final runs stayed within the parent workflow limits and
passed the dependency and single-residency checks. Broad comparisons and
larger unfamiliar workloads are deferred to M8. The representative
technical acceptance passed on 2026-12-28 and received owner approval on 2026-12-29.

[Implementation, fixes and acceptance scope](M7_SCULTA.md#m7-orchestration-status-and-m8-boundary).


### M8.1 initial static 3D asset replacement — 2026-12-29

| Run | Result | Active elapsed (s) | Observed tokens | Tool calls |
| --- | --- | ---: | ---: | ---: |
| Initial | Variant saved; vector receipt serialization failure | 51.380 (last checkpoint) | 303 | 4 |
| First pass | Verified variant, Qwen-VL and Play Mode physics | 154.303 | 4,986 | 48 |
| Dependency receipt | Rejected multiline CLI array before mutation | 20.008 | 305 | 5 |
| Strengthened repeat | Verified root, 64 source/dependency fingerprints, render and physics | 49.401 | 4,983 | 32 |
| Occupied output | Safely rejected before any tool calls | — | 0 | 0 |

Both successful briefs used the existing Unity project, Qwen3 and
Qwen-VL through OpenCode, with no operator intervention after launch.
The final variant preserved all ten replacement meshes, source bounds
and three inherited gameplay components. The 180-step Play Mode physics
comparison recorded zero trajectory difference and one Rigidbody
reference in each instance. The first failed run did not record the
final receipt because of the serialization exception; its figures are
the last durable checkpoint. The test used existing local Sculta
assets; external import, sprite/texture and rig replacement are pending.
[Evidence](benchmarks/m8-asset-replacement-2026-12-29/).


### M8.1 user-supplied GLB discovery and replacement — 2026-12-29

The unattended final run found the supplied car model by filename,
imported it with glTFast, converted the textured surface to URP Lit,
uniformly fit the original bounds, and autonomously corrected a
180-degree heading mismatch based on independent local Qwen-VL
review. The final linked variant passed saved verification and
180 actual physics steps with zero trajectory difference. Three
texture maps, three inherited gameplay components, one Rigidbody
reference per instance and 52 unchanged input/dependency fingerprints
were verified. Active elapsed 81.013 s; observed tokens 9,847; tool
calls 52. Earlier attempts exposed a closed Editor, incompatible
shader, ambiguous multi-image heading judgment and model-unload
timing, all recorded in the
[historical benchmark](benchmarks/m8-glb-replacement-2026-12-29/).
No operator modified the task assets during a run.


### M8.1 scoped replacement acceptance — 2026-12-29

| Run | Result | Active elapsed (s) | Observed tokens | Tool calls |
| --- | --- | ---: | ---: | ---: |
| sprite-null-failure | Rejected/failed | 12.883 | 239 | 7 |
| sprite-frame-name-failure | Rejected/failed | 7.958 | 240 | 7 |
| legacy-frame-failure | Rejected/failed | 19.818 | 240 | 26 |
| legacy-playback-failure | Rejected/failed | 20.737 | 240 | 26 |
| sprite-sheet | Passed | 15.070 | 244 | 26 |
| base-color | Passed | 20.628 | 236 | 26 |
| wrong-map-audit | Failed semantic audit (incorrect normal-map slot); fixture restored | 19.140 | 245 | 26 |
| shared-normal | Passed | 17.114 | 228 | 26 |
| single-sprite | Passed | 14.403 | 202 | 26 |
| base-color-repeat | Passed | 21.324 | 217 | 27 |
| mesh-instance | Passed | 14.238 | 218 | 28 |
| mesh-shared | Passed | 17.920 | 225 | 28 |
| incompatible-map | Expected pre-mutation rejection | 8.561 | 179 | 6 |
| sprite-sheet-repeat | Passed | 13.532 | 226 | 26 |
| metallic-smoothness | Passed | 11.706 | 210 | 27 |
| occlusion | Passed | 13.440 | 208 | 27 |
| emission | Passed | 14.145 | 202 | 27 |
| shared-rollback | Expected runtime rejection; all source fingerprints restored | 14.227 | 193 | 28 |
| legacy-rejected | Expected pre-mutation rejection | 7.600 | 220 | 5 |


The final positive scope covers single sprites, two independent Animator
sprite-sheet runs, five URP material map types, unique scene-instance
replacement and shared prefab propagation for both texture and mesh
replacement. The two car scopes used the verified imported GLB variant
and independently verified actual gravity, resting state and wired body
references. A controlled incompatible shared-prefab fixture triggered
automatic rollback; independent hashes matched all original files.
The owner deferred rigged model compatibility. Original fantasy fixture
images, exact briefs, raw local receipts and negative cases are retained.
[Historical benchmark](benchmarks/m8-scoped-visual-replacement-2026-12-29/).


### M8.1 Humanoid character replacement and locomotion — 2026-12-29

| Run | Outcome | Active elapsed (s) | Observed tokens | Tool calls |
| --- | --- | ---: | ---: | ---: |
| role-failure | Rejected | 17.550 | 417 | 6 |
| root-selection-failure | Rejected | 16.676 | 1,529 | 8 |
| first-functional-pass | Functional pass; preview audit exposed unrelated geometry | 52.180 | 952 | 82 |
| visual-repeat | Passed | 98.040 | 9,634 | 91 |
| incompatible-rig | Expected pre-mutation rejection | 14.502 | 1,486 | 9 |
| final | Passed | 79.472 | 9,582 | 87 |


All rig requests ran unattended through OpenCode with local Qwen3 and,
for the final visual acceptance, Qwen-VL. Both previously Generic
Mixamo imports were normalized into valid isolated Humanoid Avatars.
The final two successful runs passed all four independent clip
deformation checks per character, local visual pose review and actual
third-person gameplay. Idle, Run and Jump states were observed while
the existing gameplay controller moved and jumped. Eighteen input
and dependency fingerprints were unchanged. The negative nonrigged
asset request stopped before any output. [Historical
evidence](benchmarks/m8-humanoid-replacement-2026-12-29/).


### M8.2 local reference-image interpretation — 2026-12-29

| Run | Independent result | Active elapsed (s) | Observed tokens | Tool calls |
| --- | --- | ---: | ---: | ---: |
| initial-parent-failure | Failed | 60.281 | 4,954 | 6 |
| residency-failure | Failed | 20.139 | 0 | 24 |
| side-path | Passed | 89.316 | 7,672 | 12 |
| attachment-failure | Failed | 0.000 | 0 | 0 |
| perspective-bounds-failure | Failed independent bounds gate | 146.458 | 10,021 | 29 |
| perspective-attachment | Passed | 158.450 | 10,065 | 25 |
| side-attachment-repeat | Passed | 72.279 | 7,749 | 28 |
| perspective-path-repeat | Passed | 81.566 | 10,146 | 20 |
| invalid-image | Expected rejection before inference | 0.043 | 0 | 1 |
| original-bytes-repeat | Passed | 61.998 | 7,749 | 25 |
| invalid-image-final | Expected rejection before inference | 0.029 | 0 | 1 |


Independent landmark checks passed the final 2D and 3D runs in
both local path and actual OpenCode attachment modes. The 2D
minimum overlap was 0.9769, with exact RGB samples. The 3D
minimum overlap was 0.7919, with color distance below the
predefined 75 threshold. The final attachment archived the exact
original file bytes; both invalid-image runs used zero model
tokens and no Unity calls. All model-led attempts used Qwen-VL
locally via OpenCode without operator intervention after launch.
The original controlled reference images and independent
benchmark verifier were not passed to the model as expected
answers. The benchmark covers interpretation only; actual asset
modeling and scene reconstruction are later increments.
[Historical evidence](benchmarks/m8-reference-interpretation-2026-12-29/).

### M8.3 reference asset modeling (2026-12-31)

[Historical reference modeling benchmark](benchmarks/m8-reference-modeling-2026-12-31/)
records fresh and repeated 2D and 3D primitives, compound house and table
assets, the image-guided Sculta handoff, asset reuse, invalid input,
and unsuccessful attempts. Model-led authoring ran unattended through
OpenCode and local Qwen3/Qwen-VL. Independent landmark and mesh/support
checks exposed false positive visual verdicts and verified the harness
corrections. Acceptance was approved on 2026-12-31. M8.4 scene
reconstruction remains pending.


### M8.4 initial scene assembly (2026-12-31)

[Initial scene assembly benchmark](benchmarks/m8-reference-assembly-2026-12-31/)
records the unattended 2D and 3D scene creation runs, isolated render
correction, perspective and support-surface fit, repeated acceptance
and objective image comparison. The final 3D repeat passed in 28.503
seconds with 1,689 local-model tokens and 11 tool calls. M8.4 remains
open for compound scenes, reopening verification and bounded corrections.


### M8.4 final representative acceptance (2026-12-31)

[Final report](M8_4_ACCEPTANCE.md) and [historical evidence](benchmarks/m8-reference-assembly-2026-12-31/)
record the final correction repeats, clean scenes, invalid dependency gate
and four successful single-brief image-to-scene runs. The last 3D
path repeat passed in 99.262 seconds with 34,368 recorded local-model
tokens and 79 tool calls. M8.4 was approved on 2026-12-31; M8.5 and
M8.6 remain open.


### M8.5 broader modeling and visual validation (2026-12-31)

[Historical benchmark](benchmarks/m8-broader-modeling-2026-12-31/)
records fresh and repeated arch, shelving and hollow-planter
authoring, native 2D projection, verified normal and packed/occlusion
maps, URP scene baking and six blinded held-out judgments.
All representative requirements passed; owner approval was recorded on 2026-12-31.
[Implementation and acceptance findings](M8_5_MODELING_VALIDATION.md).

### M8.5 failure-trace regression (2026-12-31)

[Regression report](M8_5_REGRESSION_REPORT.md) and [fresh benchmark receipts](benchmarks/m8-regression-2026-12-31/summary.json). Six of six unattended local workflow outcomes matched expectations, including an intentional negative visual case. The 46-test regression suite passed. The six completed receipts record 139.853 seconds, 41,474 local-model tokens and 126 tool calls. One overlapping launch was refused by the execution lock and rerun sequentially. Owner approval was recorded on 2026-12-31.

### M8.6 controlled comparison pilot (2026-12-31)

The first controlled four-arm placement case records two verified outcomes (deterministic assembly and ModuForge), two unsuccessful baseline outcomes, timing, observed token fields, GPU/RAM samples and independent saved-state checks. Earlier instrumentation failures are retained separately. These pilot results establish a reproducible comparison workflow; broader equivalent-quality comparisons and repeatability remain open. See [pilot design and findings](M8_6_COMPARATIVE_VALIDATION.md) and [controlled records](benchmarks/m8-comparative-pilot-controlled-2026-12-31/summary.json).

### M8.6 component wiring and Play Mode comparison (2027-01-01)

[Comparison report](M8_6_COMPARATIVE_VALIDATION.md) records the first five-minute ModuForge timeout, the bounded structured attachment route and automatic process-tree cancellation, and the successful corrected repeat. Deterministic assembly and ModuForge passed all 18 saved checks and actual follow movement, speed and stopping-distance verification. Conventional Qwen timed out and skills-only Qwen returned incorrect CLI/install instructions; both independent verifiers rejected the untouched scenes. [Corrected repeat receipts](benchmarks/m8-comparative-wiring-repeat-2027-01-01/summary.json) and [skills-only receipt](benchmarks/m8-comparative-wiring-skills-2027-01-01/summary.json).
