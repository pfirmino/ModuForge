# M7 — Sculta integration and geometry refinement

Status: in development, 2026-12-28. The representative mandatory game-design integration passed its unattended acceptance; Sculta workbench authoring and initial multi-part Unity import are demonstrated; visual quality and broader acceptance remain open.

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
evidence. M7 remains open for broader acceptance and owner approval.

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
