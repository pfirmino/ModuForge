var plan = Newtonsoft.Json.Linq.JObject.Parse(planJson);
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before scene assembly.");
if (System.IO.File.Exists(scenePath))
    throw new System.InvalidOperationException("Choose a fresh scene path.");

var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
    UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,
    UnityEditor.SceneManagement.NewSceneMode.Additive);
var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
var previous = UnityEngine.RenderTexture.active;
UnityEngine.RenderTexture buffer = null;
UnityEngine.Texture2D image = null;
try
{
    foreach (var item in plan["objects"])
    {
        var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>((string)item["path"]);
        if (prefab == null) throw new System.InvalidOperationException("Missing prefab.");
        var instance = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab, scene);
        instance.name = (string)item["id"];
        var renderers = instance.GetComponentsInChildren<UnityEngine.SpriteRenderer>();
        if (renderers.Length == 0) throw new System.InvalidOperationException("No sprite geometry on " + instance.name);
        var bounds = renderers[0].bounds;
        foreach (var renderer in renderers)
        {
            if (renderer.sprite == null || renderer.sharedMaterial == null ||
                !renderer.sharedMaterial.shader.isSupported)
                throw new System.InvalidOperationException("Invalid saved sprite or material.");
            bounds.Encapsulate(renderer.bounds);
            renderer.sortingOrder += (int)item["layer"];
        }
        if (bounds.size.x <= 0 || bounds.size.y <= 0)
            throw new System.InvalidOperationException("Invalid prefab bounds.");
        instance.transform.localScale = new UnityEngine.Vector3(
            (float)item["size"][0]/bounds.size.x, (float)item["size"][1]/bounds.size.y, 1);
        bounds = renderers[0].bounds;
        foreach (var renderer in renderers) bounds.Encapsulate(renderer.bounds);
        var offset = plan["placement_offsets"]?[(string)item["id"]];
        float dx = offset == null ? 0 : (float)offset[0] * 5 * (float)plan["width"] / (float)plan["height"];
        float dy = offset == null ? 0 : (float)offset[1] * 5;
        instance.transform.position += new UnityEngine.Vector3((float)item["center"][0]+dx, (float)item["center"][1]+dy, 0) - bounds.center;
    }
    var cameraObject = new UnityEngine.GameObject("Reference Camera");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cameraObject, scene);
    var camera = cameraObject.AddComponent<UnityEngine.Camera>();
    camera.transform.position = new UnityEngine.Vector3(0,0,-10);
    camera.orthographic = true;
    camera.orthographicSize = (float)plan["orthographic_size"];
    camera.clearFlags = UnityEngine.CameraClearFlags.SolidColor;
    if (!UnityEngine.ColorUtility.TryParseHtmlString(backgroundColor, out var color))
        throw new System.InvalidOperationException("Invalid background color.");
    camera.backgroundColor = color;
    cameraObject.tag = "MainCamera";
    if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene, scenePath))
        throw new System.InvalidOperationException("Could not save scene.");
    UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene, true);
    scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(scenePath, UnityEditor.SceneManagement.OpenSceneMode.Additive);
    var roots = scene.GetRootGameObjects();
    var savedCamera = System.Array.Find(roots, root => root.name == "Reference Camera");
    if (savedCamera == null || savedCamera.GetComponent<UnityEngine.Camera>() == null)
        throw new System.InvalidOperationException("Saved camera missing.");
    cameraObject = savedCamera;
    camera = savedCamera.GetComponent<UnityEngine.Camera>();
    camera.aspect = (float)plan["width"] / (float)plan["height"];
    int dependencyCount = 0;
    var projected = new System.Collections.Generic.Dictionary<string,object>();
    foreach (var item in plan["objects"])
    {
        var root = System.Array.Find(roots, candidate => candidate.name == (string)item["id"]);
        if (root == null || !UnityEditor.PrefabUtility.IsPartOfPrefabInstance(root) ||
            UnityEditor.PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(root) != (string)item["path"])
            throw new System.InvalidOperationException("Saved prefab connection differs from the verified dependency.");
        var sprites=root.GetComponentsInChildren<UnityEngine.SpriteRenderer>();
        var rect=sprites[0].bounds;
        foreach (var sprite in sprites) rect.Encapsulate(sprite.bounds);
        var a=camera.WorldToViewportPoint(rect.min);
        var b=camera.WorldToViewportPoint(rect.max);
        projected.Add((string)item["id"],new[]{a.x,a.y,b.x,b.y});
        dependencyCount++;
    }
    foreach (var root in scene.GetRootGameObjects())
    {
        var copy = UnityEngine.Object.Instantiate(root);
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(copy, preview);
        if (root == cameraObject) camera = copy.GetComponent<UnityEngine.Camera>();
    }
    camera.scene = preview;
    int width = (int)plan["width"], height = (int)plan["height"];
    buffer = UnityEngine.RenderTexture.GetTemporary(width,height,24);
    camera.targetTexture = buffer;
    if (UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline == null) camera.Render();
    else
    {
        var request = new UnityEngine.Rendering.RenderPipeline.StandardRequest { destination = buffer };
        if (!UnityEngine.Rendering.RenderPipeline.SupportsRenderRequest(camera,request))
            throw new System.InvalidOperationException("Render pipeline does not support capture.");
        UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(camera,request);
    }
    UnityEngine.RenderTexture.active = buffer;
    image = new UnityEngine.Texture2D(width,height);
    image.ReadPixels(new UnityEngine.Rect(0,0,width,height),0,0);
    System.IO.File.WriteAllBytes(renderPath,UnityEngine.ImageConversion.EncodeToPNG(image));
    camera.targetTexture = null;
    return new { verified = true, scene = scenePath, rootCount = scene.rootCount, savedSceneReopened = true, dependencyCount, projected };
}
finally
{
    UnityEngine.RenderTexture.active = previous;
    if (buffer != null) UnityEngine.RenderTexture.ReleaseTemporary(buffer);
    if (image != null) UnityEngine.Object.DestroyImmediate(image);
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);
    UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);
}
