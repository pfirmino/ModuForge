# M8 — Asset replacement and visual upgrades

Status: added to M8 on 2026-12-29. Initial harness skill guidance is
available. The first independent static 3D prefab-variant replacement
route passed two unattended runs on 2026-12-29. The user-supplied
textured GLB replacement, uniform fit, URP Lit conversion and automatic
heading correction also passed. Representative static mesh, single
sprite, Animator sprite-sheet, five material-map, instance and shared
prefab replacement and rollback tests passed on 2026-12-29. The
subsequently supplied Mixamo Vampire and Warrock humanoids passed
rigged replacement, retargeting, visual and gameplay verification.
M8.1 representative technical acceptance is complete and ready for
owner approval.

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


## Initial static 3D acceptance — 2026-12-29

The guarded OpenCode route uses local Qwen3 to resolve the original
gameplay prefab and replacement visual, builds a new linked variant
with Unity Editor tooling, and delegates visual acceptance to Qwen-VL.
It copies the replacement's visible static mesh hierarchy and material
bindings, fits its bounds to the original, and disables the original
mesh renderers. Gameplay components, original child objects and
serialized references remain inherited from the source prefab.

The test used the existing ModuForgeM5Specialists project,
`Assets/ModuForge/M7CompactCar.prefab` with its Rigidbody, BoxCollider
and existing wired PhysicsReferenceProbe. The replacement was the
already imported, previously polished `M7CompactCarRefinedWired.prefab`.
The tested model is a local Sculta asset; a separately imported external
FBX/GLB and different rig remain to be tested.

The final output is `Assets/ModuForge/M8ReplacementCarFinal.prefab`.
The source and replacement both had ten visible mesh parts;
the saved variant preserved the root transform and source bounds
(1.8 × 1.5 × 3.6 m), three inherited gameplay components, and all 64
source/dependency fingerprints. Qwen-VL accepted the actual rendered
appearance. In actual Play Mode the source and variant reached the
same resting position with zero maximum trajectory difference over 180
physics steps. Both retained one Rigidbody reference and no runtime
errors were recorded. The occupied-output test rejected the request
before any tool calls.

The first attempt saved a variant but failed to parse Unity's vector
response; returning numeric arrays corrected that. The first successful
run passed visual, saved and physics verification. Strengthening the
dependency fingerprint check exposed a separate CLI multiline array
response; wrapping the array in a typed object corrected the receipt.
The final run passed the strengthened checks. No operator intervention
occurred after launching any brief.

Remaining M8.1 scope includes general external file import, scene
instance and authorized shared-prefab updates, sprites, textures,
rig mapping and compatible animation, and their repeatability tests.
The initial route supports static mesh prefab variants and a dedicated
physics-bearing acceptance fixture. A failed newly created variant
is retained as historical evidence, and its existing source is preserved.
Broader transactional rollback is still pending.

[Historical benchmark and rendered evidence](benchmarks/m8-asset-replacement-2026-12-29/).


## User-supplied GLB replacement — 2026-12-29

OpenCode discovered `Assets/Car_Hi3D/car_hi3d.glb` from the model
name in the brief. The Unity package manager installed the official
glTFast importer (6.22.0), then imported the supplied asset. The
initial run had stopped because the Editor was closed. The subsequent
import reached the shader gate; the source glTF shader graph required
conversion to ordinary URP Lit. The shared conversion copies base
color, normal and applicable texture properties, and repacks the
glTF metallic (blue) and roughness (green) channels to the URP
metallic (red) and smoothness (alpha) texture. Existing input materials
and model files are preserved.

The original geometry measured 1.8 × 1.5 × 3.6 m (X/Y/Z).
The received model measured 0.549454 × 0.440565 × 0.9607704 m.
The uniform scale factor of 3.275979 fits the new model inside the
prototype bounds, ground-aligns it, and preserves original proportions.
Final size: 1.8 × 1.443282 × 3.147464 m. The first visual audit exposed
an opposite heading despite a positive multi-image visual judgment.
Independent single-view Qwen-VL classification of the original and
converted candidate reliably recognized front and rear, and the final
run autonomously applied a 180-degree correction and reverified the
matching heading. A transient residency check also required a bounded
wait for model unloading.

