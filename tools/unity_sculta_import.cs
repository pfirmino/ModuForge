var parts = Newtonsoft.Json.Linq.JArray.Parse(System.IO.File.ReadAllText(payloadPath));
UnityEngine.Vector3 Vector(Newtonsoft.Json.Linq.JToken v) =>
    new UnityEngine.Vector3((float)v[0], (float)v[1], (float)v[2]);
UnityEngine.Color Color(Newtonsoft.Json.Linq.JToken v) =>
    new UnityEngine.Color((float)v[0], (float)v[1], (float)v[2], (float)v[3]);
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode || UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating)
    throw new System.InvalidOperationException("Editor is busy.");
var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
var shaderName = pipeline == null ? "Standard" : "Universal Render Pipeline/Lit";
var colorProperty = pipeline == null ? "_Color" : "_BaseColor";
var smoothnessProperty = pipeline == null ? "_Glossiness" : "_Smoothness";
if (pipeline != null && !pipeline.GetType().Name.Contains("UniversalRenderPipeline"))
    throw new System.InvalidOperationException("Unsupported active render pipeline.");
if (build)
{
    if (UnityEditor.AssetDatabase.LoadMainAssetAtPath(prefabPath) != null || UnityEditor.AssetDatabase.IsValidFolder(folder))
        throw new System.InvalidOperationException("Output already exists.");
    var shader = UnityEngine.Shader.Find(shaderName);
    if (shader == null)
        throw new System.InvalidOperationException("Required pipeline shader unavailable: " + shaderName);
    var root = new UnityEngine.GameObject(System.IO.Path.GetFileNameWithoutExtension(prefabPath));
    try
    {
        UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\','/'), System.IO.Path.GetFileName(folder));
        foreach (var part in parts)
        {
            string name = (string)part["name"];
            var mesh = new UnityEngine.Mesh { name = name, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            mesh.vertices = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["vertices"], Vector));
            mesh.normals = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["normals"], Vector));
            mesh.triangles = part["indices"].ToObject<int[]>();
            mesh.RecalculateBounds();
            UnityEditor.AssetDatabase.CreateAsset(mesh, folder + "/" + name + ".asset");
            var material = new UnityEngine.Material(shader) { name = name + "_material" };
            material.SetColor(colorProperty, Color(part["color"]).gamma);
            material.SetFloat("_Metallic", (float)part["metallic"]);
            material.SetFloat(smoothnessProperty, 1f - (float)part["roughness"]);
            UnityEditor.AssetDatabase.CreateAsset(material, folder + "/" + name + ".mat");
            var child = new UnityEngine.GameObject(name);
            child.transform.SetParent(root.transform, false);
            child.AddComponent<UnityEngine.MeshFilter>().sharedMesh = mesh;
            child.AddComponent<UnityEngine.MeshRenderer>().sharedMaterial = material;
        }
        if (UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, prefabPath) == null)
            throw new System.InvalidOperationException("Prefab save failed.");
        UnityEditor.AssetDatabase.SaveAssets();
    }
    catch
    {
        UnityEditor.AssetDatabase.DeleteAsset(prefabPath);
        UnityEditor.AssetDatabase.DeleteAsset(folder);
        throw;
    }
    finally { UnityEngine.Object.DestroyImmediate(root); }
    return new { saved = true };
}
var loaded = UnityEditor.PrefabUtility.LoadPrefabContents(prefabPath);
try
{
    if (loaded.transform.childCount != parts.Count || loaded.transform.position != UnityEngine.Vector3.zero ||
        loaded.transform.localScale != UnityEngine.Vector3.one || loaded.transform.rotation != UnityEngine.Quaternion.identity)
        throw new System.InvalidOperationException("Unexpected saved prefab hierarchy or root transform.");
    UnityEngine.Bounds? bounds = null;
    int triangles = 0;
    foreach (var part in parts)
    {
        string name = (string)part["name"];
        var child = loaded.transform.Find(name);
        var mesh = child.GetComponent<UnityEngine.MeshFilter>().sharedMesh;
        var renderer = child.GetComponent<UnityEngine.MeshRenderer>();
        var material = renderer.sharedMaterial;
        var vertices = mesh.vertices;
        var normals = mesh.normals;
        var indices = mesh.triangles;
        var expectedIndices = part["indices"].ToObject<int[]>();
        if (vertices.Length != ((Newtonsoft.Json.Linq.JArray)part["vertices"]).Count || normals.Length != vertices.Length ||
            !System.Linq.Enumerable.SequenceEqual(indices, expectedIndices) ||
            UnityEditor.AssetDatabase.GetAssetPath(mesh) != folder + "/" + name + ".asset" ||
            UnityEditor.AssetDatabase.GetAssetPath(material) != folder + "/" + name + ".mat" ||
            material.GetColor(colorProperty) != Color(part["color"]).gamma ||
            material.shader.name != shaderName)
            throw new System.InvalidOperationException("Saved mesh or material differs for " + name);
        for (int i = 0; i < vertices.Length; i++)
            if ((vertices[i] - Vector(part["vertices"][i])).sqrMagnitude > 1e-10f ||
                (normals[i] - Vector(part["normals"][i])).sqrMagnitude > 1e-10f)
                throw new System.InvalidOperationException("Saved vertex or normal differs for " + name);
        triangles += indices.Length / 3;
        var total = bounds ?? renderer.bounds;
        total.Encapsulate(renderer.bounds);
        bounds = total;
    }
    if (UnityEngine.Mathf.Abs(bounds.Value.min.y) > 0.001f)
        throw new System.InvalidOperationException("Ground pivot is incorrect.");
    var size = bounds.Value.size;
    return new { verified = true, dimensions = new[] { size.x, size.y, size.z }, triangles, partCount = parts.Count,
        groundPivot = bounds.Value.min.y, pipeline = pipeline == null ? "Built-in" : pipeline.name };
}
finally { UnityEditor.PrefabUtility.UnloadPrefabContents(loaded); }
