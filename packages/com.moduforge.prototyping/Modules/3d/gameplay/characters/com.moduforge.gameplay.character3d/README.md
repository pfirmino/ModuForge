# ModuForge Third Person 3D

An original Unity 6 third-person actor, orbit camera and objective
trigger for the 3D prototype baseline.

## Assembly

Add ThirdPersonActor and a CharacterController to a visibly rendered
actor. CharacterController supplies the player’s capsule-shaped collision volume. Assign its shared run, spawn point and the orbit camera as the
movement heading. Add ThirdPersonCamera to a perspective camera,
target the actor, and configure an obstruction mask that excludes the
player and other objects that should not block the camera. Bind the
camera as PrototypeInput's look receiver.

Use ObjectiveTrigger3D and PrototypeObjective alongside a trigger
Collider. Give a standalone objective a kinematic Rigidbody so the
trigger can participate in 3D physics without moving. Keep collision
shape, layer selection and the visible marker in the fixture.

See the [third-person composition](Recipes/third-person.json) for
primitive placements and references. The scene recipe specifies the
assembly that the harness will later automate.
