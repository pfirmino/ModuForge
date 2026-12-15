# M4 minimum playable prototype sets

M4 defines two reference templates composed from versioned ModuForge
Unity packages and one shared UI set. Begin with a 2D side-view template
and a 3D third-person template. Each demonstrates a complete short
gameplay loop. Alternate camera perspectives, vehicles, combat,
simulation effects and polished presentation can extend the library
after the minimum sets pass.

Both templates start in a small visible level. The player moves, jumps
over an obstacle, collects one item, and reaches an exit. Falling into
a hazard ends the run. Both outcomes present a restart action. Pause
and resume work during play.

| Required capability | 2D side-view template | 3D third-person template |
| --- | --- | --- |
| Actor and input | A primitive player prefab with Rigidbody2D and CapsuleCollider2D. An input adapter submits move, jump, and pause actions. | A primitive player prefab with the built-in capsule of Unity’s CharacterController. An input adapter submits move, jump, look, and pause actions. |
| Movement | Horizontal movement, grounded detection, jump, and gravity. | Grounded movement relative to the camera, turning, jump, and gravity. |
| Camera | Orthographic follow with an Inspector-tunable offset. | Third-person follow and orbit with an Inspector-tunable distance and a simple obstruction check. |
| Level pieces | Visible floor, obstacle, spawn point, pickup, hazard and exit. Solid primitives use aligned 2D colliders. | The same pieces using visible 3D primitives and aligned 3D colliders. |
| Interaction | Dimension-specific trigger pickup, hazard and exit wiring. | Dimension-specific trigger pickup, hazard and exit wiring. |
| Run state | Shared start, pause, resume, pickup count, victory, failure and restart contracts. | The same shared contracts. |
| Feedback | Sprite highlight or flash for a pickup. | A one-shot particle burst for a pickup. |

## Shared UI set

Use one UI Toolkit package for both templates. The start screen contains
Play. The HUD shows the collectible count and a progress indicator. The
pause overlay has Resume and Restart. The result panel shows victory or
failure with Restart. UI buttons call the shared run actions and render
the run state supplied to them. Loading screens, health bars and timers
can reuse the shared controls when a brief needs those features.

## Package and recipe boundaries

Group closely related components into cohesive packages. Each template
recipe selects the dimension-specific actor, input, camera and interaction
packages and the shared run-state and UI packages. The packages use
colocated contracts for dependencies, Inspector values and units, and
ownership of input, transforms and physics. Each recipe pins validated
package revisions and applies named bindings through the harness.
Cross-dimension packages have one maintained source location and record
both supported contexts in their contracts.

The first draft components now cover the named gameplay, input, camera,
objective, and UI roles. The [side-view composition](../packages/2d/gameplay/characters/com.moduforge.gameplay.character/Recipes/side-view.json)
and [third-person composition](../packages/3d/gameplay/characters/com.moduforge.gameplay.character3d/Recipes/third-person.json)
specify visible level geometry and required scene bindings. The recipes
drive blank-scene assembly and Play Mode verification through the M4
Unity router. The router uses the installed package revisions and an
existing output folder. It writes a new scene and a companion
PanelSettings asset, then verifies the saved scene and runs the same
interaction checks for each dimension.

Use these briefs with the Unity orchestrator from the Unity project root:

- `Build the 2D side-view prototype at Assets/M4Tests/SideView.unity using the reusable ModuForge packages.`
- `Build the 3D third-person prototype at Assets/M4Tests/ThirdPerson.unity using the reusable ModuForge packages.`

Install the selected controller package, the shared prototype and HUD
packages, and Unity's Input System. The 2D route also uses the ModuForge
2D primitives and sprite flash packages. The 3D route uses the particle
burst package. Open the intended Unity project with Pipeline
running and a saved, unmodified scene. Create the destination folder
before submitting the brief. Choose a fresh destination for each run.

Direct Unity router tests cover the shared UI, 3D camera orbit from
virtual mouse input, and activation and reset of both pickup effects.
Both effects use the objective's accepted event. The 2D player flashes
when collecting the item, and the 3D pickup emits a one-shot burst at
the pickup location. Both recipes also passed from the normal local
OpenCode entry point. [Unattended OpenCode benchmark](BENCHMARKS.md#m4-unattended-opencode-acceptance)

## Watch a saved prototype playtest

Set `MODUFORGE_WATCH_PLAY_MODE=1` when launching OpenCode and submit
one replay brief at a time from the Unity project root.

- `Replay the 2D side-view prototype at Assets/M4Tests/OpenCodeSideB.unity.`
- `Replay the 3D third-person prototype at Assets/M4Tests/OpenCodeThirdB.unity.`

Use the actual scene paths in your project. The harness checks the saved
scene, opens Play Mode, and drives the interaction suite. Watch mode
brings the Editor forward and holds the start and result screens for
viewing. Replay checks that the saved scene and companion panel files
keep their hashes.

## Copy a 2D palette to a saved 3D prototype

Submit a brief such as `Copy the color palette from Assets/M4Tests/OpenCodeSideB.unity to Assets/M4Tests/OpenCodeThirdB.unity as mesh materials.`

The router reads sprite colors from the saved source scene and matches
target meshes by their full hierarchy paths. It opens the target if
needed, clones each mesh's existing material into a distinct scene-local
asset, and verifies the saved assignments against the source palette.
The source opens privately for inspection. Play Mode, unsaved scene
edits, ambiguous matches, and an existing output palette block the
transfer before material creation.

## Optional fixture variants

The library also includes 2D and 3D portal triggers, kinematic shuttle
platforms, simple 2D and 3D car prefabs, and dynamic physics primitives.
Use these when the brief
calls for traversal, moving terrain, or physical props. Keep the minimum
template loop small. Verify each variant separately in the matching
physics dimension.

## Acceptance

1. From normal local OpenCode, submit a brief for each template in a clean
   Unity project. The harness discovers the reviewed packages, checks
   dependencies before writing, assembles a disposable scene, and
   independently verifies the saved result.
2. In Play Mode, drive input, confirm movement, obstacle clearance,
   camera follow, 3D camera orbit, and one pickup. Verify the pickup effect and confirm that the HUD updates. Exercise
   pause and resume, victory at the exit, failure at the hazard, and
   restart with reset state.
3. Repeat with clean destinations and a missing-dependency case. A
   missing component must stop before any scene write. Record receipts,
   confirm original assets remain unchanged, and restore Editor state.
   Run the shared UI package in both templates. Use local models and
   require zero operator corrections after launching each brief.

TubbyNinja may host disposable tests. Its project-owned scripts, assets,
scenes, and design do not supply module implementations. Build the two
reference templates from ModuForge-owned components.
