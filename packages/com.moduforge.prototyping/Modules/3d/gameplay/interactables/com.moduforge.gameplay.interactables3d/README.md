# ModuForge Trigger Occupancy 3D

Signal when the first accepted collider enters a 3D trigger and when the last leaves.

## Assembly

Attach this component to an object with a 3D Collider configured as a trigger. At least one participant in an overlap needs a Rigidbody. Configure accepted layers and connect the two Inspector events. Occupancy is tracked per collider and cleared silently when the component is disabled. Wire game-specific interactions to the events.

Original ModuForge module. Draft for Unity 6.