Final prefab: `Assets/ModuForge/M8HighCarOriented.prefab`. The saved
variant preserved its source link, root transform, three inherited
gameplay components, and all 52 source/dependency fingerprints. All
three texture maps were assigned to the URP Lit material. Qwen-VL
accepted the rendered appearance, and actual Play Mode comparison
passed 180 physics steps with zero trajectory difference, one
Rigidbody reference per instance, and no runtime errors. Final
unattended run: 81.013 s, 9,847 observed tokens, 52 tool calls.
The user-provided model and rendered previews remain local; benchmark
records contain metadata and receipts only.

[Historical GLB replacement evidence](benchmarks/m8-glb-replacement-2026-12-29/).


## Next M8.1 increments

1. Sprite and sprite-sheet replacement with preserved pixels-per-unit,
   pivot, sorting, animation bindings and collider behavior.
2. Texture and material-map replacement, including correct color
   space, normal-map settings, channel packing and scoped material
   variants.
3. Existing scene-instance and explicitly authorized shared-prefab
   replacement, including impact inspection and reference preservation.
4. Compatible skinned meshes, rig and animation binding validation,
   and safe rejection of incompatible assets.
5. Independent fresh repeats and negative cases across the supported
   replacement operations, including transactional recovery and
   gameplay regression verification.


## Scoped sprite, texture and mesh replacement acceptance — 2026-12-29

The project owner requested the remaining replacement tests with fantasy
(DnD-style) content and deferred rigged model/animation compatibility.
No DnD asset pack was present in the designated project. Original
fantasy shield and rune textures were prepared as independent test
inputs. The sprite sheets contain two editable same-sized frame assets
with matched 64 pixels-per-unit, center pivots and frame rectangles.
All tests ran through the actual OpenCode orchestrator with local Qwen3,
using the same ModuForgeM5Specialists project.

The new typed visual-swap route resolves the stored scene, existing
replacement asset and target renderer, then distinguishes isolated
scene copies from explicitly authorized shared prefab updates. It
verifies saved state in a fresh Editor readback, preserves source
dependency fingerprints, checks actual Play Mode output, and records
receipts. For sprite sheets, it maps unique matching names or frame
rectangles, clones the affected animation clips, and creates an
AnimatorOverrideController scoped to the selected instance. Material
replacement maps explicit requests to the actual URP shader property,
checks color-space and normal-map import types, and verifies other
maps, scalar settings and tiling. Verified static 3D visual variants
can be applied within an existing scene instance or shared prefab;
their original mesh renderers are disabled and their fitted visual
hierarchy is copied while preserving the gameplay root and prefab link.

| Acceptance | Result |
| --- | --- |
| Single sprite | Passed, original PPU/pivot/sorting/physics retained. |
| Animated sprite sheet | Two fresh passes, both replacement frames observed in actual Animator playback. Other instance retained its original sprite and controller. |
| Base color | Two passes; final repeat preserved inherited normal map, UV tiling [2,2], offset [0.1,0.2], smoothness and all other maps; other instance retained its material. |
| Normal map | Passed shared prefab propagation to both instances, with original prefab GUID and source scene fingerprints preserved. |
| Metallic/smoothness, occlusion, emission | Each passed the requested map binding, import-type, other-map, scalar, saved and Play Mode checks. Emission color/intensity is retained; this tests map assignment, not creation of a new emission effect. |
| Scoped 3D mesh | Passed: only CarA changed in the isolated scene, CarB retained prototype geometry. |
| Shared 3D mesh | Passed: both instances received the new visual, retaining existing prefab links, wired Rigidbody references and actual falling/resting behavior. |
| Incompatible texture | Rejected before output creation. |
| Legacy sprite animation | Rejected before mutation after earlier actual playback failures. Standard Animator sprite playback is supported; legacy Sprite-reference animation remains unsupported. |
| Shared prefab rollback | Runtime failure on intentionally missing Rigidbody triggered automatic restoration; every source/dependency fingerprint matched its pre-test value. |

Initial failures exposed Unity fake-null component inspection, renamed
main sprite frame assets, the legacy Animation component's failure to
display changing sprite references despite advancing time, and an
incorrect local model choice of the base-color slot for a normal map.
The framework now uses explicit component null checks, unique rect
fallback, scoped Animator overrides and independently validated map
intent/import type. The incorrectly mapped disposable fixture was
restored between attempts; it is recorded as failed despite its initial
nominal success receipt. Subsequent correct attempts were unattended.

