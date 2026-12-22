# ModuForge Prototype Run

Shared by the 2D side-view and 3D third-person baselines. The package
owns phase transitions, collectible totals and default Input System
actions. It was developed from scratch for ModuForge.

## Assembly

Place one PrototypeRun in the fixture. Set the required collectible
count and bind the same run to the actor, objectives and run screen.
Restart resets registered actors and pickups in place. The run owns
Unity's time scale while paused, and restores the prior value on
resume, restart or disable. Use one active run per play session.

Add PrototypeInput and bind its actor. Default movement uses WASD,
arrows or the gamepad left stick. Jump uses Space or the gamepad south
button, pause uses Escape or Start, and 3D look uses mouse delta.
The project needs Input System or Both in Active Input Handling.
Supplied InputActionReferences must be enabled by the consuming
project. The default action map is enabled and disabled by the
component.

A PrototypeObjective accepts only actors bound to its run. Pickups
increment once and restore on restart, hazards fail the run, and
exits win once the collectible requirement is met. Place the pickup
visual on a child so hiding it leaves the trigger and script active.
The accepted event is available for feedback such as a particle burst
or a flash on another visible renderer.
