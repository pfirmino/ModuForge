
# ModuForge Character

Version 0.1.0 is a draft Unity 6 package. It contains one original module
for horizontal 2D movement. Common search terms include side-scroller,
walk, horizontal movement and acceleration. Its source was written for
ModuForge and uses Unity Physics2D.

## Assembly

Install this package folder through Unity Package Manager. On a
dedicated 2D actor, configure a dynamic Rigidbody2D and the project's
chosen Collider2D. Add HorizontalMotor2D once. An input or AI adapter
calls SetHorizontalIntent with a normalized value between −1 and 1.
Pass zero when movement input ceases.

The motor owns world-space horizontal velocity while enabled. Gravity,
vertical velocity, collision shape, input bindings, animation and jump
remain the host project's responsibility. Avoid using it with another
component that writes horizontal velocity on the same body.

Maximum Speed and Acceleration can be tuned in the Inspector.
Acceleration also controls braking when the input returns to zero.
Disabling the motor clears its intent and releases control of velocity.

## Verification

Before validating a release, install the same package in two independent
Unity projects. Verify compilation, Inspector defaults, acceleration,
input clamping, braking, and preservation of vertical velocity.
Record the Unity version and both project fixtures in the M4 benchmark.

## Side-view template components

Use SideViewActor with the motor on a dynamic Rigidbody2D. Use a
CapsuleCollider2D for the player body and assign a ground-probe Transform below the body, and
select ground layers that exclude the actor. Bind the shared run and
optionally a spawn Transform. Add SideViewCamera to a camera and
assign the actor as its target. Add ObjectiveTrigger2D beside each
PrototypeObjective and configure its Collider2D as a trigger.

See the [side-view composition](Recipes/side-view.json) for primitive
sizes, placements and required references. The scene recipe is a
reviewable specification for later harness assembly.
