# M8 — Reference-image scene reconstruction

Status: added to the roadmap on 2026-12-29. The initial reusable skill
guidance is available. The attachment adapter, typed specification
validator, orchestrated reconstruction route and unattended acceptance
tests remain M8 implementation work.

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
