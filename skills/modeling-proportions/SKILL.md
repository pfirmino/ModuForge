---
name: modeling-proportions
description: Design readable local procedural 3D props with physical proportions, semantic component placement, coherent geometry and visual acceptance.
---

Use the project brief, approved references and actual dimensions. Choose the object
family before choosing geometry. Identify the principal silhouette, load-bearing
structure, panels, connectors, functional negative space and small details.
A component's thickness must be measured on its thin axis; depth is horizontal
and height is vertical. Use world units in metres. Keep the pivot at the supporting
surface unless a moving mechanism requires another pivot.

For common supported families, the guarded Sculta route selects a reusable
parameterized geometry family with model-chosen proportions and palette:
seating furniture, cylindrical vessels, small single-story buildings and four-wheel vehicles. The family compiler resolves
physical part placement, component size, and joint geometry. Use a freeform
grid or native Sculta source when the family does not match the brief.
Do not reinterpret an unrelated object as a supported family.

Use proportion categories to keep small details subordinate to primary geometry.
A seat needs a usable open area, thin back panel and stable supports. Vertical
supports should extend from ground to the structural panel they carry.
Vessels need a dominant body, a stable base and visibly smaller fittings.
Architectural roof profiles and horizontal vehicle wheel axes have dedicated Sculta operations. For symmetric structures, mirror a component only when its center is away
from the symmetry plane. Avoid coplanar overlapping faces and duplicate parts.
Keep all intended supports connected. Treat a bounds contact graph as a
conservative screen, not proof of mesh intersection.

Follow using-sculta for installed command syntax, strict export and mesh
verification. Preserve editable source. Verify exact dimensions, triangle budget,
named parts, normal direction and per-part material colors. Render front, side,
rear and three-quarter views, then ask the local visual specialist for observable
features, believable proportions, gaps, visible defects and functional voids.
Reject ambiguous or missing requested features. Include objective measurements
in the acceptance receipt; a positive visual judgment cannot override them.
For repeated failures choose a different supported plan or report the missing
capability after bounded retries.


Extend supported families using reusable semantic shape parameters and
assembly constraints rather than a fixed per-brief solution. Adapt the
Blender Toolbox reference workflow: plan parts and geometry, validate each
stage, render fixed views, critique actual defects, revise bounded
parameters or the geometry structure, and keep the verified editable result.
Use existing Unity/Sculta commands and local Qwen models only.


For refinement of known procedural prefabs, request the existing source
prefab and a distinct output variant path. Locate the saved authoring
manifest or verified prior source receipt. Identify explicitly targeted
parts and preserve all other mesh references. Compare the saved variant
link, dimensions, materials, local transforms, serialized object
references, and applicable collider/Rigidbody settings. Use the actual
Play Mode physics comparison for a physics-bearing source and variant.


## Image-guided modeling

When the orchestrator supplies an object crop and scene reference, use
them as the geometry specification together with the typed part
hierarchy, image-space landmarks, estimated proportions and material
roles. Preserve the object's recognizable silhouette and significant
components. Select a parameterized family only if it matches the
reference; otherwise use shared grids, compound primitives or native
Sculta modeling operations. Build primary forms before details and
preserve coherent connections and functional space. For a 2D target,
project the same semantic blockout into editable shapes and layers
according to the requested camera. Compare a reference-aligned preview
with the crop through local Qwen-VL and measurable landmark/part-ratio
checks. Refine the identified geometry or proportion discrepancies
within the shared budget. Keep the editable source, reference identity
and verification receipts for assembly.
