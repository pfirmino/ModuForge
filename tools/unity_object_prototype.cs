var parts = Newtonsoft.Json.Linq.JArray.Parse(partsJson);
var folder = System.IO.Path.GetDirectoryName(prefabPath).Replace('\\', '/');
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before working on the prefab.");

UnityEngine.Vector3 Vector(Newtonsoft.Json.Linq.JToken data) =>
    new UnityEngine.Vector3((float)data[0], (float)data[1], (float)data[2]);

if (build)
{
    if (System.IO.Directory.Exists(folder) || System.IO.File.Exists(folder + ".meta"))
        throw new System.InvalidOperationException("The prototype output path is already occupied.");
    var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
    bool created = false;
    try
    {
        var root = new UnityEngine.GameObject(objectName);
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root, preview);
        var palette = new System.Collections.Generic.Dictionary<string, UnityEngine.Material>(System.StringComparer.OrdinalIgnoreCase);
        UnityEngine.Bounds? bounds = null;
        var shader = UnityEngine.Shader.Find(UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline == null
            ? "Standard" : "Universal Render Pipeline/Lit");
        if (shader == null || !shader.isSupported)
            throw new System.InvalidOperationException("No supported prototype shader for this render pipeline.");
        var parent = "Assets";
        foreach (var segment in folder.Substring("Assets/".Length).Split('/'))
        {
            var next = parent + "/" + segment;
            if (!UnityEditor.AssetDatabase.IsValidFolder(next))
                UnityEditor.AssetDatabase.CreateFolder(parent, segment);
            parent = next;
        }
        var guid = UnityEditor.AssetDatabase.AssetPathToGUID(folder);
        created = UnityEditor.AssetDatabase.GUIDToAssetPath(guid) == folder;
        if (!created) throw new System.InvalidOperationException("Could not create the prototype folder.");
        foreach (var part in parts)
        {
            var shape = (UnityEngine.PrimitiveType)System.Enum.Parse(typeof(UnityEngine.PrimitiveType), (string)part["shape"]);
            var item = UnityEngine.GameObject.CreatePrimitive(shape);
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(item, preview);
            UnityEngine.Object.DestroyImmediate(item.GetComponent<UnityEngine.Collider>());
            item.name = (string)part["name"];
            item.transform.SetParent(root.transform, false);
            item.transform.localPosition = Vector(part["position"]);
            item.transform.localRotation = UnityEngine.Quaternion.Euler(Vector(part["rotation"]));
            item.transform.localScale = Vector(part["scale"]);
            var hex = (string)part["color"];
            if (!palette.TryGetValue(hex, out var material))
            {
                if (!UnityEngine.ColorUtility.TryParseHtmlString(hex, out var color))
                    throw new System.InvalidOperationException("Invalid prototype color.");
                material = new UnityEngine.Material(shader) { color = color };
                UnityEditor.AssetDatabase.CreateAsset(material, folder + "/Color-" + hex.Substring(1).ToUpperInvariant() + ".mat");
                palette.Add(hex, material);
            }
            var renderer = item.GetComponent<UnityEngine.MeshRenderer>();
            renderer.sharedMaterial = material;
            var total = bounds ?? renderer.bounds;
            total.Encapsulate(renderer.bounds);
            bounds = total;
        }
        var offset = UnityEngine.Vector3.up * bounds.Value.min.y;
        foreach (UnityEngine.Transform child in root.transform) child.localPosition -= offset;
        if (UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, prefabPath) == null)
            throw new System.InvalidOperationException("Unity could not save the prototype prefab.");
        UnityEditor.AssetDatabase.SaveAssets();
        return new { saved = true };
    }
    catch
    {
        if (created) UnityEditor.AssetDatabase.DeleteAsset(folder);
        throw;
    }
    finally
    {
        UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);
    }
}

var loaded = UnityEditor.PrefabUtility.LoadPrefabContents(prefabPath);
try
{
    if (loaded.transform.childCount != parts.Count)
        throw new System.InvalidOperationException("Saved part count differs from the design.");
    var colors = new System.Collections.Generic.Dictionary<string, string>();
    UnityEngine.Bounds? bounds = null;
    foreach (var part in parts)
    {
        var name = (string)part["name"];
        var child = loaded.transform.Find(name);
        var renderer = child == null ? null : child.GetComponent<UnityEngine.MeshRenderer>();
        var material = renderer == null ? null : renderer.sharedMaterial;
        if (material == null || !UnityEditor.AssetDatabase.GetAssetPath(material).StartsWith(folder + "/", System.StringComparison.Ordinal) ||
            !UnityEngine.ColorUtility.ToHtmlStringRGB(material.color).Equals(((string)part["color"]).Substring(1), System.StringComparison.OrdinalIgnoreCase))
            throw new System.InvalidOperationException("Missing or incorrect saved material on " + name);
        var total = bounds ?? renderer.bounds;
        total.Encapsulate(renderer.bounds);
        bounds = total;
        colors.Add(name, "#" + UnityEngine.ColorUtility.ToHtmlStringRGB(material.color));
    }
    var dimensions = bounds.Value.size;
    if (UnityEngine.Mathf.Abs(bounds.Value.min.y) > 0.01f ||
        loaded.transform.position.sqrMagnitude > 0.000001f ||
        dimensions.x <= 0f || dimensions.y <= 0f || dimensions.z <= 0f)
        throw new System.InvalidOperationException("Saved prefab bounds or ground pivot are invalid.");
    return new { partCount = parts.Count, colors, dimensions = new[] { dimensions.x, dimensions.y, dimensions.z } };
}
finally
{
    UnityEditor.PrefabUtility.UnloadPrefabContents(loaded);
}
