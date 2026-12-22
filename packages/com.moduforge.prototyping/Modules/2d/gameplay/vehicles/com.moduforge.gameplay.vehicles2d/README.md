# ModuForge Prototype Car 2D

## Assembly

Place `Runtime/Prefabs/PrototypeCar2D.prefab` above a solid floor.
Use A/D or Left/Right to drive left and right. A gamepad left stick is also supported.
The prefab includes PrototypeVehicleInput. For an AI driver or scripted
test, disable that adapter and call SetDriveInput. Enable Unity's Input
System or Both in Active Input Handling to use the provided adapter.

The tires are visual. The Rigidbody2D is driven horizontally and remains affected by gravity.

Tune speed and acceleration on the controller in the Inspector.
