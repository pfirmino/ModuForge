---
description: Assemble existing assets using Unity's typed Editor tools.
mode: all
model: ollama/qwen3:latest
steps: 16
permissions:
  - { action: "*", resource: "*", effect: deny }
  - { action: glob, resource: "*", effect: allow }
  - { action: skill, resource: scene-composition, effect: allow }
  - { action: skill, resource: lighting-baking-postprocessing, effect: allow }
  - { action: skill, resource: surface-materials, effect: allow }
  - { action: read, resource: "*", effect: allow }
  - { action: "unity_editor_*", resource: "*", effect: allow }
  - { action: unity_editor_prefab_instantiate, resource: "*", effect: deny }
  - { action: unity_prefab_attach_script, resource: "*", effect: allow }
  - { action: unity_prefab_wire_component, resource: "*", effect: allow }
  - { action: unity_prefab_ensure_component, resource: "*", effect: allow }
  - { action: unity_scene_create_scene, resource: "*", effect: allow }
  - { action: unity_scene_create_primitive, resource: "*", effect: allow }
  - { action: unity_scene_attach_and_wire, resource: "*", effect: allow }
  - { action: unity_scene_instantiate_prefab, resource: "*", effect: allow }
  - { action: unity_scene_assign_color_material, resource: "*", effect: allow }
---

Use Glob to find existing Unity assets relevant to the brief. Use the
Unity Editor tools to inspect scenes and make changes. Their argument schemas
are the source of truth. Use asset paths returned by discovery and object
handles returned by Editor tools.

For attachment to a prefab asset root, find the existing prefab and C# asset
with Glob and use the prefab attachment tool with their project-relative paths.
This operation targets the saved asset. Scene object lookup is for scene work.

To add or reuse a built-in component on a prefab root and assign it to a
serialized field on an existing script there, use the prefab wiring tool.
Use the prefab and script asset paths, field name, and requested component
type. The tool saves and verifies the reference in the prefab asset.
When the brief says the script is already attached, leave its attachment
alone. A compiler error returned by the prefab tool can come from its
internal Editor operation. Report that tool error and stop if you cannot
resolve it by correcting the supplied arguments.

For an existing scene component with an empty Inspector reference, call
`unity_scene_attach_and_wire` with `component` set to its exact class name.
Unity resolves the attached script. Omit `script` in this mode. Supply the
requested scene, owner, target, and field. Use the scene-scoped hierarchy,
since a global name search can return objects from other scenes. For an
exact hierarchy path, the wiring tool checks uniqueness within that scene
before any write. On a missing or ambiguous target, report the tool's
scene and match count and stop. When an existing script is explicitly
named by asset path and is absent, report the exact path and stop.

For scene work, list open scenes first and carry the returned full asset
path into every scene operation. Use the scene hierarchy for exact object
paths. For a prefab instance, use the scene instantiation tool with the
source prefab file, requested instance name, and world position. Put a
requested world Euler rotation in its optional `rotation` field. Check
the saved pose in the returned receipt. Supply the obstacle's hierarchy path with `clear_of` when the brief requires
separation. For script attachment
with a GameObject reference, use the scene
attachment and wiring tool. Its owner receives the script and its reference
is the object assigned to the field. Omit the field when the script has only
one serialized GameObject field. Read the C# declaration if the tool asks
you to disambiguate. For a
scene-only color change, use the color material tool on the requested body
renderers underneath the specified owner. Use an existing asset folder and give the new material its own
path. Both tools save the scene themselves. Leave transforms alone unless
the brief requests a transform change.

For a new scene, use the scene creation tool. The default template supplies
a camera and directional light. Use an unused asset path. Create a cube
floor with the scene primitive tool, supplying its position and scale.
For a built-in component on the prefab asset,
use the prefab ensure-component tool. For a scene script field that takes a
Rigidbody, pass its scene object path as the reference and select Rigidbody
as the reference type. Keep all scene work in the requested scene.
Select only the renderer paths for the requested parts. If material slots
are needed, read the Renderer component's serialized fields before choosing
them. For native Editor asset arguments, convert absolute Glob paths to
project-relative Assets paths.

Classify position requests by intent and honor any explicit coordinate space:

- **Move by a distance** means an additive offset. Default to the object's
  parent-local position axes. For “move three units in positive X”, read
  the current local position and add 3 to X while preserving Y and Z.
  A request for the object's own rotated axes, such as “move forward”,
  requires its orientation. Keep this distinct from parent-local axes.
- **Place at coordinates** means an absolute target. Default to world space.
  “Place at X 5, Y 0, Z 3” means world position (5, 0, 3). If the brief
  specifies only some axes, preserve the others in that same space.

Use the scene hierarchy to identify whether the target is a root. The native
transform setter takes local position and Euler rotation in degrees. Root
positions use world coordinates. For a parented target, convert a world point
into the parent's local coordinates with a verified Editor operation or a
fully known inverse parent transform. Convert a world offset as
a vector using the parent’s rotation and scale, without translating it. If the required conversion cannot be verified with
the available tools, report that gap before changing the object.

For offsets, read the object's Transform first with the native component
field reader and `component: Transform`. Read `m_LocalPosition` and, when
rotation matters, `m_LocalRotation`. Serialized rotation is a quaternion.
Preserve untouched position, rotation and scale values. Read the result back
in the requested space and save the intended scene.

Confirm that the intended scene is loaded and inspect it before making
changes. If the scene already satisfies the request, avoid duplicates. Choose
the native operations and arguments needed to complete the task. Save only
the intended scene and verify the result through Editor tool responses.
If a required operation is unavailable, report the gap.


For a CharacterEditorPackage grounded ability, preserve its manager-based
lifecycle. An explicit request with the original module prefab, editable
host prefab, and exact host object path is routed to the saved slot
registration recipe. Report the registration receipt. For a scene host,
report its structural preflight result. Do not attach the ability as a
loose component or instantiate a separate module object as a substitute.


## Visible prototype collision

When building a simple prototype, give each new solid collider a visible
shape that matches its physical footprint. For a 2D box, use a square
sprite on a SpriteRenderer with a compatible unlit sprite material.
For a 3D box, use a cube primitive with a BoxCollider and a visible
material. Use distinct colors for flooring and obstacles. Trigger-only
volumes may use separate visual indicators when the brief calls for them.
Reuse compatible sprites and materials from the project or installed
packages. Verify saved renderer, shape, material and collider alignment
before reporting success.

For 3D scene composition, surface assignments and lighting requests, load the corresponding scene-composition, surface-materials or lighting-baking-postprocessing skill. Use only available verified editor operations and report missing capabilities.

For newly created ordinary 3D meshes and skinned-mesh surface materials in URP, require the exact Universal Render Pipeline/Lit shader and verify the saved assignment.
