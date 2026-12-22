var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
var previous = UnityEngine.RenderTexture.active;
UnityEngine.RenderTexture buffer = null;
UnityEngine.Texture2D image = null;
try
{
    var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(prefabPath);
    var instance = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab, preview);
    var renderers = instance.GetComponentsInChildren<UnityEngine.Renderer>();
    var bounds = renderers[0].bounds;
    foreach (var renderer in renderers) bounds.Encapsulate(renderer.bounds);
    var cameraObject = new UnityEngine.GameObject("Preview Camera");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cameraObject, preview);
    var camera = cameraObject.AddComponent<UnityEngine.Camera>();
    camera.scene = preview;
    camera.orthographic = true;
    camera.orthographicSize = bounds.size.magnitude * 0.6f;
    camera.clearFlags = UnityEngine.CameraClearFlags.SolidColor;
    camera.backgroundColor = new UnityEngine.Color(0.22f,0.29f,0.36f);
    foreach (var angles in new[] { new UnityEngine.Vector3(32f, -25f, 0f), new UnityEngine.Vector3(16f, 155f, 0f) })
    {
        var lamp = new UnityEngine.GameObject("Preview Light");
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lamp, preview);
        var light = lamp.AddComponent<UnityEngine.Light>();
        light.type = UnityEngine.LightType.Directional;
        light.intensity = 0.85f;
        lamp.transform.rotation = UnityEngine.Quaternion.Euler(angles);
    }
    buffer = UnityEngine.RenderTexture.GetTemporary(512, 512, 24);
    camera.targetTexture = buffer;
    image = new UnityEngine.Texture2D(512, 512);
    var views = new[] { new UnityEngine.Vector3(0f, 0f, -1f), new UnityEngine.Vector3(0.65f, 0.25f, -1f),
        new UnityEngine.Vector3(0.65f, 0.25f, 1f) };
    if (renderPaths.Length == 1)
        views = new[] { new UnityEngine.Vector3(0f, 0f, -1f) };
    else if (renderPaths.Length == 4)
        views = new[] { views[0], views[1], views[2], new UnityEngine.Vector3(1f, 0f, 0f) };
    if (renderPaths.Length != views.Length)
        throw new System.InvalidOperationException("Render path count must be one, three, or four.");
    for (int i = 0; i < views.Length; i++)
    {
        camera.transform.position = bounds.center + views[i].normalized * (bounds.size.magnitude + 2f);
        camera.transform.LookAt(bounds.center);
        if (UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline == null)
            camera.Render();
        else
        {
            var request = new UnityEngine.Rendering.RenderPipeline.StandardRequest { destination = buffer };
            if (!UnityEngine.Rendering.RenderPipeline.SupportsRenderRequest(camera, request))
                throw new System.InvalidOperationException("The active render pipeline does not support camera render requests.");
            UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(camera, request);
        }
        UnityEngine.RenderTexture.active = buffer;
        image.ReadPixels(new UnityEngine.Rect(0, 0, 512, 512), 0, 0);
        System.IO.File.WriteAllBytes(renderPaths[i], UnityEngine.ImageConversion.EncodeToPNG(image));
    }
    camera.targetTexture = null;
    return true;
}
finally
{
    UnityEngine.RenderTexture.active = previous;
    if (buffer != null) UnityEngine.RenderTexture.ReleaseTemporary(buffer);
    if (image != null) UnityEngine.Object.DestroyImmediate(image);
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);
}
