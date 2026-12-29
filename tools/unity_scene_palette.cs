var targetScene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(target);
bool opened = false;
if (apply)
{
    if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
        throw new System.InvalidOperationException("Stop Play Mode before changing scene materials.");
    for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
        if (UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
            throw new System.InvalidOperationException("Save or discard open scene edits before copying a palette.");
}
if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(source) == null ||
    UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(target) == null)
    throw new System.InvalidOperationException("Both scene assets must exist.");

string HierarchyPath(UnityEngine.Transform transform)
{
    var names = new System.Collections.Generic.Stack<string>();
    for (var current = transform; current != null; current = current.parent)
        names.Push(current.name);
    return string.Join("/", names);
}

string PaletteKey(string path)
{
    var slash=path.IndexOf('/');
    var root=slash<0?path:path.Substring(0,slash);
    var tail=slash<0?"":path.Substring(slash);
    if(root.EndsWith(" 2D",System.StringComparison.OrdinalIgnoreCase) ||
       root.EndsWith(" 3D",System.StringComparison.OrdinalIgnoreCase))
        root=root.Substring(0,root.Length-3);
    return root+tail;
}
var sourceScene = UnityEditor.SceneManagement.EditorSceneManager.OpenPreviewScene(source);
var previewTarget = UnityEditor.SceneManagement.EditorSceneManager.OpenPreviewScene(target);
var colors = new System.Collections.Generic.Dictionary<string, UnityEngine.Color>(System.StringComparer.Ordinal);
var expected = new System.Collections.Generic.SortedDictionary<string, UnityEngine.Color>(System.StringComparer.Ordinal);
var verified = new System.Collections.Generic.Dictionary<string, string>();
var distinct = new System.Collections.Generic.HashSet<string>();
var matched = new System.Collections.Generic.HashSet<string>(System.StringComparer.Ordinal);
try
{
    foreach (var root in sourceScene.GetRootGameObjects())
    foreach (var sprite in root.GetComponentsInChildren<UnityEngine.SpriteRenderer>(true))
    {
        var path = PaletteKey(HierarchyPath(sprite.transform));
        if (colors.ContainsKey(path))
            throw new System.InvalidOperationException("Ambiguous source sprite path: " + path);
        colors.Add(path, sprite.color);
    }
    foreach (var root in previewTarget.GetRootGameObjects())
    foreach (var mesh in root.GetComponentsInChildren<UnityEngine.MeshRenderer>(true))
    {
        var path = HierarchyPath(mesh.transform);
        var key = PaletteKey(path);
        if (!colors.ContainsKey(key)) continue;
        if (!matched.Add(key) || expected.ContainsKey(path))
            throw new System.InvalidOperationException("Ambiguous target mesh for source sprite: " + path);
        expected.Add(path,colors[key]);
        if (mesh.sharedMaterials.Length != 1 || mesh.sharedMaterial == null ||
            (!mesh.sharedMaterial.HasProperty("_BaseColor") && !mesh.sharedMaterial.HasProperty("_Color")))
            throw new System.InvalidOperationException("Expected one colorable material on " + path);
        if (!apply)
        {
            var asset = UnityEditor.AssetDatabase.GetAssetPath(mesh.sharedMaterial);
            if (!asset.StartsWith(folder + "/", System.StringComparison.Ordinal) || !distinct.Add(asset) ||
                mesh.sharedMaterial.color != colors[key] ||
                (RequiresUrpLit(mesh) && mesh.sharedMaterial.shader.name != "Universal Render Pipeline/Lit"))
                throw new System.InvalidOperationException("Saved palette does not match at " + path);
            verified.Add(path, "#" + UnityEngine.ColorUtility.ToHtmlStringRGBA(mesh.sharedMaterial.color));
        }
    }
    if (expected.Count == 0 || matched.Count!=colors.Count)
        throw new System.InvalidOperationException("Every source sprite must match exactly one target mesh.");
}
finally
{
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(previewTarget);
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(sourceScene);
}
if (!apply) return new { verified };

if (UnityEditor.AssetDatabase.IsValidFolder(folder) || System.IO.Directory.Exists(folder) ||
    System.IO.File.Exists(folder + ".meta"))
    throw new System.InvalidOperationException("The destination palette folder already exists: " + folder);

if (!targetScene.isLoaded)
{
    targetScene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(target);
    opened = true;
}
var renderers = new System.Collections.Generic.SortedDictionary<string, UnityEngine.MeshRenderer>(System.StringComparer.Ordinal);
foreach (var root in targetScene.GetRootGameObjects())
foreach (var mesh in root.GetComponentsInChildren<UnityEngine.MeshRenderer>(true))
    if (expected.ContainsKey(HierarchyPath(mesh.transform))) renderers.Add(HierarchyPath(mesh.transform), mesh);
if (renderers.Count != expected.Count)
    throw new System.InvalidOperationException("The loaded scene differs from the saved scene.");
foreach (var path in expected.Keys)
    if (!renderers.ContainsKey(path))
        throw new System.InvalidOperationException("The loaded mesh is missing: " + path);

var originals = new System.Collections.Generic.Dictionary<UnityEngine.MeshRenderer, UnityEngine.Material>();
var folderPath = System.IO.Path.GetDirectoryName(folder).Replace('\\', '/');
bool createdFolder = false;
try
{
    var guid = UnityEditor.AssetDatabase.CreateFolder(folderPath, System.IO.Path.GetFileName(folder));
    if (UnityEditor.AssetDatabase.GUIDToAssetPath(guid) != folder)
        throw new System.InvalidOperationException("Could not create the requested palette folder.");
    createdFolder = true;
    int index = 0;
    foreach (var pair in renderers)
    {
        var mesh = pair.Value;
        originals.Add(mesh, mesh.sharedMaterial);
        var material = CloneSurfaceMaterial(mesh.sharedMaterial, RequiresUrpLit(mesh));
        material.color = expected[pair.Key];
        var asset = folder + "/" + (++index).ToString("D2") + ".mat";
        UnityEditor.AssetDatabase.CreateAsset(material, asset);
        mesh.sharedMaterial = material;
        UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(mesh);
    }
    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(targetScene);
    if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(targetScene))
        throw new System.InvalidOperationException("Unity did not save the material assignments.");
}
catch
{
    foreach (var pair in originals)
    {
        pair.Key.sharedMaterial = pair.Value;
        UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(pair.Key);
    }
    if (createdFolder) UnityEditor.AssetDatabase.DeleteAsset(folder);
    throw;
}
return new { opened, assigned = expected.Count };
