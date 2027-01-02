# Development roadmap

Version: 0.1 | 2026-12-08 | Living specification

## Planning baseline
The original 24-week schedule is provisional; the addition of M7 requires a new estimate. Reassess after M1 and inspect the previous harness before estimating reuse. Scope: 2.5D Unity prototypes using 3D colored primitives; confirm with user before implementation.

| Milestone | Weeks | Deliverable and exit gate |
|---|---|---|
| Initial Unity interaction proof | Accepted December 8, 2026 | OpenCode loads the Unity skill, finds existing assets, and uses local Qwen3 and Unity MCP to perform and save a prefab placement and simple transforms |
| M0 Research and scope | 1–2 | Prior art, interview plan, supported brief and experiment protocol approved |
| M1 Feasibility and budgets | 3–4 | Local three-model smoke tests, token/VRAM telemetry, bounded search and stop proof |
| M2 Module contracts and discovery | 5–7 | Colocated docs, targeted terminal search, dependency preflight; no catalog |
| M3 Minimal assembly proof | 8–10 | Movement/jump/camera/interaction assembled without new code; repeated runs and missing-module stop |
| M4 Gameplay library | 11–14 | Minimum playable 2D and 3D template sets, shared UI, reusable modules and unattended integration tests |
| M5 Scene prototyping | 15–16 | Specialists build primitive prefabs when needed, set up scene audio playback and mixing, and prototype simple VFX, materials, shaders and animations for the brief |
| M6 Multiagent integration | 17–18 | Verify sequential handoffs across discovery, object prototyping, assembly, audio, VFX and materials, animation, programming and visual review, with memory limits and human acceptance |
| M7 Sculta integration, geometry refinement and orchestration | TBD | Local prototype authoring and refinement, Unity import, scene composition, UV/texturing, URP Lit, lighting/baking/post-processing and visual review; integrate these capabilities with the general game-design and specialist orchestrator, verify dependency-aware routing, checkpoint recovery, cumulative resource limits and unattended mixed acceptance |
| M8 Experimental validation | TBD | Controlled comparative benchmarks across full local workflows, larger unfamiliar briefs, broader geometry and visual quality, repeatability, failure and resource measurements, and external pilot feedback |
| M8.7 Framework self-development bootstrap (P1) | Next after M8.6 approval | Local OpenCode/Qwen capability development, scoped checkpointed implementation, independent verification, persistent resumption and owner-approved promotion |
| M9 Public MVP | TBD | Installable release, examples, tests, docs, results and license review |

## Milestone accepted

