var three = UnityEditor.PrefabUtility.LoadPrefabContents(prefab3);
var two = UnityEditor.PrefabUtility.LoadPrefabContents(prefab2);
try
{
    var meshes = three.GetComponentsInChildren<UnityEngine.MeshRenderer>(true);
    var sprites = two.GetComponentsInChildren<UnityEngine.SpriteRenderer>(true);
    if (meshes.Length == 0 || meshes.Length != sprites.Length)
        throw new System.InvalidOperationException("Saved 3D and 2D part counts differ.");
    var names = new System.Collections.Generic.HashSet<string>();
    foreach (var mesh in meshes)
    {
        if (!names.Add(mesh.name)) throw new System.InvalidOperationException("The prefab contains ambiguous part names.");
        var matches = System.Array.FindAll(sprites, sprite => sprite.name == mesh.name);
        if (matches.Length != 1 || matches[0].sprite == null || mesh.sharedMaterial == null)
            throw new System.InvalidOperationException("Missing matching visible part: " + mesh.name);
        var spriteBounds = matches[0].bounds;
        var meshBounds = mesh.bounds;
        if (UnityEngine.Mathf.Abs(spriteBounds.center.x - meshBounds.center.z) > 0.025f ||
            UnityEngine.Mathf.Abs(spriteBounds.center.y - meshBounds.center.y) > 0.025f ||
            UnityEngine.Mathf.Abs(spriteBounds.size.x - meshBounds.size.z) > 0.025f ||
            UnityEngine.Mathf.Abs(spriteBounds.size.y - meshBounds.size.y) > 0.025f)
            throw new System.InvalidOperationException("Saved projection differs from the 3D grid for " + mesh.name);
    }
    return new { partCount = meshes.Length, matchingProjection = true };
}
finally
{
    UnityEditor.PrefabUtility.UnloadPrefabContents(two);
    UnityEditor.PrefabUtility.UnloadPrefabContents(three);
}
