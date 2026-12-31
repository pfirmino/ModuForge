# M8 — Reference-image scene reconstruction

Status: M8.2 representative reference-image interpretation acceptance
passed on 2026-12-29. Local paths, OpenCode attachments, validated scene
and object specifications, repeatability and invalid-image rejection
passed. M8.3 representative asset modeling acceptance was approved on 2026-12-31. M8.4 representative scene reconstruction acceptance passed on 2026-12-31 and was approved by the owner.

## Objective

Accept a user-provided reference image and accompanying brief in the
normal OpenCode orchestrator. Reconstruct an editable 2D or 3D Unity
prototype that matches the reference's spatial composition, camera,
recognizable forms, palette, lighting and visual hierarchy as closely as
the available reference information and agreed quality budget permit.
Modeling fidelity is a mandatory acceptance dimension, including when
the reference contains unfamiliar geometry. Preserve the mandatory game-design
foundation for playable game briefs.

## Planned implementation

1. Accept an OpenCode image attachment or explicit readable local file.
   Record its identity, dimensions and intended use. Qwen3 delegates
   image interpretation to Qwen-VL locally, preserving the original
   image for verification.
2. Produce a typed, validated scene specification: projection, scale,
   composition, object IDs and parent relationships, relative bounds,
   transforms, geometry families, color/material IDs, lighting,
   occlusion and confidence. Keep image-space observations separate
   from estimated world-space geometry. Ask for critical missing
   information or use declared assumptions when a single view cannot
   resolve depth or hidden geometry.
3. Build an object-level geometry specification for each significant
   visible asset. Use Qwen-VL to examine the full reference and local
   object crops, identify silhouette, semantic parts, relative
   proportions, symmetry, connections, negative space, visible surface
   details and palette. Keep the crop and its relationship to the full
   image as acceptance evidence.
4. Discover reusable prefabs, scripts, sprites and materials and check
   their visual fit. Route missing or materially mismatched geometry to
   the appropriate modeling specialist through the existing
   modeling-proportions, using-sculta and surface-materials skills.
   Use 2D silhouettes, editable primitive compositions, sprites and
   shared grids for 2D; use parameterized families, 3D grid blockouts,
   compound modeling, Boolean operations, bevels, UVs and procedural
   texturing for 3D as required. Refine a distinct linked variant when
   an existing asset is a suitable starting point. Apply URP Lit to
   ordinary new 3D surface materials and preserve specialized 2D
   renderers.
5. Verify each important asset before scene assembly: generate
   reference-aligned previews, compare against the object crop with
   local Qwen-VL, measure identifiable silhouette landmarks and part
   ratios, and revise geometry, proportions, details and materials
   within bounded iterations. For 3D, additionally inspect other views
   for coherent geometry and run strict mesh validation. Record unknown
   hidden details as estimates. Failed assets block dependent assembly
   unless the user explicitly accepts a documented lower fidelity.
6. Plan verified dependency handoffs for modeling, assembly, shading,
   lighting and camera configuration. Save an editable scene and any
   newly requested prefabs in the designated project. Preserve
   existing assets and scenes and apply the M7 resource and checkpoint
   controls.
7. Render from a matching camera and aspect ratio. Compare the original
   image and generated render with local Qwen-VL, plus measurable
   landmarks, proportions, relative bounds, palette and camera framing.
   Route geometric discrepancies back to modeling, material discrepancies
   back to surface authoring, and layout discrepancies back to assembly.
   Perform bounded repairs from the observed discrepancies and retain
   all attempted renders and receipts. Verify actual gameplay separately
   when interactions are requested.

## Acceptance tests

