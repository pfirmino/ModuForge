// Adapt supported legacy opaque prototype materials to a separate, reusable URP prefab variant.
var source = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(sourcePrefabPath);
if (source == null) throw new System.InvalidOperationException("The source prefab is missing.");
var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
if (pipeline == null || !pipeline.GetType().FullName.Contains("UniversalRenderPipelineAsset"))
    return new { verified = true, prefab = sourcePrefabPath, converted = false, pipeline = pipeline?.GetType().FullName };
UnityEngine.Renderer[] SurfaceRenderers(UnityEngine.GameObject root) => System.Linq.Enumerable.ToArray(
    System.Linq.Enumerable.Where(root.GetComponentsInChildren<UnityEngine.Renderer>(true),
        r => r is UnityEngine.MeshRenderer || r is UnityEngine.SkinnedMeshRenderer));
bool IsUrp(UnityEngine.Material material) => material != null && material.shader != null && material.shader.isSupported &&
    (material.shader.name.StartsWith("Universal Render Pipeline/") || material.GetTag("RenderPipeline", false, "") == "UniversalPipeline");
var materials = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Distinct(System.Linq.Enumerable.SelectMany(SurfaceRenderers(source), r => r.sharedMaterials)));
var legacy = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Where(materials, material => !IsUrp(material)));
if (legacy.Length == 0) return new { verified = true, prefab = sourcePrefabPath, converted = false, pipeline = pipeline.GetType().FullName };
foreach (var material in legacy)
{
    if (material == null || material.shader == null || material.shader.name != "Standard" ||
        !material.HasProperty("_Color") || (material.HasProperty("_Mode") && material.GetFloat("_Mode") != 0f))
        throw new System.InvalidOperationException("The prototype contains a legacy/custom surface without a supported opaque Standard-to-URP conversion: " + (material == null ? "missing material" : material.name));
}
var shader = UnityEngine.Shader.Find("Universal Render Pipeline/Lit");
if (shader == null || !shader.isSupported) throw new System.InvalidOperationException("URP Lit shader is unavailable.");
var hash = UnityEditor.AssetDatabase.GetAssetDependencyHash(sourcePrefabPath).ToString().Substring(0, 12);
var variantName = System.IO.Path.GetFileNameWithoutExtension(sourcePrefabPath) + "-URP-" + hash;
var folder = "Assets/ModuForge/Prototypes/URPVariants/" + variantName;
var variantPath = folder + "/" + variantName + ".prefab";
var mappings = new System.Collections.Generic.Dictionary<UnityEngine.Material, UnityEngine.Material>();
UnityEngine.Color BaseColor(UnityEngine.Material material) => material.HasProperty("_BaseColor") ? material.GetColor("_BaseColor") : material.GetColor("_Color");
var sourceRenderers = SurfaceRenderers(source);
void VerifyVariant(UnityEngine.GameObject candidate)
{
    if (candidate == null) throw new System.InvalidOperationException("The saved URP variant is missing.");
    var candidateRenderers = SurfaceRenderers(candidate);
    if (candidateRenderers.Length != sourceRenderers.Length) throw new System.InvalidOperationException("The variant renderer hierarchy differs from its source.");
    for (var row = 0; row < sourceRenderers.Length; row++)
    {
        var originalSlots = sourceRenderers[row].sharedMaterials;
        var candidateSlots = candidateRenderers[row].sharedMaterials;
        if (originalSlots.Length != candidateSlots.Length) throw new System.InvalidOperationException("The variant renderer slots differ from its source.");
        for (var slot = 0; slot < originalSlots.Length; slot++)
        {
            var original = originalSlots[slot];
            var converted = candidateSlots[slot];
            if (IsUrp(original))
            {
                if (converted != original) throw new System.InvalidOperationException("A compatible source material changed.");
            }
            else if (converted == null || converted.shader != shader || !converted.shader.isSupported ||
                UnityEngine.ColorUtility.ToHtmlStringRGBA(BaseColor(original)) != UnityEngine.ColorUtility.ToHtmlStringRGBA(BaseColor(converted)))
                throw new System.InvalidOperationException("The saved material did not preserve its source palette and URP Lit binding.");
        }
    }
}
var existing = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(variantPath);
if (existing != null)
{
    VerifyVariant(existing);
    return new { verified = true, prefab = variantPath, converted = true, reusedVariant = true, source = sourcePrefabPath, sourceHash = hash, convertedMaterials = legacy.Length, pipeline = pipeline.GetType().FullName };
}
if (UnityEditor.AssetDatabase.IsValidFolder(folder) || System.IO.File.Exists(folder + ".meta"))
    throw new System.InvalidOperationException("A previous compatibility variant is incomplete; preserve it for review.");