The project owner accepted the initial Unity interaction proof on December 8,
2026. Local Qwen3 completed prefab placement, a relative move with rotation,
and absolute placement with a rotation reset on the TubbyNinja fixture.
Read-only Unity checks independently verified the saved results. The
[benchmark record](BENCHMARKS.md#feasibility-assessment) includes failures,
retries, and successful runs.

M1 passed and the project owner approved closure on 2026-12-13. The
[unattended acceptance suite](BENCHMARKS.md#background-compilation-and-clean-m1-retest)
passed all 12 stages, and a separate probe confirmed background
compilation. M2 passed and the project owner approved closure on 2026-12-14.
The [acceptance replay](BENCHMARKS.md#m2-colocated-contract-acceptance-replay)
verified the saved Level 1 contract and a disposable scene copy. Missing
and incompatible bindings blocked both negative cases before mutation.

M3 assembled a blank disposable TubbyNinja scene from existing movement,
camera and interaction assets, verified the saved assembly and Play Mode
interaction, and repeated the run from a fresh destination. The missing
dependency stopped before any write. The project owner approved M3 closure on 2026-12-14. See the [final benchmark](BENCHMARKS.md#m3-visible-prototype-colliders).

## M4 reference scope

M4 develops reusable ModuForge gameplay modules from scratch. Use
TubbyNinja only to run fixtures. Do not derive module implementations
or architecture from its project-owned scripts, assets, or scenes.
CharacterEditorPackage and JMO Assets are the only approved reference
packages installed in that playground. Review only the relevant
parts of each package. Earlier M1–M3 results remain harness benchmark
evidence.

M4 uses the [shared library layout](../packages/README.md) to group
2D and 3D modules by gameplay, effects, and UI. Add more specific
category folders as modules are developed.

The [M4 prototype baselines](M4_PROTOTYPE_BASELINES.md) define the
minimum playable 2D and 3D template sets, shared UI, and acceptance
checks. Both templates now pass clean assembly and Play Mode repeats
through the deterministic Unity router. The missing-controller and
existing-destination checks block writes at preflight. The focused camera-orbit and pickup-effect checks passed through both
the router and local OpenCode. M4 evidence is ready for project owner
approval.
[M4 router benchmark](BENCHMARKS.md#m4-blank-prototype-router)
[Orbit and effects benchmark](BENCHMARKS.md#m4-camera-orbit-and-pickup-effects)
[Unattended OpenCode acceptance](BENCHMARKS.md#m4-unattended-opencode-acceptance)

## Next milestones

| Order | Deliverable | Exit criteria |
|---|---|---|
| 1 · M1 | **Core Editor operations.** Test existing-script attachment, serialized component reference assignment, and the proven placement and transform operations on resettable fixtures. Use local Qwen3 with typed Unity tools and inspect saved results independently. | Every supported case in the agreed matrix passes from a clean fixture without operator correction, generated scripts, or unintended edits. Negative cases stop without mutation. See the [core operations gate](#core-operations-gate). |
| 2 · M1 | **Local Editor verifier.** Capture the baseline and expected outcome outside the agent session. After OpenCode finishes, use a fresh read-only Unity query to check scene or prefab identity, target object, pose or component and reference values, preservation of untouched values, and save state. | Correct transform, attachment, and reference fixtures pass. Wrong values, wrong or missing objects, and unsaved changes fail. Unavailable or ambiguous evidence is reported explicitly. Verification emits structured results, runs without model calls, and requires no observer to judge the geometry. |
| 3 · M1 | **Repeatable runs and cost measurement.** Reset disposable fixtures between runs. Capture starting state, versions, model digest, cold or warm state, tool outcomes, tokens, elapsed time, retries, and operator effort. | Run the same brief and verifier with direct Qwen3 assembly, Qwen3 orchestration, and a separately timed deterministic baseline. Include failures in the results. Report success rates and wall time and tokens per verified task. Use the pilot to set quantitative acceptance thresholds. |
| 4 · M2 | **Minimal module contracts and preflight.** Use existing movement, camera, and one interaction component, with colocated documentation and bounded filesystem discovery. Define the smallest contract required for typed assembly. | A supported fixture resolves its dependencies and reaches assembly. Missing or incompatible fixtures stop before scene mutation, with evidence explaining the block. |
| 5 · M3 | **One playable assembly slice.** Wire the validated components into a disposable Unity scene using existing assets and recipes. | Verify saved references and hierarchy, clean compilation, and one focused Play Mode interaction. Repeat the run from a clean fixture and present the evidence for human acceptance. |

### M2 fixtures and autonomous acceptance

Use the existing TubbyNinja assets and scripts for discovery and reuse
benchmarks. Use Level 1 as a read-only baseline. Run tests that need to
write scene state on a disposable copy and verify that the original scene
and its referenced assets are unchanged. Confirm the scene path through
Unity before running a Level 1 test.

Discover third-party candidates under `Assets/JMO Assets` using the same
bounded search as project-owned assets. Inspect the selected candidate's
components, serialized references, and relevant project dependencies.
Record evidence for a supported candidate and for a missing or incompatible
dependency that blocks assembly before any write. Package files are
read-only inputs to these tests.

Include `Assets/CharacterEditorPackage` in the discovery matrix. Run two
read-only OpenCode briefs scoped to that folder. Give the agent the
behaviors below and keep exact filenames in the benchmark expectations.

| Discovery brief | Evidence required |
|---|---|
| Find an existing moving platform or moving level object and explain how to reuse it. | Report the prefab and the script that actually drives its motion. Inspect the attached component types and required references. A static one-way platform alone does not satisfy this brief. Candidate paths include `Prefabs/LevelObjects/MovingTuningFork.prefab` and scripts such as `Code/Game/DemoObjects/Mover.cs`. Verify any link between them in Unity. |
| Find an existing character ability for double jump or wall running and explain how to reuse it. | Report the ability prefab, exact script type, exposed configuration, and any required character host or physics dependencies. Candidate paths include `Prefabs/AbilityModules/DefaultPlayer/DefaultDoubleJumpModule.prefab` and `Prefabs/AbilityModules/DefaultPlayer/DefaultWallRunModule.prefab`. Verify the selected prefab's actual script binding and host compatibility. |

For each brief, record the discovery and Unity inspection receipts and
confirm that the selected package assets and Level 1 were unchanged.
If host compatibility cannot be verified, report the missing evidence
and block assembly.

Run acceptance from the normal OpenCode entry point with local models.
Provide the task brief, starting fixture, and acceptance criteria. The
harness must discover, inspect, check compatibility, route, and verify
the result without operator intervention after launch or any paid API.
Skills, scripts, gates, and routing must work through that same entry
point. Record the evidence and stop on a failed gate. Human approval
closes the milestone after the run.

The [first read-only discovery pilot](BENCHMARKS.md#m2-read-only-jmo-discovery)
verified JMO component checks through local OpenCode and confirmed Level 1's
scene asset. Start the Level 1 contract with the existing Character motor,
`CameraController` and `LevelExit`. Check the scene's actual bindings,
including the camera's tagged Player and serialized target, and the exit's
trigger collider and `LevelRunSession` reference.

The [colocated contract replay](BENCHMARKS.md#m2-colocated-contract-acceptance-replay)
passed through normal local OpenCode. The supported scene passed
preflight and verification on a disposable copy. A missing camera
target and an incompatible target both stopped before any write.
The project owner approved M2 closure on 2026-12-14.

### M2 project kickoff

For a new game implementation, the Unity orchestrator collects the game
dimensions, camera perspective or controller, genre and core loop, and
variants that affect implementation. Examples include multiplayer, input
methods, and procedural versus fixed levels. Reuse decisions already in
the brief or recent kickoff replies, and ask only about missing decisions.
The kickoff receipt confirms scope without dispatching Unity work. As of 2026-12-27 every new game also requires the [mandatory game design foundation](GAME_DESIGN_REQUIREMENTS.md). A local Qwen3 game-design specialist assists with the GDD and acceptance criteria. The game-design evidence gate must cover each approved mechanic and player-action feedback before acceptance. On 2026-12-28 the representative approved 2D game-design workflow passed 22 runtime requirements and 59 saved checks, with both earlier 2D and 3D regressions passing. See [end-to-end evidence](benchmarks/game-design-end-to-end-2026-12-28/). Broader design recipes remain an M7 integration increment; include comparative design completeness and behavior results in M8.
Maintaining an existing project or running a discovery benchmark does not
invoke kickoff. Verify unanswered, partly answered, and complete briefs,
plus an existing-project control through the normal OpenCode entry point.

### M2 acceptance for generated scripts

For all new scripts from the Unity programmer specialist, make gameplay
and design parameters editable in the Inspector wherever Unity
serialization supports it. Prefer private `[SerializeField]` fields with
clear names and sensible defaults for values such as speeds, threshold
distances, durations, and counts. Use descriptive named constants for
meaningful fixed values where appropriate.

When testing the programmer specialist, use a disposable fixture for a
representative component with a tunable speed and distance threshold.
Verify that both fields appear in the
Inspector, that overrides persist after save and reload, and that changing
them affects behavior. Review the generated source for descriptive names
on fixed values that carry domain meaning.

Keep Qwen3 as the default model for these tooling tasks. Continue Coder
cold-start and script-generation checks separately. Introduce Qwen3-VL when a
fixture has a visual acceptance criterion. M0 market interviews and prior-art
research can proceed independently. Reassess the schedule after the
repeatability results.

## Core operations gate

Use disposable scene and prefab fixtures that start from a known state. Give
the model the task and target names. Use reusable Unity tools for discovery,
inspection, and edits. Check the persisted result independently with read-only
Unity inspection before building the automatic verifier.

| Scenario | What a pass requires |
| --- | --- |
| Attach an existing script to a prefab | Add exactly one instance of the requested existing MonoBehaviour to the intended GameObject in the prefab asset. The asset reopens with the correct component and script reference, with existing components and child hierarchy preserved. |
| Fill empty Inspector references | Assign each specified GameObject or component to the named serialized field on the exact scene instance. Check field type and object identity, including when similarly named objects exist. Save and reopen the scene to confirm persistence. Preserve other fields and avoid applying instance overrides back to the prefab asset. |
| Repeat placement and transform operations | Preserve the prefab link, coordinate-space intent, and untouched pose values. Repeating a state-setting request must avoid duplicate instances. |
| Reject unsupported or ambiguous requests | A missing script, incompatible component type, ambiguous target, or invalid asset-to-scene reference must stop before mutation and produce a clear explanation. |

Start with three clean runs per supported case as a feasibility gate. Require
all runs to pass and retain each failure and retry in the record. An expected
safe stop on a negative case counts as a pass. A successful tool response,
a model claim, or an unsaved in-memory change does not establish completion.
The gate applies to the defined fixtures. Broader reliability remains a
separate benchmark question.

## M5 specialist: object prototyping

When a brief calls for an object, search the project for a suitable existing
asset first. If discovery finds a match, hand it directly to assembly. If no
suitable asset exists and a placeholder is in scope, the orchestrator can
delegate to an object prototyping specialist. If the brief needs finished art
or new gameplay behavior, resolve that scope separately before proceeding.

The specialist interprets the object's silhouette, scale, parts, and colors.
It uses reusable Unity tools to compose named primitives, set their local
transforms, assign a subject-appropriate palette to every visible part, and save the hierarchy as a reusable prefab
with a suitable root pivot. For example, a greybox monkey could use spheres
for its head, ears, and hands, with scaled primitives for its torso, limbs,
and tail. The brief drives the composition. The harness supplies the same
primitive and prefab operations for any supported object.

After validating the saved prefab, the specialist returns its asset path,
scale and pivot, material assignments, and any unresolved constraints. The
orchestrator then hands that evidence and the original scene placement
criteria to the assembly specialist. Assembly instantiates the linked prefab,
applies its scene transform, and saves the scene named in the brief.

**Object prototyping exit gate:** A missing-asset brief produces a recognizable primitive
prefab with the expected scale and colors. Reopening it preserves its
hierarchy and material references. The assembly specialist places one linked
instance in the intended scene and saves it. A matching-asset fixture shows
that discovery bypasses prototyping. Failed validation stops the handoff.
This is planned work after the core Editor operations and minimal assembly
milestones.

The first integration brief has the form
`Place a prototype named Monkey in Assets/M5MissingPrefab.unity at (2, 0, -3). Use a recognizable stylized monkey with a natural illustration palette and color every visible part. Simple primitives are fine.`
The target scene must be open and saved. An exact prefab-name match
bypasses design. If no match exists, the local specialist supplies part
names, primitive shapes, sizes, colors, and parent-relative attachment
points. Before layout, the design selects a body plan such as biped,
quadruped, bird, or serpentine. The harness resolves anchors and mirrored
pairs into transforms. A head and nose stay on the centerline, with one
snout or muzzle allowed per generated creature.
Unity saves the prefab
and its materials, verifies each saved color and the ground pivot, then
places one linked instance after visual approval. Unity renders front,
three-quarter and rear views for local Qwen3-VL to check recognition,
landmark visibility, coherence and palette. A rejection stops placement.
Simplified geometry still requires a palette that fits the subject.

A shared-grid option also supports biped and quadruped body regions in
`packages/com.moduforge.prototyping/PrototypeGrids/`. These templates define named volumes in cell units
and selectable proportion profiles. From one Qwen design, the harness
creates a 3D primitive prefab and a side-view prefab of individually
colored SpriteRenderers. Both use the same resolved part centers and
dimensions. The side view projects Z into horizontal X and preserves Y
relative to the ground, with the nearer limbs drawn over the farther
limbs. Qwen3-VL reviews each dimensional variant for recognizability,
proportions, and palette before placement.

### Shared object template expansion

Both the quadruped dog and biped monkey passed paired 3D and side-view
generation and review. The biped retest includes optional landmarks,
a staggered stance, and depth tint for clearer paired limbs. Extend this foundation in reusable structural families before
expanding the scene specialists.

| Family | Representative objects | Required structure |
| --- | --- | --- |
| Biped | Human, monkey, robot | Upright torso, head, paired limbs and ground pivot |
| Quadruped | Dog, cow, pig, horse | Horizontal torso, distinct leg pairs, head and tail attachment |
| Avian and serpentine | Bird, chicken, snake | Body-plan-specific silhouettes, wings or continuous body |
| Vehicle | Car, truck, bus | Chassis, bodywork, wheel placement, ground clearance |
| Building | House, shop, warehouse | Foundation, walls, roof, openings and stable footprint |
| Vegetation | Tree, bush, cactus | Root pivot, trunk or stem, crown or branches |
| Furniture and environmental props | Chair, table, bench, crate, barrel, rock, fence | Support or contact geometry and subject-specific silhouette |

Keep these templates global. Qwen selects the appropriate family and
parameters, then chooses parts, shapes and colors within its structural
constraints. Unfamiliar objects may compose existing templates or propose
a new grid subject to the same validation. Use each grid for both 3D
and 2D side-view projections. Each family requires independent
unattended tests, saved prefab checks, and actual renders evaluated by
local Qwen3-VL before acceptance. Reuse cases must bypass generation.

Representative car, house, tree, chair, barrel, bird and snake pairs
passed the shared-grid workflow, in addition to the biped and
quadruped pilots. The existing car pair was reused across projects,
with matching projection verified and its source file hashes preserved.
Broader variants and unfamiliar-object composition remain research
extensions beyond the representative acceptance set.

## M5 specialists: scene audio and VFX

The orchestrator extracts scene-specific audio and VFX requirements from the
brief, including the target scene, event or playback trigger, and acceptance
criteria. It delegates only the relevant work. Discovery checks for reusable
clips, event hooks, mixer groups, and effect assets. Each specialist receives
the confirmed dependencies and returns the saved scene or asset paths,
configured references, and verification evidence.

| Specialist | Scene prototyping scope | Exit criteria |
| --- | --- | --- |
| Sound designer | Select existing clips and set up playback for sound effects, ambience, or background music. Reuse existing event hooks and configure looping, spatial settings, and timing where requested. | The specified cue plays once or loops as requested when triggered in the intended scene. Missing clips or triggers are reported before unsupported wiring. |
| Sound mixing specialist | Route audio sources to existing mixer groups or approved prototype groups. Set music, ambience, and effects balances and configure snapshots when requested. | Routing, mute behavior, and levels are verified in the saved scene and through a focused playback check. |
| VFX and material specialist | Reuse effects, materials, and shaders. Update material parameters and renderer assignments. When the brief calls for a new effect, prototype it with particles or a small compatible shader or Shader Graph. | The saved renderer uses the intended material, new or changed shaders compile in the target pipeline, and effects appear at the right place and time in a focused Play Mode check. |

When steps depend on one another, the orchestrator waits for assembly to
confirm scene objects and event hooks, then hands off playback setup before
mixing. The VFX specialist receives the same confirmed scene and its relevant
triggers. Verify the saved references and playback in the final scene before
accepting the milestone. This stage reuses existing audio assets and keeps
effects at prototype scope.

## M5 specialization: materials and shaders

Start with a combined VFX and material specialist. The orchestrator can send
material-only tasks, such as updating a character's surface color, or a
combined effect task, such as a pulsing emissive material on an interaction
indicator. Discovery checks the project's render pipeline and finds reusable
materials, shaders, graphs, renderers, and effects before authoring assets.

The specialist can adjust material parameters, assign materials to the
intended renderer, modify an in-scope shader or graph, or create a small
prototype shader for a requested effect. Favor existing shader properties
or Shader Graph where they support the brief. When a material is shared,
inspect its usages and preserve unrelated renderers. If an effect needs scene
wiring, return the shader and material paths, property or trigger requirements,
and visual evidence to the orchestrator for the appropriate handoff.

**Material and shader exit gate:** Verify one saved material update and one
simple shader-driven effect. Confirm the intended renderer and material
bindings, shader compilation in the fixture's render pipeline, and visible
behavior in the scene or Play Mode. Confirm unrelated material users are
preserved. Revisit a separate shader specialist if shader authoring becomes
a distinct workflow during testing.

## M5 specialist: animation

The orchestrator passes the animation specialist the target object, requested
motion, trigger or loop, and acceptance criteria from the brief. Discovery
checks for reusable clips, rigs, Animator Controllers, and playback hooks.
The specialist reuses suitable assets or authors simple keyframed Unity clips
with reusable Editor tools. Early fixtures cover motions such as an idle
bounce, door opening, or prop movement. Character motion uses an existing
compatible rig when the brief calls for one.

The specialist returns the saved clip, its binding and controller references
where applicable, and the observed playback result. If the animation depends
on an assembled object or gameplay trigger, the orchestrator waits until
that dependency is verified before handing off the work. A focused Play Mode
check confirms the intended target, timing, trigger or loop, and saved
references. State transitions are checked when the brief requires them.

**Animation exit gate:** The local model can repeatedly create or adapt a
simple clip, bind it to the intended object, and verify playback. Once that
gate passes, evaluate optional polish such as easing, timing, poses, or
transition blending in a separate fixture. Use playback inspection and human
review for the polish assessment.

## M7 remaining orchestration acceptance

The Sculta milestone was inserted on 2026-12-27. In the roadmap immediately
before the insertion (commit `1ce9ff7`), M6 covered multi-agent integration,
M7 covered experimental validation and M8 covered public MVP. The original
experimental validation and public MVP become M8 and M9 respectively.
The inserted M7 also has its own cross-specialist orchestration gate
in [M7.6](M7_SCULTA.md#development-and-acceptance-plan); it must preserve
the M6 orchestration guarantees.

Representative M7 asset, refinement, visual, physics and URP environment
tests have passed. The integrated courtyard brief verified an explicitly
ordered geometry-to-environment handoff. The general orchestration gate has now passed the following focused checks.
M7 passed and was approved by the project owner on 2026-12-29. See the [orchestration benchmark](benchmarks/m7-orchestration-2026-12-28/).

| Requirement | Passed representative acceptance |
| --- | --- |
| Intent and dependency planning | Derive a dependency graph from one natural game brief without an operator-provided sequence. Identify needed design, discovery, reuse, programming, assembly, Sculta, visual, audio/VFX/animation and verification stages according to the requested scope. Reuse validated assets before creating new ones. |
| Cross-specialist execution | Run a supported playable prototype combining the prior M6 specialist workflow and the new M7 Sculta, material and environment capabilities. Complete the applicable mandatory game-design foundation and actual gameplay requirements. Prove the appropriate local models are selected and downstream stages wait for verified dependencies. |
| Checkpoint and failure recovery | Pause or interrupt a mixed run after a verified Sculta/import boundary, resume through the actual OpenCode entry point, verify existing asset fingerprints and avoid duplicate generation. Reject unsupported or failed dependencies and prevent dependent mutations. |
| Cumulative resource control | Verify a parent-level elapsed-time, token and tool budget across both existing and new specialist phases, including local model swaps and verification. Enforce one resident model and the shared execution lock during the integrated run; demonstrate safe contention and budget-exhaustion behavior. |
| Unattended acceptance | Obtain evidence from one fresh mixed brief and a separate repeat, with no operator intervention after launch. Record model routing, handoffs, runtime checks, checkpoints, failures and the actual observed cost. |

The final fresh and repeat runs passed 15/15 stages, 59 saved checks and
22/22 game-design requirements each. A separate verified Sculta checkpoint
resumed successfully; resource-exhaustion and shared-lock rejection passed.
The project owner approved closure on 2026-12-29. Broader stress testing belongs in M8.

## M8 experimental validation

M8 preserves the original experimental-validation milestone. Its objective
is to determine whether the complete local ModuForge orchestration and
assembly workflow improves prototype production at equivalent quality,
including cases requiring human guidance. Follow the [research
questions](RESEARCH.md) and [benchmark protocol](BENCHMARKS.md).

| Workstream | Required evidence |
| --- | --- |
| Orchestration and comparison | Compare the four existing experimental arms: conventional local Qwen coding, local models with skills only, deterministic modular assembly without AI, and ModuForge. Compare specialist routing accuracy, dependency failures, reuse rates, full-brief completion, handoff overhead and human effort at equivalent acceptance. |
| Unfamiliar modeling and refinement | Expand supported parametric families, complex geometry, Boolean and organic details, UV mapping, texture maps, material quality and refinement of unfamiliar assets. Benchmark 2D/3D compatibility when applicable. |
| Reference-image scene reconstruction | Accept a user-provided local image or OpenCode attachment alongside the scene brief. Route image interpretation to local Qwen-VL, produce a validated spatial and visual specification, select 2D or 3D reconstruction specialists, reuse visually matching assets, route missing or mismatched geometry to the modeling and surface skills using object crops and proportion specifications, verify assets individually before assembly, and compare a matching-camera render against the reference with bounded specialist corrections. See [image-guided scene workflow](M8_IMAGE_REFERENCE.md). |
| Asset replacement and visual upgrades | Replace existing prototype meshes, model hierarchies, sprites and textures with compatible project assets or user-supplied local imports, preserving the requested prefab or scene scope, gameplay components, references, pivots, scale, materials and animation compatibility. Verify saved assets, rendered comparisons and relevant Play Mode behavior. See [asset replacement workflow](M8_ASSET_REPLACEMENT.md). |
| Visual and scene quality | Evaluate lighting setups, baking, postprocessing, texture and material variety. Measure false-positive and false-negative Qwen-VL judgments against observable geometry and human evaluation. Preserve prototype-quality acceptance tolerances. |
| Repeatability and resilience | Use repeated fresh and out-of-distribution briefs, incompatible and missing dependencies, interruption/recovery, or resource contention. Measure success and failure rates, correction loops, checkpoint reuse, and cold/warm model switching. |
| Cost and performance | Record total tokens, elapsed time, peak VRAM/RAM, estimated energy, build/runtime results, module authoring and maintenance effort, and actual human effort. Report unavailable measurements; compare equivalent outputs. |
| External pilot | Collect independent developer feedback where available on usability and development outcomes. Record evidence and limitations, sample sizes and uncertainty; obtain owner approval before public MVP. |

M8.1 representative asset replacement acceptance is complete and ready for owner approval, including the user-supplied Mixamo rigged characters. See [M8.1 findings](M8_ASSET_REPLACEMENT.md). M8.2 reference-image input and local scene interpretation have passed representative acceptance. M8.3 representative asset modeling acceptance passed and was approved on 2026-12-31. The next implementation increment is reference-driven scene assembly.

### M8 development sequence

| Increment | Scope and acceptance |
| --- | --- |
| M8.1 Asset replacement | Representative acceptance passed: static and external GLB models, sprites/Animator sprite sheets, five URP material map types, scene and shared prefab scope, rollback, and Humanoid retargeting with actual gameplay. |
| M8.2 Reference-image interpretation | Passed: local paths and actual OpenCode image attachments, typed scene/object specifications and crops, uncalibrated-scale disclosure, independent 2D/3D landmark checks, fresh repeats and invalid-input rejection. |
| M8.3 Image-guided asset modeling | Representative acceptance approved 2026-12-31: matching prefab reuse, native 2D/3D primitive and compound modeling, Sculta handoff, URP Lit, asset-level Qwen-VL and independent geometry/landmark checks, bounded repairs and fresh repeats. |
| M8.4 Reference-driven scene assembly | Representative acceptance approved 2026-12-31: single-brief 2D/3D local-path and attachment reconstruction and repeats, compound scenes, saved-scene verification, automatic geometry/material/camera/placement/lighting correction and invalid dependency rejection. See [final M8.4 report](M8_4_ACCEPTANCE.md). |
| M8.5 Broader modeling and visual validation | Representative acceptance approved 2026-12-31: three new functional modeling families, 2D projections, normal/packed/occlusion map authoring, URP baked lighting, source preservation and six blinded held-out judgments with independent geometry checks. See [M8.5 plan and calibration](M8_5_MODELING_VALIDATION.md). |
| M8.6 Controlled experimental validation | In progress: four-arm placement and component wiring comparisons completed with independent saved-state and Play Mode checks, sampled host resources and a verified structured attachment timeout fix. Expand programming and full gameplay tasks, repeatability, cold/warm conditions and feedback. See [M8.6 comparative validation](M8_6_COMPARATIVE_VALIDATION.md). |

Freeze the M8.1 acceptance baseline and record harness revisions for
subsequent comparative runs. Preserve original research acceptance
requirements and the user-designated Unity project throughout.

The same designated Unity project is used for development and acceptance
unless the owner explicitly requests another project. Isolate comparable
trials in saved scenes or approved fixtures. Use OpenCode, local Qwen3,
Qwen3-Coder and Qwen3-VL and the existing authorized tools; no paid inference
or external generative asset service is required.

## M8.7 / P1 — controlled local framework self-development

**Owner priority, 2027-01-02.** Finish and obtain approval for the current M8.6 comparison before starting this milestone. Self-development is the immediate next implementation item, ahead of M9 public MVP release and every other new capability. The detailed requirements and research references are in the [owner's future capability roadmap](Model_Forge_Post_MVP_Roadmap.md#16-controlled-framework-self-development-and-research-subsystem).

The goal is to allow routine improvements to ModuForge itself using OpenCode, local Qwen3, Qwen3-Coder and Qwen-VL where relevant, even when Codex or GPT is unavailable. Reuse the existing local harness first. Keep framework development distinct from game production and the released stable runtime. Use the existing framework development directory with a known-good checkpoint and separate protected stable runtime; no mandatory per-agent Git branches, worktrees or cloned Unity projects. Owner approval governs scope and promotion. Candidate code cannot weaken the supervisor, change its own approval gates or declare its own tests passed.

| Bootstrap increment | Acceptance evidence |
| --- | --- |
| Baseline and capability intake | Freeze the approved M8.6 baseline, inventory actual local tools and define a bounded capability contract, affected files, dependencies, limits and observable acceptance checks. |
| Research and planning | Local Qwen discovers current code before planning; authorize bounded retrieval of primary sources, repository documentation and literature as needed, record citations, versions, licensing and alternatives. Treat retrieved content as untrusted. |
| Scoped source implementation | Local Qwen-Coder edits only approved files in the existing development directory with a checkpoint; reusable changes and meaningful tests are inspectable. |
| Independent tests and bounded repair | Stable supervisor independently executes checks, retains failed evidence, supplies measured diagnostics, and permits bounded correction before acceptance. |
| Persistence, recovery and resource bounds | Resume an interrupted development task from recorded state without mandatory paid inference. Enforce one model resident, cumulative limits, ownership and scope. |
| Review, promotion and rollback | Produce a diff, tests and benchmark report for owner review. Require explicit approval before stable promotion; demonstrate a recovery/rollback path and a smoke test. |

Representative exit gate: an actual capability request completes through local research, implementation, independent verification and a reviewable promotion candidate with no required GPT/Codex involvement. Record at least one failed/recovered or rejected candidate and a resumed task. Keep broader production features and infrastructure deferred until the minimum bootstrap works. The current milestone remains M8.6; no P1 implementation is claimed yet.

## Future development after the bootstrap and public MVP

The [owner's post-MVP roadmap](Model_Forge_Post_MVP_Roadmap.md#18-post-mvp-implementation-roadmap) is the detailed specification. P1 is pulled forward to M8.7 by the owner's priority decision. Preserve M9 public MVP delivery as its own release gate, then plan the following capability work using the validated local self-development loop. Dependencies and acceptance must be audited before implementation; planned integrations are not present capabilities.

| Phase | Scope | Representative exit evidence |
| --- | --- | --- |
| P2 | Centralized tool configuration and resource orchestration | User-editable validated tool registry, resource-aware sequential execution, durable handoffs and recovery. |
| P3 | Production expertise, Unity tooling and game design | Discoverable expertise, player psychology, mechanics, level design and testable design contracts; reviewed playable graybox. |
| P4 | Graphics quality | Original materials, mesh detail, UV and texture treatment, lighting, baking, reflection and postprocessing; comparative rendered checks. |
| P5 | Unity-native animation core | Twelve animation principles, editable native clips, curves, rigs, controllers and components across 2D/3D and non-character domains; objective and artistic QA. External animation repositories are research references only. |
| P6 | Physics, game feel and sound design | Contacts, movement, constraints, timestep stress, responsive feedback, local audio cues and mixing. |
| P7 | Local ComfyUI production automation | Approved versioned workflows, provenance, Sculta compatibility, mesh and texture integration, measured resource limits. |
| P8 | Explicit-request rigging and HY-Motion exceptions | Opt-in ComfyUI auto-rig/HY-Motion, retargeting and editable Unity motion; negative tests proving neither starts automatically. |
| P9 | Multimodal refinement and human playtesting | Local Qwen-VL, telemetry, bounded corrections, human feedback and persistent decisions. |
| P10 | LAN cooperation | Optional shared project directory, multiple local orchestrators with non-overlapping ownership, one Unity Editor host, recovery and measured two-node comparison when hardware is available. |
| P11 | Vertical slice quality | Integrate gameplay, visuals, animation, physics, sound, UI and feedback into a reviewed playable slice. |
| P12 | Authentic promotional media | Unity gameplay capture, optional Blender marketing editing and compositing, audio and export QA. |
| P13 | Scientific evaluation and consolidation | Repeated comparative experiments, reproducibility, quality, cost and distributed/self-development evidence. |
| P14 | Continuous controlled improvements | Use P1 throughout subsequent phases; independently validate, review and promote requested capabilities. |

The future capability plan expands earlier MVP non-goals only after their relevant approved phase. Local inference remains mandatory for normal operation, paid inference is never a dependency, and external tool integration is subject to the owner's explicit scope and license review. Sculta remains the procedural geometry backend, Unity the gameplay engine and native animation authoring environment. Local ComfyUI asset production and optional Blender media post-production are future capabilities, with the specific external animation exceptions restricted to explicit user requests. The owner remains the final quality and release authority.

## MVP deliverables
OpenCode harness/configuration, deterministic controller and tools, Unity packages, recipes, colored greybox generator, example briefs, three editable prototypes/builds, test evidence, benchmark report and installation guide. Include the verified procedural Sculta geometry workflow. Image-model-generated art and fine-tuning remain outside the MVP. The research source is public under MIT. Review dependency licenses before packaging an MVP. Donations remain optional.

## Tracking template
For each milestone record owner, status, dependencies, acceptance criteria, evidence paths, actual effort, blockers and user approval. The initial Unity interaction proof is accepted. M0 has a draft research scope and experiment protocol. M1 passed the unattended acceptance suite and the project owner approved closure on 2026-12-13. The fixture results, verifier checks, controlled repeatability and resource measurements, and visual-model smoke test are recorded. M2 passed and was approved on 2026-12-14. M3 passed the agreed acceptance replay and was approved on 2026-12-14. M4 has unattended integration evidence ready for owner acceptance. M5 passed the representative specialist gates, single-package migration, URP runtime validation, and independent Music/SFX bus validation. The project owner approved closure on 2026-12-22. M6 passed two unattended mixed-specialist acceptance runs, representative automatic runtime correction, checkpoint recovery and resource-limit checks. The project owner approved closure on 2026-12-27. See [M6 integration](M6_INTEGRATION.md). M7 Sculta integration and the original orchestration acceptance have passing representative evidence, including independent fresh/repeat runs, checkpoint recovery and resource-control checks, and were approved by the project owner on 2026-12-29. M8.6 experimental validation is in progress; M8.7/P1 self-development starts immediately after its approval, followed by M9 public MVP release. See [M7 evidence and scope](M7_SCULTA.md).

## OpenCode installation evidence

On December 8, 2026, OpenCode 2.0.24 and local Ollama Qwen3 (model ID
`500a1f067a9f`) loaded the Unity skill pinned at `fa46de8591a2e9be4be75de54fb1fe7ca0e8f802`.
The headless tool trace returned the existing WallRun script and prefab and a
`ready` response from TubbyNinja through Unity CLI and Pipeline 1.0.1 on Unity
6000.6.3f1. The prefab's serialized script GUID matched the script metadata.
Repeated direct discovery returned the same paths. Missing and invalid search
inputs were exercised. This was a read-only smoke test. Model-led tests start from a fresh fixture and give the local model the task brief and general harness tools. Model-led [prefab placement and simple transforms](BENCHMARKS.md#feasibility-assessment) have passed on the TubbyNinja fixture. Broader assembly and controlled benchmark runs remain pending.

### M5 package and rendering policy

All explicitly requested new Unity projects use URP with the appropriate renderer. All ModuForge-owned Unity modules, including M4 gameplay and M5 reusable assets and grid templates, share one `com.moduforge.prototyping` package. New prototype prefabs live under `Assets/ModuForge/Prototypes`. Existing project assets retain their paths.
