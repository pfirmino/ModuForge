---
name: asset-replacement
description: Replace prototype visual geometry, models, sprites and texture maps with compatible existing or user-supplied local assets while preserving gameplay, prefab relationships and scope.
---

## Discovery and scope

Find the exact destination in the designated Unity project and the
requested replacement asset. Inspect the saved scene or prefab and
verify the connected Editor. Determine whether the request targets a
single scene instance, a prefab variant, a shared prefab or a shared
material. Ask for clarification when the scope is materially ambiguous.
Inspect existing visual children, component and reference wiring,
transforms, bounds, colliders, materials and animation bindings before
mutation. Use existing assets or import an authorized local model,
sprite or texture through the supported Unity importer. Discover
supported commands through the installed Unity tooling.

## Preserve gameplay while replacing visuals

Keep the existing gameplay root, scripts, serialized fields, tags,
layers, colliders, Rigidbody or CharacterController and prefab
relationships where compatible. Prefer replacing the visual mesh,
renderer resource or visual child within the existing hierarchy.
Preserve root world placement and reconcile child pivot, orientation,
scale, bounds and ground contact. Retain or explicitly map material
slots, and use the surface-materials skill for URP Lit and compatible
texture settings. For a skinned model, inspect bones, bind poses,
avatar and clip compatibility before replacement; do not assume a
different rig supports existing animations.

For sprites, check pixels-per-unit, pivot, native size, sorting, borders,
sprite atlas dependencies and the sprite references used by animation
clips. For textures, check the intended shader property, color space,
normal-map import type, UV tiling and offset, and other maps used by
the material. Preserve unaffected properties and shared assets.
Use a scoped prefab variant or material copy when a shared asset
would propagate unintended changes.

## Verify and deliver

Capture saved pre-change state and a before render. Use the supported
deterministic operations to make the scoped replacement. Verify
persistent asset IDs and prefab links, renderer and material assignments,
transforms, object references, physics settings and compatible animation
bindings. Compare the after render at the same camera and framing;
use local Qwen-VL when visual comparison is relevant. Run focused
Play Mode checks for affected gameplay, physics and animation.
Record before/after asset paths and receipts; restore the prior state
on failed verification when safe. Stop and report incompatible or
unavailable operations rather than guessing a destructive change.


For a local GLB replacement, discover the actual file by bounded path
search. Use Unity's registered glTF importer; if required, install
the official glTFast package through Unity Package Manager and
verify registration before importing. Ordinary 3D URP surfaces
require URP Lit; map glTF metallic/roughness channels to metallic/
smoothness and preserve compatible base-color and normal maps.
When proportions must be preserved, use a uniform largest-fitting
scale, center horizontally and align ground contact. Exact bounds
on all axes may be incompatible with original aspect ratio.
Compare before/after heading using independent reference-aligned
views; route any measured orientation discrepancy through a bounded
correction, then verify the saved variant and runtime again.


For a compatible sprite-sheet update, match unique frame names or
identical unique frame rectangles, validate size, pivot, PPU and borders,
clone affected sprite curves, and use an instance-scoped Animator
override controller. Exercise actual frame changes in Play Mode.
Legacy sprite-reference Animation playback is unsupported by this
route. For texture maps, validate explicit map intent independently
of the local model, reject a normal map in a color slot or sRGB data
maps, and compare unaffected maps and scalar values after save.

For scene-instance mesh replacement, reuse a verified fitted variant
visual hierarchy and keep the original gameplay root linked to its
prefab. An explicitly authorized shared prefab update uses the same
visual replacement and verifies all intended linked instances, with
a saved prefab checkpoint and automatic rollback on runtime failure.


For supported Humanoid FBX replacement, establish the original and
replacement character roles by bounded discovery. Normalize separate
import copies via Unity ModelImporter to valid Human Avatars; inspect
skin bind poses, all bone references and required human bone mappings.
Retarget the original Humanoid animation clips through the shared
Animator controller and explicitly wire the target Animator while
retaining the original gameplay capsule and serialized references.
Use the reusable locomotion component for speed/grounded states;
disable root motion when the gameplay controller owns movement.
Verify actual state playback, bone rotation and baked mesh deformation
on both avatars and compare rendered poses with local Qwen-VL. Run
actual gameplay movement and jump checks after replacement. Preserve
source materials, including missing textures or original emission.
Reject incompatible rigs or external references that require a
different remapping workflow.
