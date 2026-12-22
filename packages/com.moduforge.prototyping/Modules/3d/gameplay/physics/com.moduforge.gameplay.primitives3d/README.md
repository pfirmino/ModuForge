# ModuForge Physics Primitives 3D

## Assembly

Call PhysicsPrimitives3D.CreateCube or CreateSphere from the Unity Editor.
The factory creates an Undoable GameObject with a mesh, a BoxCollider or
SphereCollider, and a dynamic Rigidbody. The normal result can be saved
as a prefab using Unity's prefab APIs.

The factory uses the built-in primitive material and resolves Lit for
URP. Pass an explicit compatible material for other custom render
pipelines. The factory itself is Editor-only. The resulting GameObject
uses runtime Unity components.
