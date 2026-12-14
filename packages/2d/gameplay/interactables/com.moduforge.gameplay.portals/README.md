# ModuForge Portals

## Assembly

Put Portal2D or Portal3D on an entry with a trigger collider. Enable
trigger interactions with an appropriate physics body. Set an arrival
Transform, preferably clear of the destination trigger. Add PortalTransit
to each traveller's Rigidbody2D, Rigidbody, or 3D CharacterController
GameObject. An individual traveller's cooldown prevents immediate
return trips, including from a second collider on the same body.
Use one portal facing each direction for a two-way connection.

Teleport changes position only. Rigidbody momentum is preserved by
default and can be cleared. A CharacterController retains motion state
owned by its separate movement script. Accepted Layers filters the
traveller root. A destination with no trigger can use a bare Transform.
