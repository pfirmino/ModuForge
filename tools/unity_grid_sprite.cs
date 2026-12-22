var parts = Newtonsoft.Json.Linq.JArray.Parse(partsJson);
var folder = System.IO.Path.GetDirectoryName(prefabPath).Replace('\\', '/');
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before creating the sprite prefab.");

const string sprites = "Packages/com.moduforge.prototyping/Modules/2d/gameplay/physics/com.moduforge.gameplay.primitives2d/Runtime/Sprites/";
var circle = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Sprite>(sprites + "Circle.png");
var square = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Sprite>(sprites + "Square.png");
if (circle == null || square == null)
    throw new System.InvalidOperationException("The ModuForge primitive sprite package is required.");

var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
var spriteMaterial = pipeline == null ? null : UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(
    "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Unlit-Default.mat");
if (pipeline != null && (spriteMaterial == null || !spriteMaterial.shader.isSupported))
    throw new System.InvalidOperationException("Provide a sprite material compatible with the active pipeline.");

if (build)
{
    if (System.IO.Directory.Exists(folder) || System.IO.File.Exists(folder + ".meta"))
        throw new System.InvalidOperationException("The sprite prefab destination already exists.");
    var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
    bool created = false;
    try
    {
        var root = new UnityEngine.GameObject(objectName);
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root, preview);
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
        if (!created) throw new System.InvalidOperationException("Could not create the sprite prefab folder.");
        foreach (var part in parts)
        {
            var child = new UnityEngine.GameObject((string)part["name"]);
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(child, preview);
            child.transform.SetParent(root.transform, false);
            child.transform.localPosition = new UnityEngine.Vector3((float)part["x"], (float)part["y"], 0f);
            var renderer = child.AddComponent<UnityEngine.SpriteRenderer>();
            var shape = (string)part["shape"];
            renderer.sprite = shape == "Cube" || shape == "Cylinder" ? square : circle;
            if (spriteMaterial != null) renderer.sharedMaterial = spriteMaterial;
            var bounds = renderer.sprite.bounds.size;
            child.transform.localScale = new UnityEngine.Vector3((float)part["width"] / bounds.x, (float)part["height"] / bounds.y, 1f);
            if (!UnityEngine.ColorUtility.TryParseHtmlString((string)part["color"], out var color))
                throw new System.InvalidOperationException("Invalid sprite color.");
            renderer.color = color;
            renderer.sortingOrder = (int)part["sort"];
        }
        if (UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, prefabPath) == null)
            throw new System.InvalidOperationException("Unity could not save the sprite prefab.");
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

var prefab = UnityEditor.PrefabUtility.LoadPrefabContents(prefabPath);
try
{
    if (prefab.transform.childCount != parts.Count)
        throw new System.InvalidOperationException("The saved sprite hierarchy differs from the projection.");
    foreach (var part in parts)
    {
        var child = prefab.transform.Find((string)part["name"]);
        var renderer = child == null ? null : child.GetComponent<UnityEngine.SpriteRenderer>();
        var shape = (string)part["shape"];
        var expectedSprite = shape == "Cube" || shape == "Cylinder" ? square : circle;
        if (renderer == null || renderer.sprite != expectedSprite || (spriteMaterial != null && renderer.sharedMaterial != spriteMaterial) || renderer.sortingOrder != (int)part["sort"] ||
            !UnityEngine.ColorUtility.ToHtmlStringRGB(renderer.color).Equals(((string)part["color"]).Substring(1), System.StringComparison.OrdinalIgnoreCase) ||
            UnityEngine.Mathf.Abs(child.localPosition.x - (float)part["x"]) > 0.001f ||
            UnityEngine.Mathf.Abs(child.localPosition.y - (float)part["y"]) > 0.001f ||
            UnityEngine.Mathf.Abs(renderer.bounds.size.x - (float)part["width"]) > 0.001f ||
            UnityEngine.Mathf.Abs(renderer.bounds.size.y - (float)part["height"]) > 0.001f)
            throw new System.InvalidOperationException("Saved sprite projection mismatch on " + (string)part["name"]);
    }
    return new { partCount = parts.Count, verified = true };
}
finally { UnityEditor.PrefabUtility.UnloadPrefabContents(prefab); }
