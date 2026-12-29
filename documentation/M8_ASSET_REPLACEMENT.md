# M8 — Asset replacement and visual upgrades

Status: added to M8 on 2026-12-29. Initial harness skill guidance is
available; typed replacement operations, orchestrator routing and
unattended acceptance remain implementation work.

## Objective

Allow a developer to upgrade a playable prototype with existing
project assets or authorized local assets from any compatible authoring
tool, including an externally generated model. A visual replacement
should retain the existing gameplay object, placement and behavior
where compatible, and be simple to request from the OpenCode
orchestrator.

An exported model from Tripo or another external service may be
provided as a local input. ModuForge's workflow requires no connection
to that service or paid inference.

## Planned implementation

1. Resolve the exact source asset and destination object, prefab,
   prefab variant or scene instance by bounded discovery. Determine the
   requested scope before editing. Inspect referenced assets, object
   hierarchy, renderer components, scripts and serialized fields,
   colliders, animation bindings and existing overrides.
2. Import the user-supplied local model, sprite or texture through the
   supported Unity importer for the installed project. Validate
   supported file type, dimensions, import settings, dependencies,
   renderer compatibility and asset availability. Preserve source
   assets. Use a distinct variant or a scoped visual child replacement
   when needed; avoid destroying established prefab relationships.
3. For 3D, replace meshes or the visual hierarchy while retaining
   the gameplay root, transforms, scripts, physics and wired references.
   Normalize orientation, pivot, scale and ground contact. Match
   material slots and assign correct URP Lit textures and surface
   materials. Inspect rig, skinning and animation compatibility before
   replacing a skinned renderer; resolve mapping explicitly or report
   the unsupported dependency.
4. For 2D, replace sprite references with compatible imported assets.
   Preserve pixels-per-unit, pivot, dimensions, sorting layers, nine-slice
   borders, atlases and animation mappings as applicable. Honor the
   existing collider and gameplay dimensions. Check all affected
   sprite frames and references if replacing a sheet or animation.
5. For texture replacement, identify intended material and texture
   property, including base color, normal, metallic/smoothness,
   occlusion or emission maps when applicable. Preserve UV scale and
   offset, texture type/color space and material settings. Preserve
   shared materials outside the authorized scope by using a scoped
   variant or material instance.
6. Verify saved asset links, reference integrity, transforms,
   dimensions, renderer materials, collider/rigidbody configuration
   and applicable animation bindings. Render before/after using the
   same camera; use local Qwen-VL when visual acceptance is relevant.
   Run independent gameplay/physics checks for affected interactions.
   Record receipts, bounded correction, and rollback to the prior
   state if a replacement cannot safely complete.

## Acceptance tests

| Test | Observable result |
| --- | --- |
| 3D graybox to polished model | A locally supplied imported model replaces the prototype visual, matches orientation, pivot, dimensions and placement, uses compatible URP materials and preserves gameplay script references and physics. |
| Shared prefab and scoped instance | A replacement applied to one instance or variant does not affect other instances; an explicitly authorized shared prefab replacement updates its intended descendants and preserves prefab identity and overrides. |
| Sprite replacement | The new sprite or compatible sprite sheet retains expected pivot, pixels-per-unit, sorting and animation bindings, with no broken references. |
| Texture replacement | The specified material map changes with correct import settings and UV mapping. Other material properties and unrelated users retain their existing values. |
| Rig and animation | A compatible skinned mesh preserves required bone/animation mappings and playback. Incompatible assets are rejected or routed to an explicitly approved mapping step. |
| Runtime and failure isolation | Play Mode verifies affected interactions and collision behavior. Unsupported import, incompatible dimensions or missing dependencies stop before destructive edits; failed verification preserves or restores the previous configuration. |
| Repeatability | Fresh 3D and 2D replacement briefs run unattended through local OpenCode and Qwen with independently verified saved and runtime receipts. |

Keep reusable tooling inside the existing ModuForge package. Use the
same designated Unity project and separate scenes or explicitly scoped
prefab variants for acceptance. Record the original brief, source and
destination identity, before/after asset fingerprints, import settings,
changed references, rendered comparisons, runtime results and observed
cost. Include failure receipts and the actual scope of any intervention.

The initial [asset-replacement skill](../skills/asset-replacement/SKILL.md)
defines reusable guidance for the planned implementation.