string EnsureFolder(string path)
{
    var parent = "Assets";
    foreach (var segment in path.Substring("Assets/".Length).Split('/'))
    {
        var next = parent + "/" + segment;
        if (!UnityEditor.AssetDatabase.IsValidFolder(next)) UnityEditor.AssetDatabase.CreateFolder(parent, segment);
        parent = next;
    }
    return parent;
}
var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
bool created = false;
try
{
    var instance = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(source, preview);
    EnsureFolder(folder);
    created = true;
    void CopyTexture(UnityEngine.Material from, UnityEngine.Material to, string original, string destination, string keyword = null)
    {
        if (!from.HasProperty(original) || !to.HasProperty(destination) || from.GetTexture(original) == null) return;
        to.SetTexture(destination, from.GetTexture(original));
        to.SetTextureScale(destination, from.GetTextureScale(original));
        to.SetTextureOffset(destination, from.GetTextureOffset(original));
        if (keyword != null) to.EnableKeyword(keyword);
    }
    void CopyFloat(UnityEngine.Material from, UnityEngine.Material to, string original, string destination)
    {
        if (from.HasProperty(original) && to.HasProperty(destination)) to.SetFloat(destination, from.GetFloat(original));
    }
    foreach (var original in legacy)
    {
        var material = new UnityEngine.Material(shader);
        material.SetColor("_BaseColor", original.GetColor("_Color"));
        CopyTexture(original, material, "_MainTex", "_BaseMap");
        CopyTexture(original, material, "_BumpMap", "_BumpMap", "_NORMALMAP");
        CopyTexture(original, material, "_OcclusionMap", "_OcclusionMap", "_OCCLUSIONMAP");
        CopyTexture(original, material, "_MetallicGlossMap", "_MetallicGlossMap", "_METALLICSPECGLOSSMAP");
        CopyFloat(original, material, "_Metallic", "_Metallic");
        CopyFloat(original, material, "_Glossiness", "_Smoothness");
        CopyFloat(original, material, "_BumpScale", "_BumpScale");
        CopyFloat(original, material, "_OcclusionStrength", "_OcclusionStrength");
        var path = folder + "/Surface-" + mappings.Count + ".mat";
        UnityEditor.AssetDatabase.CreateAsset(material, path);
        mappings.Add(original, material);
    }
    foreach (var renderer in SurfaceRenderers(instance))
    {
        var slots = renderer.sharedMaterials;
        for (var index = 0; index < slots.Length; index++)
            if (mappings.TryGetValue(slots[index], out var material)) slots[index] = material;
        renderer.sharedMaterials = slots;
        UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);
    }
    var saved = UnityEditor.PrefabUtility.SaveAsPrefabAsset(instance, variantPath, out bool success);
    if (!success || saved == null) throw new System.InvalidOperationException("Could not save the compatibility prefab variant.");
    UnityEditor.AssetDatabase.SaveAssets();
    VerifyVariant(UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(variantPath));
    if (UnityEditor.AssetDatabase.GetAssetDependencyHash(sourcePrefabPath).ToString().Substring(0, 12) != hash)
        throw new System.InvalidOperationException("Source material dependencies changed during variant creation.");
    return new { verified = true, prefab = variantPath, converted = true, reusedVariant = false, source = sourcePrefabPath, sourceHash = hash, convertedMaterials = mappings.Count, pipeline = pipeline.GetType().FullName };
}
catch
{
    if (created) UnityEditor.AssetDatabase.DeleteAsset(folder);
    throw;
}
finally { UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview); }
