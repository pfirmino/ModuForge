# M8 — Reference-image scene reconstruction

Status: M8.2 representative reference-image interpretation acceptance
passed on 2026-12-29. Local paths, OpenCode attachments, validated scene
and object specifications, repeatability and invalid-image rejection
passed. Asset modeling and scene reconstruction remain M8.3–M8.4 work.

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