All 26 framework regression tests passed. Representative non-rigged
M8.1 acceptance is ready for owner review, with skeletal/rigged
compatibility deferred at the owner's request. Broader input-format,
arbitrary hierarchy and rig/general animation coverage should be
evaluated separately; current sprite-sheet evidence uses pre-sliced
editable frames and standard Unity Animator controllers.

[Exact briefs, historical receipts and original fantasy fixtures](benchmarks/m8-scoped-visual-replacement-2026-12-29/).


## Humanoid rig replacement — 2026-12-29

The owner supplied Vampire and Warrock Mixamo characters with
animation folders. The local OpenCode orchestrator discovered both
models and the original Vampire Idle, Walk, Run and Jump FBX clips.
Unity initially imported the characters as Generic with no Humanoid
Avatar. The reusable rig route creates isolated FBX copies, changes
their ModelImporter configuration to Humanoid, creates and checks
each Avatar, and imports the source animation clips using the source
Avatar. It verifies the skin's root and bind poses, valid in-hierarchy
bone references, and required hips, head, limbs, hands and feet.
Vampire has 99 skin bones and 9,073 vertices; Warrock has 81 bones and
7,872 vertices. Both have valid Humanoid Avatars and the checked
required mappings. Equal raw bone counts are unnecessary for
Humanoid retargeting.

The controller is shared between both characters. A reusable
HumanoidLocomotionAnimator component in the existing ModuForge
package maps CharacterController velocity and grounding to tuned
Idle, Walk, Run and Jump states. Root motion is disabled so the
existing gameplay actor retains movement authority. The rig route
preserves the two-metre capsule controller, existing gameplay root,
components and serialized references; it explicitly rebinds the
known visual Animator. It rejects external gameplay references to
unknown removed bones or visual objects.

The source and replacement scenes are isolated copies of the
existing M7BaseRegression3D playable scene, using the same Unity
project. The final scene is
`Assets/Scenes/M8WarrockRigFinal.unity`, and the matching source scene
is `Assets/Scenes/M8VampireRigFinal.unity`. All source FBX/material
and gameplay-scene dependency fingerprints (18) remained unchanged.

| Acceptance | Final evidence |
| --- | --- |
| Rig discovery and role validation | Vampire and Warrock found using the requested names, including the Warock spelling variation; unrelated nonrigged model rejected before outputs. |
| Import compatibility | Valid Humanoid Avatars; 99 and 81 bones, required mappings, bind poses and supported URP Lit surfaces. |
| Retargeting | All four original Vampire humanoid clips played on both Avatars using the same controller. Actual bone rotations and baked mesh deformation changed in every clip. |
| Scale and gameplay preservation | Both models fit the original 2 m capsule and ground; saved root components, transforms and gameplay references match. Locomotion Animator reference intentionally remapped. |
| Local visual review | Reference-independent actual baked poses passed Qwen-VL silhouette, coherent body, plausible posture and severe-deformation checks. No user model or animation binaries were copied into the public benchmark. |
| Gameplay | Existing movement, jump, camera orbit/follow, pickup/effect, HUD, pause/resume, victory, failure and restart checks passed. Idle, Run and Jump observed during actual gameplay. |
| Repeatability | Initial functional pass, independent visual repeat and final fresh pass without operator intervention after launch. |

Planning initially confused the gameplay root with a scene path;
the harness now discovers eligible CharacterController roots and
constrains the local model to their actual names. An early runtime
preview included unrelated scene geometry. The final verifier bakes
actual animated skins and renders them in isolated preview scenes
before local Qwen-VL review. Both original FBX assets lacked texture
maps; Vampire's original material also had white emission enabled.
These source-material properties are preserved. The visual evidence
validates prototype rig deformation, not final art.

The final run took 79.472 active seconds, 9,582 observed tokens and
87 tool calls. The independent visual repeat took 98.040 seconds,
9,634 tokens and 91 tool calls. All 28 framework tests and live Unity
compilation passed. Representative M8.1 technical acceptance is
complete and ready for owner approval. Arbitrary rig hierarchies,
non-Humanoid mapping, legacy sprite-reference animation, and broader
unfamiliar assets remain limitations for future experimental validation.

[Historical humanoid benchmark](benchmarks/m8-humanoid-replacement-2026-12-29/).
