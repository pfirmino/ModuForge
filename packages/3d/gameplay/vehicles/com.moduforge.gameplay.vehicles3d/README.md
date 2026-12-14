# ModuForge Prototype Car 3D

## Assembly

Place `Runtime/Prefabs/PrototypeCar3D.prefab` above a solid floor.
Use W/S or Up/Down for forward/reverse and A/D or Left/Right to steer. A gamepad left stick is also supported.
The prefab includes PrototypeVehicleInput. For an AI driver or scripted
test, disable that adapter and call SetDriveInput. Enable Unity's Input
System or Both in Active Input Handling to use the provided adapter.

Stable planar driving with a single Rigidbody and BoxCollider. Wheels are visual. In a custom render pipeline, use that project’s compatible mesh material if needed.

Tune speed and acceleration on the controller in the Inspector.
