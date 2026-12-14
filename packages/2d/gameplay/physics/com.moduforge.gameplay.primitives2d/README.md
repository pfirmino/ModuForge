# ModuForge Physics Primitives 2D

## Assembly

Call PhysicsPrimitives2D.CreateSquare or CreateCircle from the Unity
Editor. The factory creates an Undoable GameObject with a SpriteRenderer,
an aligned BoxCollider2D or CircleCollider2D, and a dynamic Rigidbody2D.
The normal result can be saved as a prefab using Unity's prefab APIs.

The factory uses the package's original square and circle sprites and
resolves the unlit sprite material for URP. Pass an explicit compatible material for
other custom render pipelines. The factory itself is Editor-only. The
resulting GameObject uses runtime Unity components.