| Test | Observable result |
| --- | --- |
| 2D side-view or top-down reference | Correct projection, readable silhouettes, layer ordering, relative positions and palette; saved editable scene and matching-camera render. |
| 3D environment reference | Correct major geometry, approximate relative scale, camera perspective, lighting and materials; saved editable scene with verified URP Lit surfaces. |
| Reuse and modeling route | Locate matching project assets; route significant missing or visually mismatched objects to the appropriate 2D or 3D modeling workflow. Preserve original shared assets. |
| Asset-level fidelity | Independently reconstruct unfamiliar significant objects from reference crops, verify silhouette, parts, proportions, materials and reference-aligned previews, and retain model-selected editable source and strict geometry receipts before scene assembly. |
| Cross-specialist correction | Identify whether a mismatch lies in object geometry, color/material, lighting, camera or placement; delegate the measured discrepancy to the responsible specialist and rerender within the shared budget. |
| Ambiguous single view | Uncertain dimensions and hidden objects are identified as estimates; critical ambiguity produces a question or explicit supported assumption. |
| Visual comparison | Qwen-VL evaluates the input and render independently against defined prototype criteria; numeric landmarks and geometry checks support the judgment. |
| Failure isolation and repeatability | Invalid or unreadable images stop before mutation; separate fresh 2D and 3D repeats complete unattended once the brief and any required clarification are provided. |

Record the exact brief, reference identity, model and tool versions,
structured scene plan, selected existing assets, new asset paths, camera
and render evidence, visual checks, gameplay evidence where applicable,
time, tokens and interventions. Use the existing designated Unity
project and separate scenes. No paid inference, external 3D generators
or image generation is required. Reference-image reproduction applies
to user-owned, authorized or otherwise permitted source material; use
original prototype designs where necessary.

The initial [reference-image scene skill](../skills/reference-image-scenes/SKILL.md)
provides the shared guidance for implementation.


## M8.2 implementation and acceptance — 2026-12-29

The OpenCode orchestrator now forwards explicit local image paths and
current-turn attachments to a guarded local Qwen-VL interpretation
route. The attachment adapter captures image descriptors during
OpenCode prompt admission, before text-only model context filtering.
It accepts readable PNG, JPEG and WebP inputs, preserves original
bytes, SHA-256, dimensions and source identity, rejects remote or
unreadable inputs, and creates a normalized working image.

The local model produces a typed scene specification covering
dimension, projection, camera and lighting observations, object IDs,
image-space bounds, material colors, semantic families, parent
relationships and confidence. A schema and hierarchy validator checks
bounded coordinates, unique IDs and references. The harness retains
the original model bounds and refines clearly separated connected
color regions when unique and close enough to the model proposal.
It crops each object and asks Qwen-VL to identify semantic parts,
relative proportions, silhouette, symmetry and unknown geometry.
The handoff provides normalized image-plane proxies while explicitly
leaving uncalibrated absolute dimensions and world-space camera
parameters unresolved.

The independent benchmark used two original controlled references
whose actual object bounds and source colors were recorded outside
the model's inputs. Each image was tested through both local-path
and actual OpenCode file-attachment admission. The verifier compares
distinct semantic landmarks, normalized intersection-over-union
(minimum acceptance 0.50), palette distance and preserved reference
identity. It requires crop/modeling evidence, uncalibrated-scale
disclosure and zero Unity mutation. All four major landmarks in
both references passed in the final independent fresh/repeat runs.

| Acceptance | Result |
| --- | --- |
| 2D orthographic reference | Four landmarks, minimum IoU 0.9769, exact sampled RGB colors. Local path and attachment repeats passed. |
| 3D perspective reference | Four landmarks, minimum IoU 0.7919, palette distances within threshold. Attachment and local-path repeats passed. |
| Original attachment bytes | Exact SHA-256 match on final positive attachment repeat. |
| Invalid input | Rejected before any model inference or Unity mutation, zero tokens and one read call. |
| Uncertainty | Single-view uncalibrated scale and exact world/camera parameters remain unresolved. |
| Object modeling handoff | Stable IDs, semantic part descriptions, material IDs, normalized object/crop bounds and saved crop evidence. |
| Regression checks | 33 tests passed. |

Early attempts exposed noncanonical no-parent values, local model
unload timing, omitted attachments in text-model context, and
inaccurate initial 3D bounding boxes. Corrections normalized only
unmatched root sentinels, restored local model residency at the
workflow boundary even after failures, captured prompt admission
attachments, and refined unique RGB-connected regions with overlap,
centroid and area-ratio gates. The initial 3D attachment produced a
structurally valid plan but failed the independent red-sphere and
blue-cube bounds criteria; that attempt remains recorded as failed.
All retries ran unattended after the harness changes.

