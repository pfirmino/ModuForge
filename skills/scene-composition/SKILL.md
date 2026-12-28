---
name: scene-composition
description: Assemble readable 3D Unity scenes from existing and verified procedural assets with correct scale, placement, hierarchy and camera framing.
---

Inspect the requested project's actual scene and open editor first. Use the
existing Unity scene tools and their current schemas; discover assets by
bounded path search. Reuse validated prefabs and supported components.
Open the requested scene if needed, use its exact asset path, and inspect
the hierarchy before edits. Preserve prefab links and existing gameplay.

Derive the scene layout from player scale, movement requirements, camera,
interaction distances and intended sightlines. Place large landmarks first,
then supporting objects, then small details. Maintain walkable clearances,
ground contact, coherent orientation and a consistent metre scale.
Place prefabs through scene instantiation; use scene-specific overrides
when a change should not affect the shared asset. Keep root transforms and
meaningful hierarchy names; do not accidentally duplicate an existing object.

Use existing colliders where suitable. For new collision, choose a simple
primitive or suitable compound shape according to gameplay. Confirm moving
objects have compatible physics and no initial penetrations. Frame play
areas with a clear camera and avoid occluding essential gameplay information.
Inspect multiple views and the gameplay camera; save only the requested scene.
Verify object paths, linked prefab assets, transforms, bounds, references and
camera framing from saved state. For gameplay, verify relevant interactions
in Play Mode using the existing harness. Report unavailable operations.
