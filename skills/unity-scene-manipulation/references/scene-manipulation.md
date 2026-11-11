# Unity CLI scene manipulation reference

1. Check connection with `unity pipeline editors`.
2. Discover the available commands and syntax in the installed Unity CLI. Do not assume command names or argument shapes.
3. Inspect the currently loaded scene, hierarchy and target object before mutation.
4. Prefer small Editor API operations that register Undo and mark affected scenes dirty.
5. The user has confirmed this works for registered Undo operations:
   `unity command script eval "UnityEditor.Undo.PerformUndo();"`
6. Verify object creation, component attachment, serialized references and scene save.
7. Do not assume Editor Undo reverses direct filesystem edits, code changes or operations not registered with Undo.
8. If API commands are unavailable, stop and report the missing capability rather than inventing syntax.

Example Unity Editor C# concepts (adapt to the verified execution interface):
- `Undo.RegisterCreatedObjectUndo(go, "Create object")`
- `Undo.AddComponent<MyComponent>(go)`
- `Undo.RecordObject(component, "Set field")`
- `EditorSceneManager.MarkSceneDirty(scene)`
- `EditorSceneManager.SaveScene(scene)`

For references, prefer `SerializedObject`/`SerializedProperty` or direct Editor C# assignment followed by explicit verification.
