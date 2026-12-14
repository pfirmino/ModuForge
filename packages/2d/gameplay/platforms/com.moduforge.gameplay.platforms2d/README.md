# ModuForge Shuttle Platform 2D

Move a 2D platform back and forth between two points at a fixed speed.

## Assembly

Set a Rigidbody2D to Kinematic and attach this component. Add a collider and matching visible sprite for a solid platform. Set the world-space travel offset and one-way duration. The path starts at the body's position when enabled. The module drives the platform only. Passenger carrying depends on the character controller and friction in the consuming project.

Original ModuForge module. Draft for Unity 6.
