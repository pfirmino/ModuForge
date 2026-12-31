---
name: reference-image-scenes
description: Interpret a user-provided reference image locally and plan editable 2D or 3D Unity prototype scene reconstruction, matching composition, geometry, camera, palette and lighting.
---

Use the reference image and brief together. The orchestrator should
delegate image interpretation to local Qwen-VL and retain the input
image for later visual comparison. Do not claim image observations when
the visual model or reference is unavailable.

Establish whether the desired scene is 2D or 3D, the intended camera
projection and whether it is a visual scene or a playable prototype.
Apply the game-design fundamentals skill for a complete game.

## Scene specification

Record image size and aspect ratio, visual landmarks, focal objects,
foreground/midground/background, normalized image-space positions and
bounds, approximate depth and physical scale, camera projection and
framing, palette, light direction and shadows. Give each object and
material a stable identifier. Record parent IDs, estimated world
transforms, dimensions, shape families, asset role and confidence.
Validate that references and hierarchy resolve. Identify which details
are observable and which are inferred. Single-view images do not
establish exact depth, hidden geometry or absolute scale.

## Modeling handoff

For each visually significant object, examine its reference crop together
with the full image. Build a model specification with semantic part
hierarchy, silhouette landmarks, relative dimensions, symmetry, joints,
negative space, detail and material roles. Estimate depth only when
supported by the view. Discover assets and verify their visual fit.
When an asset is missing or materially mismatched, delegate its
specification and crop to the modeling specialist. Use the
modeling-proportions and using-sculta skills for parametric families,
shared grids, primitive compositions, freeform Sculta geometry, Boolean
operations, bevels and refinement. Use surface-materials for UV mapping,
procedural textures and matching materials. For 2D, use the same
silhouette and part proportions to build editable sprite or primitive
compositions, preserving layer order and color. Choose the simplest
approach that meets the agreed visual fidelity.

Before assembly, render each important asset from a reference-aligned
view and compare it with the crop using local Qwen-VL and measurable
landmark and proportion checks. For 3D, verify additional views, mesh
validity, physical scale, pivot and material assignments. Route
identified silhouette, part-shape or proportion mismatches back to the
modeling specialist; route surface mismatches to the material workflow.
Repeat within the shared resource budget. A failed required asset
blocks dependent assembly unless the owner accepts the limitation.

## Reconstruction

Search actual project files for reusable assets first. For 2D, use
existing sprites or editable primitives, correct sorting layers,
orthographic framing, tint and sprite material settings. For 3D, use
the scene-composition, modeling-proportions, using-sculta,
surface-materials and lighting-baking-postprocessing skills as
applicable. Match large forms and spacing before small decorations.
Use ordinary URP Lit for new 3D surface materials. Preserve gameplay
components, prefab links and existing scene assets.

Plan prerequisite asset discovery and authoring before scene assembly,
then camera, materials and lighting. Use supported deterministic
tools; check actual capabilities before mutation. Preserve the
user-designated project and save the requested scene. If a required
workflow is unavailable, report the missing capability.

## Verification

Render the saved scene with the reference camera projection and aspect
ratio where feasible. Ask local Qwen-VL to compare the input and the
render against the agreed prototype-quality criteria. Check identifiable
landmarks, relative bounds, object counts, silhouettes, colors, camera
framing, lighting and layer/depth ordering with objective measures
where available. Record uncertainties and visual discrepancies.
Dispatch geometry corrections to modeling, surface corrections to materials,
layout corrections to assembly, and framing corrections to camera and
lighting configuration. Use bounded corrections and verify again. For playable scenes, run
independent interaction and gameplay checks. Save evidence of the
reference identity, plan, selected assets, output scene and renders.


For the supported M8.2 interpretation route, provide a readable local
PNG, JPEG or WebP path or one OpenCode image attachment. The local
vision route retains the original file bytes, image hash, dimensions,
typed scene specification and per-object crops. Normalized image
bounds are [left, top, right, bottom] on a 0–1000 scale, top-left
origin. Use the model estimates and separately recorded pixel-region
evidence. Keep uncalibrated metric dimensions and camera parameters
unresolved; image-plane proxies provide relative layout. Report the
verified specification and evidence path. Modeling and scene
reconstruction require the subsequent M8.3–M8.4 capabilities.

For asset-level modeling, use the local reference-modeling route with a
validated scene-spec.json and a fresh Assets destination. Ask the orchestrator
to model the individual reference assets and check the saved prefabs against
the original crops. Preserve the reference identity and explicit scale
assumptions. Search matching existing prefab filenames, inspect actual
saved geometry and material bindings, and review the rendered candidate
before accepting reuse. Use the background handoff for a nonphysical
full-frame backdrop. A failed visual verdict requires bounded corrective
modeling and a new render; never mark an unsupported compound object as
complete.

For compound assets, preserve interpreted semantic part IDs. Resolve
2D part placement and size from observed crop coordinates. For 3D
supports, preserve semantic contact, axis relationships and measured
surface proportions when available. For procedural 3D refinement,
route to Sculta and review both the strict specialist output and the
actual imported prefab against the reference crop. A front-facing
triangular roof requires the reference-facing gable orientation.
Single-view world depth remains estimated.

For a complete reference scene, the user may supply a local image path
or attach an image and request a new Assets/Scenes Unity scene in one
brief. The integrated reference-reconstruction route owns the typed
interpretation, accepted prefab-modeling receipt and verified scene
assembly under a shared resource budget. Preserve prefab links,
reopen the saved scene before isolated rendering, and use independent
projection, palette-region and illumination checks alongside Qwen-VL.
Route unambiguous measured discrepancies to camera, placement, lighting,
material or geometry correction. A corrected asset or scene is a distinct
candidate, and the acceptance receipt must identify the final successful
revision. Preserve failed attempts.