The fixture references are deliberately controlled, not broad
photographic or cluttered-scene validation. Color-based refinement
is conservative and retains the model estimate when no unique
overlapping region exists. Complex asset modeling and actual Unity
reconstruction remain M8.3 and M8.4 respectively. No Unity assets
were created or changed during the interpretation tests.

[Exact briefs, original references, model plans, crops, independent
verification and historical failures](benchmarks/m8-reference-interpretation-2026-12-29/).


## M8.3 implementation and representative acceptance — 2026-12-31

The normal OpenCode orchestrator now admits reference modeling briefs
with a validated M8.2 scene-specification path and an asset destination
in the existing Unity project. Qwen3 selects the simplest editable
geometry and the modeling workflow. The harness searches bounded
matching prefab filenames, verifies reusable geometry and material
bindings, and uses local Qwen-VL to compare the actual rendered prefab
with the object crop. Missing assets can use procedural native Unity
primitives, compound semantic assembly or the existing Sculta procedural
mesh specialist. New ordinary 3D materials use URP Lit. All outputs remain
individual prefabs for the M8.4 assembly handoff.

Initial path parsing, flat zero-depth geometry, full-frame backdrop
classification and semantic coordinate conventions caused failures.
The harness accepts normalized OpenCode paths, distinguishes flat 2D
depth from estimated 3D depth, and retains a full-frame nonphysical
background observation for scene composition. The reference identity
gate checks original image bytes, including legacy PNG handoffs.
Compound 2D geometry uses interpreted crop part bounds and an explicit
top-left-image to Unity-Y-up transform. For compatible 3D support
structures, local-model semantic relations and observed part shape
descriptions constrain geometry, supporting surface contact and
front/back/left/right placement. Separated, approximately isometric
rectangular color regions can estimate relative surface proportions.
The saved prefab verifier checks per-part transforms, actual mesh
vertices and indices, material shader and ground pivot.

Qwen-VL initially incorrectly accepted a vertically inverted 2D house
and a malformed 3D table. The independent fixture checks detected these
false positives. The corrected house and its repeat achieved minimum
landmark IoU 0.9879. The corrected table and its repeat had a recovered
depth-to-width ratio of 0.7433 versus the fixture's 0.7391, four distinct
grounded supports at the four corners, five validated meshes and URP Lit
surface bindings. These tests used editable primitive compositions.

The Sculta handoff carries the identified semantic silhouette, parts
and observed palette into the existing local specialist's bounded
modeling workflow, then performs an additional reference-crop review.
An initial parameter selection used a flat roof. The legacy gable
orientation then produced the triangular profile on the wrong elevation.
The existing Sculta family now supports an explicit front-facing gable
when the reference identifies a triangular roof above the entrance.
The corrected procedural house and a fresh repeat passed strict
geometry/import and local visual review. The procedural version is
stylized, and its roof and door proportions are approximate.

| Representative acceptance | Result |
| --- | --- |
| Fresh and repeat 2D primitive assets | Passed, four objects and reuse |
| Fresh and repeat 3D primitive assets | Passed, four physical objects and backdrop handoff |
| Compound 2D reference | Passed, five semantic parts and independent landmark check |
| Compound 3D reference | Passed, five semantic parts, support-contact and proportion checks |
| Local reference-to-Sculta handoff | Passed, fresh and repeat procedural Unity import |
| Unsupported or invalid input | Missing specification stopped before inference or mutation; bounded invalid geometry attempts rejected |
| Unity project scope | Existing ModuForgeM5Specialists project; individual prefabs, no scene authoring |

All authoring and local review ran unattended after each brief.
Between completed attempts, the operator improved general harness
capabilities and independently inspected the outputs. The project owner approved
M8.3 on 2026-12-31. The representative tests establish prototype
asset modeling, not arbitrary photographic reconstruction, broad
asset-library discovery, or exact hidden-depth recovery. Complex
unfamiliar geometry may still exceed the available modeling families
or the bounded local-model budget. M8.4 will assemble the verified
prefabs and compare the resulting scene composition, camera and
lighting against the full reference.

