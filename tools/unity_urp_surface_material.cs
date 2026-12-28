// Shared policy for ordinary newly created 3D surface materials.
bool RequiresUrpLit(UnityEngine.Renderer renderer)
{
    var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
    return pipeline != null && pipeline.GetType().Name.Contains("UniversalRenderPipeline") &&
           (renderer is UnityEngine.MeshRenderer || renderer is UnityEngine.SkinnedMeshRenderer);
}
UnityEngine.Material CloneSurfaceMaterial(UnityEngine.Material source, bool requireLit)
{
    if (!requireLit || source.shader.name == "Universal Render Pipeline/Lit")
        return new UnityEngine.Material(source);
    var shader = UnityEngine.Shader.Find("Universal Render Pipeline/Lit");
    if (shader == null || !shader.isSupported)
        throw new System.InvalidOperationException("URP Lit is required for new 3D surface materials.");
    var material = new UnityEngine.Material(shader);
    // Preserve common surface properties when cloning a material from another shader.
    foreach (var pair in new[] { ("_BaseMap", "_MainTex"), ("_BumpMap", "_BumpMap"),
            ("_MetallicGlossMap", "_MetallicGlossMap"), ("_OcclusionMap", "_OcclusionMap"),
            ("_EmissionMap", "_EmissionMap") })
    {
        var from = source.HasProperty(pair.Item1) ? pair.Item1 : pair.Item2;
        if (!source.HasProperty(from) || !material.HasProperty(pair.Item1)) continue;
        material.SetTexture(pair.Item1, source.GetTexture(from));
        material.SetTextureScale(pair.Item1, source.GetTextureScale(from));
        material.SetTextureOffset(pair.Item1, source.GetTextureOffset(from));
    }
    foreach (var pair in new[] { ("_Metallic", "_Metallic"), ("_Smoothness", "_Glossiness"),
            ("_BumpScale", "_BumpScale"), ("_OcclusionStrength", "_OcclusionStrength") })
    {
        var from = source.HasProperty(pair.Item1) ? pair.Item1 : pair.Item2;
        if (source.HasProperty(from) && material.HasProperty(pair.Item1))
            material.SetFloat(pair.Item1, source.GetFloat(from));
    }
    if (source.HasProperty("_EmissionColor"))
        material.SetColor("_EmissionColor", source.GetColor("_EmissionColor"));
    if (material.GetTexture("_BumpMap") != null)
        material.EnableKeyword("_NORMALMAP");
    if (material.GetTexture("_MetallicGlossMap") != null)
        material.EnableKeyword("_METALLICSPECGLOSSMAP");
    if (material.GetTexture("_OcclusionMap") != null)
        material.EnableKeyword("_OCCLUSIONMAP");
    if (source.IsKeywordEnabled("_EMISSION"))
        material.EnableKeyword("_EMISSION");
    return material;
}
