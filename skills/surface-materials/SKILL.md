---
name: surface-materials
description: Assign coherent local Unity and Sculta materials, preserve texture maps and UVs, and verify pipeline-compatible shading.
---

Use the active render pipeline and discover existing project materials,
textures and shaders. Select a shader compatible with the intended surface
and pipeline. For every newly created ordinary 3D mesh or skinned-mesh material in active URP, require the exact shader `Universal Render Pipeline/Lit` (Inspector: Universal Render Pipeline / Lit). Verify the supported shader and saved renderer material binding. Use specialized shaders for 2D sprites, particles and explicitly requested custom effects. Use the typed material/color tool for
scene-local color assignments. Keep existing shared materials intact when
creating a variation; assign a new material asset to the intended slots.

Choose colors according to the requested role and distinguish linear GLB
baseColorFactor from sRGB authoring colors. The Sculta import route applies
the color conversion and verifies saved mesh normals, material assets and
bindings. Explicit color requirements are constraints when a supported
family palette can express them. Reuse licensed project textures; do not
fetch assets or use paid or neural 3D generation services.

For texture work inspect the mesh UV channel and material slots. Use suitable
planar, box, cylindrical or authored UV mapping when supported; avoid
stretched patterns and inconsistent texel density. Before editing imported
materials, record existing texture slots, tiling/offset, metallic, smoothness,
normal map and emission. Color textures use sRGB; data textures such as normal
or mask maps use appropriate import settings. Verify alpha mode and normal
map type. For generated geometry, confirm an actual UV channel and texture
bindings before claiming a textured result; the verified Sculta GLB subset imports geometry, normals, UV0 and tangents. For an explicit texture request the local model selects each part’s pattern, finish and tiling. Discover suitable existing Texture2D assets first; reuse a verified exact pattern match or generate a new local procedural texture. Save and verify the actual URP Lit base-map binding, UV channel, tangent channel, color and PBR values. Imported arbitrary texture sets, advanced UV editing and normal-map authoring still require their own validation.

Inspect material properties and render the result under neutral lighting
and the intended gameplay lighting. Reject pink shaders, unreadable color,
wrong material slots, missing maps and surface artifacts. Preserve assets
and capture actual saved verification evidence.