[Exact briefs, previews, independent evaluators, historical failures,
token and timing receipts](benchmarks/m8-reference-modeling-2026-12-31/).

## M8.4 implementation plan — 2026-12-31

M8.3 owner approval establishes the asset-modeling handoff. M8.4 begins
with the following acceptance sequence in the existing
ModuForgeM5Specialists Unity project. New scene assets use Assets/Scenes.

1. Admit the reference specification and successful matching modeling
   receipt before any scene mutation. Check original image identity,
   complete object coverage, target dimension, accepted visual reviews
   and existing prefab paths. Revalidate actual saved prefab geometry
   and materials before placing instances. The initial read-only
   dependency admission helper is implemented and passed the historical
   2D and 3D receipts; a mismatched receipt was rejected. Live prefab
   revalidation remains part of the next implementation step.
2. Assemble a controlled 2D scene with linked prefab instances, correct
   image-plane placement, scale, layer order and orthographic camera
   framing. Preserve source assets. Save the scene, render it through
   Unity, and evaluate semantic landmark position, dimensions and
   palette independently of Qwen-VL.
3. Assemble a controlled 3D scene with linked prefabs, supporting
   surfaces, estimated depth, camera perspective, lighting, background
   and verified URP materials. Explicitly record single-view
   reconstruction assumptions. Render actual Unity output and evaluate
   projected landmarks, composition and visibility.
4. Route measured failures by responsibility (asset geometry, placement,
   camera, surface or lighting) within the shared execution budget.
   Re-render and retain every attempted scene receipt. A failed
   dependency blocks the scene rather than silently omitting an object.
5. Run fresh and repeated 2D/3D assembly and an unfamiliar compound
   reference via a single unattended OpenCode brief per run. Include
   invalid or mismatched receipt rejection and check unrelated scenes
   and prefabs are preserved. Report timing, local model tokens, tool
   usage, final renders and independent acceptance results.

The initial dependency gate is implemented independently of scene
mutation. M8.4 is open pending live assembly and rendered acceptance.

### M8.4 initial 2D and 3D assembly acceptance

The initial local OpenCode routes now save separate editable Unity
scenes with linked existing prefab instances. A 2D orthographic camera
uses observed image-space positions and dimensions. The first capture
included objects from another open scene, so capturing copies of only
the target roots in a Unity preview scene isolates the actual render.
The clean 2D repeat passed Qwen-VL and independent pixel/landmark
checks (97.48% pixels within RGB distance 45).

For 3D, Qwen3 selects a bounded camera and lighting estimate. The
renderer revalidates URP Lit surfaces, and the assembly tool fits
grounded mesh projections to the observed object bounds. A supporting
surface is estimated from the reference floor edge, including its
unclipped far-edge width. An observed symmetric front-view edge
constrains camera alignment. The earlier far-edge correction without
camera alignment worsened the result, and a later overly restrictive
schema rejected the model's FOV; these attempts are retained.
The corrected 3D scene and fresh repeat passed the local visual
and independent projected-bounds gates. The final repeat used 1,689
recorded model tokens and 11 tool calls in 28.503 seconds, with 94.35%
pixels within RGB distance 45 and a minimum projected IoU of 0.8628.

[Historical scene assembly evidence](benchmarks/m8-reference-assembly-2026-12-31/)
contains the saved-scene paths, rendered images, plans and failure
receipts. The existing project was reused. These results cover
controlled primitive references with approximate single-view depth.
M8.4 remains open for compound-scene acceptance, saved-scene
reopening validation and bounded automatic cross-specialist correction.

### M8.4 compound reconstruction and automatic geometry correction

Saved 2D and 3D scenes now reopen before the isolated reference render.
The live Editor verifies the saved camera and every expected linked
prefab instance against the accepted dependency path. The 2D compound
house passed reopening, Qwen-VL and independent comparison in 32.186
seconds with 1,169 recorded tokens and 99.03% pixels within RGB distance
45.

