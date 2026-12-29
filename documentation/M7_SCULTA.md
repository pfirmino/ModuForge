# M7 — Sculta integration and geometry refinement

Status: representative M7 acceptance passed on 2026-12-28 and the project owner approved closure on 2026-12-29. Modeling, refinement, URP environment, mixed-specialist orchestration, repeatability, checkpoint recovery and cumulative resource-control evidence passed.

## Research objective

Extend the local ModuForge prototype pipeline with declarative procedural
3D modeling and geometry polish. The earlier M5 primitive and grid workflows
remain the normal way to block out playable objects. Sculta is an additional
option when the brief requires a more refined prop or geometry, particularly
environment assets, architectural parts, furniture, tools and industrial
objects. Keep existing validated assets and mechanics reusable.

Sculta is a headless polyhedral modeling engine with a native CLI, MCP
server, declarative modeling language, mesh inspection and rendering tools.
It runs locally. Upstream is distributed under GPL-3.0; keep it as a
separately installed executable and review applicable distribution
obligations before shipping the MVP. The ModuForge code remains MIT.
Source and release: [Sculta repository](https://github.com/wrong-nebula/sculta)
and [v0.5.1](https://github.com/wrong-nebula/sculta/releases/tag/v0.5.1).

## Installation and first tool proof

The Linux x86-64 native v0.5.1 archive was downloaded and checked against
the GitHub release API SHA-256 digest
`21dab1a66b001a521b266c1b82877d50501f5e684f0ff15185d5ae989104d10d`.
Both `sculta` and `sculta-mcp` were installed to `~/.local/bin`,
already on the workstation PATH. The CLI reported version 0.5.1 and
`sculta doctor --json` reported a healthy native installation.

A tool-only installation smoke test authored a beveled colored block in
a temporary workbench. Strict evaluation exported GLB and a 512×512 PNG;
the exported mesh reinspection reported 28 triangles, watertight geometry,
consistent winding, zero boundary or non-manifold edges, zero degenerate
faces and dimensions 1 × 0.7 × 0.5 m. This is an installation test, separate
from the model-led evaluation.

The first OpenCode-specific capability is the `using-sculta` skill and
`unity-sculta` specialist, which can discover CLI syntax and author a
declarative model in its authorized workbench. Direct terminal use is
available. The Unity orchestrator now routes supported Sculta briefs through a typed, bounded geometry and import workflow.

## Development and acceptance plan

| Increment | Scope and acceptance gate |
| --- | --- |
| M7.1 Local CLI and OpenCode workbench | Version, actual strict export and mesh inspection verified. Confirm a local Qwen model independently authors source, mesh and preview. |
| M7.2 Local specialist modeling | Adapt Blender Toolbox-inspired parametric modeling, staged geometry authoring, reusable proportion families, symmetry, Boolean details, modular assembly and render-review-repair workflows into local ModuForge Unity prototype skills. Test representative props beyond the existing furniture and vessel families; preserve editable source, scale and materials. |
| M7.3 Reusable Unity import | Select a supported exchange format for the installed Editor; verify asset import, material/color preservation, meter scale, Z-up to Y-up conversion, normals and pivot. Every newly created ordinary 3D surface material in URP must use the exact shader **Universal Render Pipeline/Lit**, verified from the saved renderer material. Create or update prefabs in authorized scope while preserving identifiers and unrelated assets. Reuse the single ModuForge package for shared components. |
| M7.4 Geometry refinement | Start from an approved primitive or mesh prototype. Improve silhouette, bevels, forms and requested geometric detail while preserving gameplay scale, collider behavior, transforms and reference wiring. Validate the resulting mesh before publishing. |
| M7.5 Visual verification | Use local Qwen-VL with multi-view Sculta previews and actual Unity renders. Check silhouette, proportions, recognizable features, palette and requested improvement. Provide bounded correction from visual and geometric evidence. |
| M7.6 Orchestration and integration | Integrate shared local skills for parametric modeling, 3D scene composition, UV/texturing, shading, lighting, light baking and post-processing. Verify saved outputs and actual renders through independent unattended briefs. Apply the [mandatory game-design foundation](GAME_DESIGN_REQUIREMENTS.md) and approved acceptance criteria for complete-game briefs. Route discovery, primitive blockout, Sculta authoring/refinement, Unity asset import, prefab assembly and verification from a single natural-language brief. Maintain one resident model, checkpoint recovery, resource bounds and failure isolation. |
| M7.7 Acceptance | Include positive and negative tests for URP Lit material creation and verification across all supported 3D prototype material routes. Run unattended end-to-end fresh and refinement briefs, repeat with distinct output paths, reject invalid geometry or unavailable dependencies, verify URP compatibility and applicable game-design mechanics and feedback, and retain timings, observed tokens, meshes/triangles, visual evidence and failure receipts. Obtain owner approval. |

The local model must author the geometry plan or Sculta source from the brief.
The framework may serialize the typed model-authored plan into editable Sculta-Pipe, resolve general geometric operations, and validate output. The
operator must not supply object-specific design code during acceptance.

All Unity tests use the existing designated project, ModuForgeM5Specialists,
with separate scenes for isolation. No new project is required.

## Roadmap change

The project owner approved adding Sculta integration on 2026-12-27, after
M6 closure. M7 now covers procedural model authoring and refinement;
the former M7 experimental validation moves to M8, and the former M8
public MVP moves to M9. The earlier 24-week schedule needs re-estimation.

## Initial local-agent observations

A direct OpenCode Qwen3 workbench smoke test ran the Sculta CLI, authored
its own source, and exported GLB and a preview. External inspection
confirmed watertight output, but the model interpreted 400 as metres,
included intermediate construction geometry and omitted the requested
blue material. The visual and scale requirements therefore failed.

A second and third fresh workbench attempt specified physical dimensions
and improved the shared guidance, including the distinction between
Sculta-Pipe and YAML/JSON. Qwen3 still produced unsupported syntax and
did not export a mesh. The installation and terminal accessibility are
verified. Geometry authoring quality remains the first open integration
gate. The next implementation should expose the actual versioned
language specification directly in bounded specialist context, constrain
the generated program to the supported grammar and implement strict
evaluation with bounded feedback, then independently verify scale,
material assignment and rendered geometry.

Each attempt used only local Qwen3, with the same installed binary and
an isolated temporary workbench. The agent received a natural-language
brief and general skill guidance; no object-specific source was supplied.
No Unity project was modified. The [initial evidence](benchmarks/m7-sculta-install-2026-12-27/)
contains the native check, exact briefs, local-model candidates and
execution receipts. These are feasibility observations and are not M7
acceptance.


## Typed geometry and Unity import experiments — 2026-12-28

The local Qwen3 specialist now selects geometry, part dimensions, names,
colors, bevels and cutters through a bounded typed plan. The reusable
serializer emits editable Sculta-Pipe and runs strict evaluation with
filesystem access disabled. The harness checks each part and the exported
GLB for manifold geometry, physical dimensions, triangle budget and
per-part material colors, then switches to local Qwen-VL for visual review.
The blue storage crate passed with 88 triangles, exact requested
dimensions and a positive local visual review.

Multi-part experiments uncovered five additional failure modes: unsupported
cutter sizes and cylinder bevels, incomplete model envelopes, sRGB versus
linear GLB colors, a render-pipeline assumption, and disconnected geometry
that Qwen-VL incorrectly accepted. Schema bounds, bounded retries, an
axis-envelope fit and linear color comparison resolved the first three.
The importer reads the active render pipeline and preserves project settings.
For connected props, the local model selects parent faces, offsets and part
sizes; a reusable placement operation resolves contact positions. Exported
part bounding-box connectivity rejects separated groups before publication.
This is a conservative contact test, not a mesh intersection proof.

The native Sculta GLB importer accepts the supported flat baked triangle
mesh subset, converts Y-up right-handed vertices/normals and winding to
Unity, creates persistent mesh and material assets and a ground-aligned
prefab, reopens it to verify vertices, normals, indices, material bindings,
dimensions and pivot, and renders it in Unity for local Qwen-VL. It protects
existing prefab paths and accompanying geometry folders. The designated
project was running Built-in rendering even though URP was installed.
Standard materials were used in that project; the URP Lit branch exists
but remains untested in this increment. No rendering-pipeline migration
or new project was performed.

The connected bench and water tank both completed in separate unattended
OpenCode runs using local Qwen3 and Qwen-VL. The bench saved nine parts
and 396 triangles at 1.2 × 0.85 × 0.5 m (Unity X/Y/Z); the tank saved
three parts and 148 triangles at 0.8 × 1.2 × 0.8 m. Both had a ground
pivot, one connected bounds group and positive local render reviews.
The actual bench render still resembles a solid cabinet with a protruding
panel more than a convincing park bench. The water tank has a recognizable
cylindrical body, base and cap but the cap is oversized. Qwen-VL's
optimistic verdicts are therefore treated as tentative visual evidence.
The first imported bench, with visibly floating parts, is retained as
a rejected fixture at its distinct path. The existing loaded scene
remained clean after import.

M7.1 is demonstrated, M7.2 has partial representative evidence, and M7.3
has demonstrated fresh prefab import in Built-in rendering. Shape semantics,
proportions, stronger geometric contact verification, actual URP import,
existing-prefab refinement, scene assembly and repeat acceptance remain open.
All acceptance runs were started once per brief with no operator intervention
inside the run. Framework changes were made between completed runs.

[Exact briefs, historical receipts, exports and renders](benchmarks/m7-sculta-props-2026-12-28/).

## Proportions, visual review and active URP acceptance — 2026-12-28

Research reference: [Blender Toolbox](https://github.com/GeekatplayStudio/ComfyUI_Blender_toolbox)
documents local procedural creation followed by rendering, critique and
correction. ModuForge adopted the closed-loop workflow concept and kept
Sculta, local Ollama Qwen3 and Qwen3-VL. No ComfyUI integration or paid
3D generation provider was added. The user declined the heavier Qwen4
model. The published [Qwen3 Sculta LoRA](https://huggingface.co/StephenDev/qwen3-4b-sculta-lora)
had no public asset examples or benchmarks sufficient to justify replacing
the tested model.

The named-axis grid experiment rejected zero-extent intervals and coincident
mirrors. Enabling Qwen3 thinking consumed the full output budget and produced
truncated or invalid structured responses across four attempts. The final
route selects supported generic parametric families (seating furniture with
a backrest and upright cylindrical vessels), then selects semantic
proportion categories, shape options and surface palette. The deterministic
family compiler resolves the geometry, and the previous freeform route
remains available for other props. This is evidence of model-led design
selection plus shared procedural modeling, not unrestricted freeform
modeling ability.

The first family-produced bench had a thick backrest, a pinkish wood
palette and coplanar intersections despite positive mesh/vision receipts.
Bounded semantic proportion categories, a named palette and revised joints
resolved these issues. The first refined tank had a dark brown base despite
an explicitly requested charcoal base and passed Qwen-VL. Role-aware
palette extraction now constrains recognized user-requested colors in the
model schema and explicitly validates the selected values before export.
The visual review requires positive proportions and an empty defect list
in addition to the existing shape, feature, coherence and palette checks.
Actual Unity previews use four views. Model visual judgment remains
fallible and does not override the measured geometry or material checks.

For test setup, the existing ModuForgeM5Specialists project was switched
from Built-in rendering to its already validated M5URP3D asset in Graphics
and the active Quality level. Prior settings were backed up to
`/tmp/moduforge-m7-urp-settings-backup`. The active URP assignment was
confirmed before import and remains active after the tests. Existing scene
assets were preserved; the post-run active scene was clean. No new Unity
project was created. The importer rejects a URP-specific brief when URP
is inactive. The actual URP Lit shader references were read back for
both final prefabs.

| Final result | Unity X/Y/Z dimensions | Parts | Triangles | Local tokens | Router time |
| --- | --- | ---: | ---: | ---: | ---: |
| M7ParkBenchURPFinal | 1.2 × 0.85 × 0.5 m | 8 | 672 | 8,918 | 60.100 s |
| M7WaterTankURPFinal | 0.8 × 1.2 × 0.8 m | 3 | 372 | 8,930 | 42.622 s |

Both final tests passed on their first in-workflow attempt and both local
visual reviews accepted them. The source files, GLB exports, actual
rendered images, model-selected parameters, usage and exact briefs are
preserved. All runs started with a single brief. Operator adjustments
were confined to general framework changes between completed runs and
the initial URP fixture setup.

New local skills cover modeling proportions, scene composition,
surface/materials and lighting/baking/post-processing and are discoverable
by the relevant specialists. The two final tests validate geometry,
solid PBR material colors, saved prefab import and neutral preview
rendering in URP. UV texture import, full scene composition, light baking,
post-processing and refinement of an existing prefab require dedicated
implementation/acceptance tests. M7.3 now has successful representative
URP import evidence; M7.2 and M7.5 have stronger but family-bounded visual
evidence. At that stage, broader representative acceptance and owner approval were pending.

[Historical evidence and exact briefs](benchmarks/m7-sculta-urp-2026-12-28/).


## Additional mandatory prototype requirements

The owner requires the techniques of the [Blender Toolbox
reference](https://github.com/GeekatplayStudio/ComfyUI_Blender_toolbox)
to be adapted for ModuForge's Unity prototype skills. Use local model-led
semantic part planning, parameterized reusable shapes and assemblies,
normalized proportions, editable source, repeated render/critique/repair,
and deterministic validation. Extend the currently demonstrated seating
and cylindrical vessel families to additional representative categories,
including architectural structures, vehicles, environment props, and
appropriate procedural detail. Prefer reusable Unity and Sculta tools;
perform asset discovery before creation. Integrate the shared skills for
scene composition, UV and texture assignment, shading, lighting, light
baking and URP post-processing as independently testable capabilities.
Run unattended acceptance using the existing designated Unity project,
OpenCode, local Qwen3 and Qwen-VL. No ComfyUI, Tripo, Meshy or paid model
services are dependencies.

For ordinary 3D mesh and skinned-mesh surfaces, any newly created material
in a project with active URP must use **Universal Render Pipeline/Lit**.
Resolve the actual shader by that exact name (Unity Inspector: Universal
Render Pipeline / Lit), verify support, and verify the saved material and
renderer references. Preserve existing source assets and texture properties
where applicable. Existing explicitly requested custom effect shaders,
particle shaders, and 2D sprite materials remain specialized workflows.
Audit every new material creation route and reject a required Lit
assignment if the shader is unavailable. This rule is mandatory for M7
acceptance and future prototype work.

The existing Sculta import and primitive routes already resolve URP Lit.
The shared new-surface-material helper now also applies this policy to
scene color assignment, 2D-to-3D palette transfer and the ordinary M5
material route. The active M5URP3D Editor verified an in-memory Standard
material clone resolved to URP Lit and retained its base texture and
smoothness value (0.37). The regression suite passed all 15 checks.
End-to-end scene-specific regression acceptance for these older routes
remains part of M7's material audit.


## Complete representative environment pipeline and refinement — 2026-12-28

### UVs, surface textures and reuse

Sculta's native `unwrap` operation exports UVs and tangents. The restricted
GLB importer now validates UV range, nondegenerate UV triangles, finite
normal/tangent data and channel lengths; it converts handedness and texture
V, persists the channels in Unity and verifies their saved values.
Local Qwen3 selects per-part surface pattern, finish and tiling. Native
Unity texture assets provide bounded local wood grain, brushed metal,
concrete, painted panel and brick patterns. A discovery step queries
actual existing Texture2D assets; exact compatible pattern names can
reuse the existing texture asset. The texture-repeat bench bound
both previously generated textures, saved eight complete UV channels,
and passed local visual review and URP Lit material verification.
New imported assets also retain an editable source/plan manifest in
their generated geometry folder. This is representative prototype PBR
texturing; arbitrary imported texture sets and normal-map authoring were
not exercised. The wood-grain pattern is stylized and visibly repetitive.

### Scene composition, baking and postprocessing

A first layout failed because local Qwen3 proposed out-of-scale coordinates
despite numeric bounds. The corrected workflow uses actual prefab renderer
bounds and model-selected semantic grid slots, lighting themes, camera
direction and grading categories, then computes physical distances and
camera framing. Scene-local mesh copies add secondary UV channels,
preserving source meshes and prefab links. The native Editor performs a
real asynchronous Progressive CPU lightmap bake. Saved scenes are reopened
to check the lighting data, lightmaps, renderer indices, static UVs,
ground contact, separation, framing, prefab references, URP Lit shaders,
Volume asset and camera settings, and renders with postprocessing disabled
and enabled.

The first bake passed but the active M5URP3D renderer had no PostProcessData,
so both render captures were identical. The harness discovers the installed
URP Runtime PostProcessData asset and clones the active renderer and
pipeline when necessary, assigning the resource to the clone. The new
EnvironmentURP pipeline is active in the same designated project; the
original pipeline assets and existing scenes are preserved. The final and
repeat environment scenes passed actual baking and local visual review.
The final repeat saved twelve lightmapped renderers, one lightmap, two
linked prefabs, grounded non-overlapping bounds and 56% camera coverage
on each axis. The before/after comparison changed 383,173 pixels. These
are simple prototype showcase compositions, not claims of production
lighting quality or arbitrary postprocessing effect support.

### Generalized families and refinement

Added independent parameterized small-building and four-wheel-vehicle
families. Qwen selects the shape options, proportions and palette; Sculta
serializes the actual gable cross-section and horizontal-axis wheel
primitives. The cottage and compact car passed strict mesh/scale/color
checks, URP prefab import and local visual review on their first attempts
(184 and 760 triangles respectively). These families remain expandable,
rather than an unrestricted freeform modeling capability.

Refinement discovers the existing authored plan and checks it against
the saved source prefab. Qwen selects bounded bevel and smoothing changes.
The first variant falsely passed with changes to preserved light meshes.
Explicit part scope and a required actual change for each targeted part
corrected that defect. The final variants retain the original shared
materials, dimensions, pivot, named hierarchy and unchanged mesh asset
references, replacing exactly six requested meshes. Unity verifies a
linked Prefab Variant, the original source and geometry hashes, inherited
BoxCollider and Rigidbody settings, and each visible serialized
MonoBehaviour object reference.

The separate physics fixture preparation initially exposed the old
component tool's Rigidbody-only schema. The generalized BoxCollider
operation now fits the collider to actual root-local child mesh bounds.
The reference test script was authored by the local Qwen3-Coder
specialist; two misroutes were traced to the source-only classifier and
its read-only-property interpretation. The prior full-project staging
guard then rejected the existing project's absolute file dependencies.
The corrected explicit single-script path reuses source-only candidate
staging and compiles in the designated live Editor with rollback, avoiding
a second Unity project. The attachment-and-wiring route now allows an
explicitly requested script attachment and field assignment within one
saved prefab operation. The final wired variant saved one inherited
serialized Rigidbody reference. In actual Play Mode, isolated PhysX
scenes compared source and variant across 180 steps of 0.02 s. Both
fell from 1.5 m, rested at essentially zero height and zero speed,
retained one runtime Rigidbody reference each and had zero measured
trajectory difference. Play Mode restored and no source/scene assets
changed.

### Older material routes and integration

The ordinary M5 material route passed its focused Play Mode probe and
the typed scene color assignment saved a Lit material after an autonomous
hierarchy-path recovery. The older 2D-to-3D palette transfer first
rejected unrelated meshes and differing 2D/3D root suffixes. The corrected
matching normalizes the dimensional suffix, checks unique coverage of
every source sprite and leaves unrelated meshes alone. The retried
palette audit saved twelve verified URP Lit assignments. Audit fixtures
were isolated copies of existing scenes within the same Unity project.

A single ordered natural-language brief generated the textured rain barrel,
verified its new URP prefab and handed the verified asset to the courtyard
composition workflow with the existing cottage. The one uninterrupted
OpenCode run passed strict geometry, UV/texture/tangent material
verification, local visual review, prefab reuse and placement, camera
coverage, a real persisted lightmap and Volume with actual rendered
postprocessing changes. It took 99.901 s and 12,112 observed local tokens.
An occupied prefab output was rejected at preflight, before any geometry
planning or tool invocation.

All accepted runs were performed in the existing ModuForgeM5Specialists
project using OpenCode, local Qwen3, local Qwen-VL and Qwen3-Coder only
for the requested C# fixture, with general deterministic framework tools.
The operator started each brief, inspected results after completion and
changed general harness code only between runs. The URP fixture setup and
legacy-scene copies were made before launching the relevant acceptance
briefs. No paid inference, ComfyUI or external generation services were
used. No new Unity project was used for acceptance.

M7.1–M7.5 and the asset/environment portions of M7.6–M7.7 have passing representative evidence, including fresh and
repeat prop generation, refinement, local visual review, URP import,
texture reuse, scene assembly, light baking, postprocessing, wiring and
Play Mode physics comparison, one uninterrupted integrated environment
brief, and occupied-path rejection. The game-design foundation was
verified separately earlier in M7; these isolated asset/environment
briefs do not constitute a new playable game. The scope is the documented
supported prototype operations. Arbitrary geometry, production materials,
additional effect types and lighting in arbitrary scenes need broader
M8 experimental validation. The mixed game orchestration acceptance below completes the representative technical gate. The project owner approved closure on 2026-12-29.

[Exact briefs, historical receipts, models and rendered evidence](benchmarks/m7-sculta-pipeline-2026-12-28/).


## M7 orchestration status and M8 boundary

The original roadmap before Sculta was inserted assigned multi-agent
integration to M6 and experimental validation to M7. The user moved
experimental validation to M8 when adding Sculta as the new M7. The
new M7.6 explicitly requires the improved asset pipeline to operate
within the general multi-agent orchestration architecture, including
dependency-aware routing, checkpoint recovery, cumulative limits and
failure isolation.

The integrated courtyard acceptance previously demonstrated an explicitly
ordered geometry-to-environment handoff. The new M7 mixed workflow now
selects capabilities from a natural game brief without an operator-authored
task sequence. Local Qwen3 extracts the technical requirements, selects
specialist operations and resolves the mandatory approved game design.
The controller validates coverage and builds dependency edges from the
typed plan. It reuses the packaged game recipe and discovers an existing
music clip; Sculta supplies the new requested geometry and Qwen-VL reviews
its exported and Unity-imported appearance. Qwen3-Coder authors the new
follow component in a source-only workspace, and live Editor compilation
must pass before the saved prefab instance can be wired.

### Final unattended representative gate

The designated Unity project throughout was
`/home/pfirmino/UnityProjects/ModuForgeM5Specialists`, using its active URP
configuration. Both final runs generated separate scenes, scripts and
prefabs from the same brief with distinct output paths. No operator
intervened after starting either brief. The local model choices, exact
briefs, typed plans, tool and token ledgers, saved checks, Play Mode
receipts and visual evidence are archived in
[the orchestration benchmark](benchmarks/m7-orchestration-2026-12-28/).

| Acceptance | Evidence |
| --- | --- |
| Intent and dependencies | Both final runs passed all 15 stages: planning, Sculta, design, placement, programming, assembly, presentation, primitive assembly, two material stages, particles, animation, sound, follow runtime and final gameplay. Each completed dependency preceded its consumer. |
| Gameplay and reuse | 59 saved game contract checks and 22/22 mandatory gameplay requirements passed independently in both scenes. The shared game recipe and existing music asset were reused. |
| Model routing and visual review | Qwen3 planning, Qwen3-Coder source generation and live compilation, Qwen-VL Sculta/Unity review. The yellow beacon and orange marker rendered 67 and 381 matching pixels respectively within their own projected bounds in both runs. |
| Functional runtime | The follower reached 0.74956 m and 0.74921 m in the two runs, with a requested 0.75 m stopping distance and measured speed of approximately 2 m/s. Particle burst, looping animation and music playback/mixer verification passed. |
| Checkpoint recovery | A separate mixed run paused after verified Sculta import; the subsequent OpenCode resume reused the unchanged Sculta receipt and all 16 existing file fingerprints, completed all 14 then-current stages and passed 22 gameplay requirements. Only the additional material scheduling/visual verification changed after this checkpoint test. |
| Resource control | Parent limits of 1,800 active seconds, 120,000 observed tokens and 600 tool calls were retained across child workflows. Both final runs and the checkpoint run finished within limits; residency receipts showed at most one local model. A one-tool budget exhausted at planning before creating outputs. A controlled holder of the shared execution lock rejected a competing OpenCode brief before creating outputs. |
| Failure isolation | Rejected plans, missing scene readiness, audio timeout and incomplete visual execution stopped dependent stages. No recovery was performed by the operator during a run. |

The final fresh run completed in 451.664 s with 38,397 observed tokens
and 309 tool calls. Its independent repeat completed in 650.985 s
with 32,688 observed tokens and 328 calls. The checkpoint run completed
in 425.918 active seconds with 46,230 observed tokens and 285 calls.
The token ledger records reported provider usage; unreported inference
overhead is outside the measurement. The checkpoint budget excludes time
spent paused. No paid model or external generative service participated
in the acceptance workflows.

### Framework fixes from the orchestration tests

- Preserve the original technical brief for each specialist. Reject
  altered follower names, target fields, output paths and incomplete
  capability coverage before Unity mutation.
- Open and verify the saved target scene before dependent Editor operations.
  The design Play Mode probe restores the previously active Editor scene.
- Share parent token, deadline and tool ledgers across Sculta, design,
  programming and deterministic verification. Record child delta usage
  rather than resetting the parent's budget. Preserve the existing
  execution lock and model-residency checks.
- Use a verified checkpoint after Sculta import, fingerprint existing
  assets, skip completed mutations and reject unsupported resumes.
- Ensure the sound workflow has a single active AudioListener. Long clips
  are sampled during normal playback and then tested near their end
  boundary so actual looping and mixer routing fit a bounded probe.
- Extract multiple explicit material colors on scene roots. A named color
  adjective is preserved alongside a separately requested hex color.
  Configure presentation lighting before dependent visual checks, render
  a representative landscape frame, and restrict surface-color pixel
  evidence to the corresponding renderer's projected bounds.

All 21 framework regression tests passed. The original M7 acceptance is
approved on 2026-12-29. Broader unfamiliar geometry, advanced surface
detail, varied lighting/postprocessing, visual-evaluation calibration,
larger sample sizes and controlled comparisons belong to M8 experimental
validation. See the [roadmap](ROADMAP.md#m7-remaining-orchestration-acceptance).
