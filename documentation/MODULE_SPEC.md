# Module specification

Version: 0.1 | 2026-12-08 | Living specification

## Unit of reuse
A module is a versioned, tested Unity component or coherent group of components with a narrow responsibility. A recipe is a prewritten procedure or executable assembly action; snippets are reusable reviewed fragments, not permission to generate arbitrary code.

Proposed colocated layout (illustrative):
```text
packages/com.moduforge.prototyping/Modules/2d/gameplay/characters/com.moduforge.gameplay.wall-run/
  README.md
  module.json
  Runtime/WallRun.cs
  Editor/WallRunAssembly.cs
  Tests/EditMode/
  Tests/PlayMode/
  Recipes/attach-wall-run.json
```
No aggregated manifest is required. Local metadata is read only after discovery.

## Shared package source

ModuForge-owned reusable modules live in the single versioned Unity Package
Manager package `packages/com.moduforge.prototyping`. There is one package
manifest and each module has a colocated contract. During development,
independent Unity projects can install the same local folder. Benchmark
and release consumers should pin a tested revision. Keep fixture scenes
and project-specific input or configuration in the consuming project.
OpenCode scopes discovery to the relevant module and reads its contract
on demand.

The [library layout](../packages/README.md) starts with `2d` and
`3d`. Each dimension contains `gameplay`, `effects`, and `ui`,
with category folders added as modules are introduced.

## Required local documentation
Stable ID, version, supported Unity versions, purpose, use cases and exclusions; public interfaces; dependencies and conflicts; configuration ranges/units; lifecycle and ownership; assembly recipe; test commands and evidence; license and provenance. Include common search synonyms in README. Keep documentation concise and link to source ranges when necessary.

Example local descriptor (illustrative, not an existing module):
```json
{"id":"movement.wall_run","version":"0.1.0","status":"draft","provides":["vertical_wall_run"],"requires":[{"contract":"character_motor","version":">=1.0 <2.0"}],"conflicts":[],"recipe":"Recipes/attach-wall-run.json","parameters":{"speed_mps":{"type":"number","min":1,"max":10}},"evidence":null}
```

## Lifecycle
Draft -> reviewed -> tested -> validated -> deprecated. Validated status requires version-specific evidence and a reproducible test fixture. A source, dependency or contract change invalidates affected evidence. Development Mode changes require user authorization; only validated releases enter normal assembly.

## Initial candidates
Input, character motor, jump, camera, health, damage, projectile, patrol enemy, collectibles, progression, UI, spawn, hazards, moving platforms, game state. Start with movement/jump/camera and one interaction; add others only after proof of concept. Wall-run is a useful regression case, not a mandatory first feature.

## Saved-scene module contracts

A scene can carry a version 1 contract beside the asset. For
`Assets/Scenes/Level1.unity`, use `Assets/Scenes/Level1.moduforge.json`.
Set `schemaVersion` to 1, `asset` to the project-relative scene path,
and `objects` to the required hierarchy paths, compiled component types,
and Inspector bindings. The Level 1 contract covers the existing player
controller and 2D physics components, the camera target, and the exit
trigger's session reference.

Through the normal OpenCode Unity orchestrator, request
`Assemble an isolated copy of Assets/Scenes/Level1.unity at Assets/Tests/Level1Copy.unity using its module contract.`
The destination folder must exist and the scene path must be unused.
The router finds only the sidecar next to the named source. It checks
the saved bindings before the write, copies the existing scene through
Unity, then applies the same contract to the saved copy. It reports
the failed checks before copying when the source fails preflight. The
recipe preserves existing assembly and prefabs in the copy. It does
not implement assembly from a blank scene.