The 3D table exposed an incomplete initial object box, an angular
convention error, an isometric versus perspective discrepancy, an
orientation mismatch and oversized support geometry. The assembly
harness normalizes equivalent angle representations, refines a uniquely
identified compound foreground using its semantic palette, estimates
the dominant rectangular surface orientation and fits orthographic
projected dimensions. A reference-supported shadow receiver is created
when a shadow is observed with no modeled supporting surface.

A prototype visual judgment alone accepted a table with overly broad
legs. Independent compound color-region coverage rejected it: the
support-region area was 2.4436 times the reference. The orchestrator
classified the discrepancy as geometry, ran the existing local
modeling specialist with the measured discrepancy, saved a distinct
candidate prefab, reassembled a separate scene and reopened it for
final comparison. The corrected support-region ratio was 1.1134,
the tabletop region ratio was 1.3657 and projected bounds IoU was
0.9969. Both the visual and independent gates passed. The complete
unattended correction consumed 13,505 recorded local-model tokens.
The source prefab and initial rejected scene were preserved.
The benchmark retains all attempted outputs, including failures.

The bounded correction path currently handles geometry and material
discrepancies via asset modeling. Camera, placement and lighting
specialist correction and representative correction-repeat acceptance
remain open.

### M8.4 remaining correction routes and repeatability

The scene assembly harness now accepts bounded starting estimates without
changing the observed reference targets. It evaluates post-save,
reopened scenes and routes measured deviations to the responsible
specialist. Controlled correction fixtures intentionally provide an
inaccurate starting camera, object location, light intensity or
scene-instance surface color. They contain no corrected solution.

Local Qwen3 initially classified a uniform 0.625 projection-scale
error as asset geometry. The harness now uses a shared scale-ratio
signature for camera errors, a displaced center at correct scale
for placement, a misprojected supporting surface at otherwise
aligned foreground coordinates for perspective camera correction,
scene-wide luminance differences for lighting, localized color errors
for material, and compound-region coverage for geometry.
The model's independent classification is retained alongside the
effective routing decision.

| Unattended correction | Result | Recorded tokens |
| --- | --- | ---: |
| 2D camera | Passed, corrected all four size ratios to 1.0 | 3394 |
| 2D placement | Passed, corrected all projected center errors to zero | 3426 |
| 3D lighting | Passed, corrected underexposure | 4296 |
| 3D camera | Passed, floor IoU 0.9700 and support-edge IoU 0.9782 | 4552 |
| 3D placement | Passed, corrected displaced sphere | 4392 |
| Compound geometry repeat | Passed, projected IoU 0.9975, support region ratio 1.0876 | 13158 |
| 3D material | Passed, restored verified source binding without altering the prefab | 4440 |

Additional pure regression tests passed (39 total). The final
lighting repeat was interrupted by a machine restart. Unity CLI
then reported STATUS_BLOCKED_BY_DIALOG_SOFTWARE_TERMS in the
designated project; the editor requires the owner's acceptance of
the software terms. No operator accepted the terms or substituted
another Unity project. The interrupted repeat is retained without a
success receipt. The remaining lighting/material repeat and final
negative/clean acceptance checks await the live Editor. Human
approval remains pending.


### M8.4 final acceptance — 2026-12-31

The final lighting and material repeats passed. Fresh clean 2D and 3D
scenes passed reopening, objective comparison and Qwen-VL review; a
mismatched receipt was rejected with zero model tokens and no created
scene. The single-brief image-to-scene entry point now hands off the
original image or attachment through interpretation, asset modeling,
assembly and correction in one cumulative budget. Both 2D and 3D
succeeded with local paths and OpenCode attachments, including a
fresh repeat for each dimension. The final 3D path repeat achieved
95.70% pixel agreement and a minimum projected IoU of 0.8795.

See the [final acceptance report](M8_4_ACCEPTANCE.md) and historical
benchmark for exact receipts, failed attempts, rendered scenes and
resource measurements. All representative M8.4 criteria passed;
the project owner approved closure on 2026-12-31. M8.5 and M8.6 remain open.
