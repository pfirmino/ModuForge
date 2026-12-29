---
name: lighting-baking-postprocessing
description: Design coherent Unity URP lighting, validate static and dynamic lighting, configure baked lighting and Volume post-processing.
---

Confirm the target Unity project, active render pipeline, renderer type,
quality level and requested scene. Use the current Unity tool schemas;
query available commands by capability and inspect help before use.
Do not change the project pipeline or convert shared materials as a
side effect of lighting work. Reuse approved lighting and Volume assets.

Start from the intended experience and gameplay camera. Choose a key light,
fill and environmental contribution suited to the scene. Use contrast to
separate interactive objects, hazards and background. Check shadow direction,
shadow resolution, light range and overlap, exposure, color temperature
and clear silhouettes. Prefer consistent directional lights in prototype
outdoor scenes and scoped local lights indoors. Avoid unnecessary lights
and expensive shadows when gameplay readability is already adequate.

For baking, inspect static flags, lightmap UVs, existing Lighting Settings,
Lighting Data assets, light probes and reflection probes. Choose baked or
mixed lights for static geometry, realtime lights for moving gameplay aspects,
and appropriate probes for moving renderers. Preserve an existing lighting
asset unless the brief authorizes replacement. Confirm the available native
bake operation, initiate it, monitor progress to completion, inspect errors
and save the actual generated artifacts and scene references. Reopen or query
the saved scene to verify lightmaps, lighting data and probe assignments.
A requested bake is incomplete until its persisted output is verified.

In URP use a compatible Volume and persistent VolumeProfile for post-processing.
Enable camera post-processing when required. Add only justified overrides:
color adjustments, tone mapping, restrained bloom, vignette or similar effects
within the installed renderer's supported capabilities. Preserve HUD and
gameplay readability. Compare before/after scene renders, check bright/dark
regions and camera framing, then verify the saved profile and camera settings.
Report missing command support, shader errors and untested effects rather
than claiming success from a parameter assignment. The Sculta importer uses neutral studio lighting for prop checks. For an explicit new URP environment scene, the guarded environment workflow selects lighting and framing, persists a VolumeProfile, generates secondary lightmap UVs on scene-local mesh copies, bakes lighting, reopens the scene and verifies lightmap indices and before/after render differences. It can clone an existing URP pipeline and renderer and repair a missing PostProcessData resource without altering their source assets; report the active pipeline change. Verify arbitrary lighting/effect requests separately.
