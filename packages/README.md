# Shared Unity module library

All ModuForge Unity components are installed together through the single
`com.moduforge.prototyping` package, displayed as ModuForge in Package Manager.
Modules retain their contracts, source, recipes and tests within it.

```text
packages/
  com.moduforge.prototyping/
    package.json
    Modules/
      2d/
        gameplay/
          characters/
            com.moduforge.gameplay.character/
        effects/
        ui/
      3d/
        gameplay/
        effects/
        ui/
    PrototypeGrids/
    Runtime/
```

Both dimensions use the same domain categories.

| Domain | Example categories |
| --- | --- |
| Gameplay | Characters, vehicles, buildings, platforms, vegetation, interactables, pickups, projectiles, and hazards |
| Effects | Water, fire, fireworks, smoke, impact effects, and ambient particles |
| UI | Main menus, in-game and pause menus, HUD, health and progress bars, loading screens and indicators, counters, timers, and currency displays |

Create category folders as modules are added. Use this layout to
scope filesystem discovery, then read the selected module's
`module.json` for its purpose, compatibility, and requirements.
UI that serves a specific game dimension belongs with that dimension.
For a UI component compatible with both dimensions, reuse the same
module from either kind of project and document the supported
contexts in its contract. Keep a single maintained implementation.

Folder names describe module categories. Unity installs the one package;
module IDs, assembly names, and asset GUIDs remain stable. See the
[installation guide](../documentation/INSTALL.md) for upgrading legacy projects.

## Implemented modules

| Category | Module | Reusable behavior |
| --- | --- | --- |
| 2D gameplay → characters | [Character](com.moduforge.prototyping/Modules/2d/gameplay/characters/com.moduforge.gameplay.character/README.md) | Horizontal motor, side-view movement and jump, follow camera, and 2D objective triggers |
| 2D gameplay → platforms | [Shuttle Platform 2D](com.moduforge.prototyping/Modules/2d/gameplay/platforms/com.moduforge.gameplay.platforms2d/README.md) | Kinematic back-and-forth movement |
| 3D gameplay → characters | [Third Person 3D](com.moduforge.prototyping/Modules/3d/gameplay/characters/com.moduforge.gameplay.character3d/README.md) | Camera-relative movement, grounded jump, orbit camera, and 3D objective triggers |
| 2D gameplay → sessions | [Prototype Run](com.moduforge.prototyping/Modules/2d/gameplay/sessions/com.moduforge.gameplay.prototype/README.md) | Shared 2D/3D run lifecycle, input, pickups, hazards, and exit state |
| 3D gameplay → interactables | [Trigger Occupancy 3D](com.moduforge.prototyping/Modules/3d/gameplay/interactables/com.moduforge.gameplay.interactables3d/README.md) | First-enter and last-exit events with layer filtering |
| 2D effects → impacts | [Sprite Flash](com.moduforge.prototyping/Modules/2d/effects/impacts/com.moduforge.effects.sprite-flash/README.md) | Retriggerable flash that restores the source tint |
| 3D effects → particles | [Particle Burst](com.moduforge.prototyping/Modules/3d/effects/particles/com.moduforge.effects.particle-burst/README.md) | One-shot particles for 2D or 3D scenes |
| 2D UI → HUD | [HUD Values](com.moduforge.prototyping/Modules/2d/ui/hud/com.moduforge.ui.hud-values/README.md) | UI Toolkit progress, counters, and prototype start, pause and results screens in both dimensions |

| 3D gameplay → platforms | [Shuttle Platform 3D](com.moduforge.prototyping/Modules/3d/gameplay/platforms/com.moduforge.gameplay.platforms3d/README.md) | Kinematic back-and-forth movement in 3D |
| 2D and 3D gameplay → interactables | [Portals](com.moduforge.prototyping/Modules/2d/gameplay/interactables/com.moduforge.gameplay.portals/README.md) | Dimension-specific teleport triggers with a shared traveller cooldown |
| 2D gameplay → physics | [Physics Primitives 2D](com.moduforge.prototyping/Modules/2d/gameplay/physics/com.moduforge.gameplay.primitives2d/README.md) | Visible square and circle with aligned colliders and Rigidbody2D |
| 3D gameplay → physics | [Physics Primitives 3D](com.moduforge.prototyping/Modules/3d/gameplay/physics/com.moduforge.gameplay.primitives3d/README.md) | Visible cube and sphere with matching colliders and Rigidbody |

| 2D gameplay → vehicles | [Prototype Car 2D](com.moduforge.prototyping/Modules/2d/gameplay/vehicles/com.moduforge.gameplay.vehicles2d/README.md) | Side-view Rigidbody2D car prefab with horizontal drive |
| 3D gameplay → vehicles | [Prototype Car 3D](com.moduforge.prototyping/Modules/3d/gameplay/vehicles/com.moduforge.gameplay.vehicles3d/README.md) | Rigidbody car prefab with throttle, reverse and steering |

These modules are draft until their scene-driven and OpenCode integration
checks are recorded. The category examples above include planned modules.

The [M4 prototype baselines](../documentation/M4_PROTOTYPE_BASELINES.md)
define which modules must work together for the first playable 2D
and 3D templates.

Draft composition recipes are available for the [side-view template](com.moduforge.prototyping/Modules/2d/gameplay/characters/com.moduforge.gameplay.character/Recipes/side-view.json) and the [third-person template](com.moduforge.prototyping/Modules/3d/gameplay/characters/com.moduforge.gameplay.character3d/Recipes/third-person.json).

## M5 shared prototyping

[ModuForge Prototyping](com.moduforge.prototyping/README.md) contains the shared library, grid families, audio and effects in one package.
