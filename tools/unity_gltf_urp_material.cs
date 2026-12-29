// Convert opaque metallic/roughness glTF surfaces into ordinary URP Lit assets.
UnityEngine.Material ConvertGltfSurface(UnityEngine.Material source, string folder, int index)
{
    if (!source.HasProperty("baseColorFactor") || !source.HasProperty("metallicFactor") ||
        !source.HasProperty("roughnessFactor"))
        throw new System.InvalidOperationException("Unsupported imported surface shader: "+source.shader.name);
    if (source.HasProperty("_Surface") && source.GetFloat("_Surface")!=0 ||
        source.HasProperty("_AlphaClip") && source.GetFloat("_AlphaClip")!=0 ||
        source.HasProperty("transmissionFactor") && source.GetFloat("transmissionFactor")!=0)
        throw new System.InvalidOperationException("Transparent or transmissive glTF surface needs explicit mapping.");
    var shader=UnityEngine.Shader.Find("Universal Render Pipeline/Lit");
    if(shader==null || !shader.isSupported)throw new System.InvalidOperationException("URP Lit unavailable.");
    var material=new UnityEngine.Material(shader);
    material.name=source.name+"-URP";
    material.SetColor("_BaseColor",source.GetColor("baseColorFactor"));
    void Transfer(string oldName,string newName)
    {
        if(!source.HasProperty(oldName) || source.GetTexture(oldName)==null)return;
        if(source.HasProperty(oldName+"_texCoord") && source.GetFloat(oldName+"_texCoord")!=0)
            throw new System.InvalidOperationException("URP Lit conversion requires UV0.");
        material.SetTexture(newName,source.GetTexture(oldName));
        if(source.HasProperty(oldName+"_ST"))
        {
            var st=source.GetVector(oldName+"_ST");
            material.SetTextureScale(newName,new UnityEngine.Vector2(st.x,st.y));
            material.SetTextureOffset(newName,new UnityEngine.Vector2(st.z,st.w));
        }
    }
    Transfer("baseColorTexture","_BaseMap");
    Transfer("normalTexture","_BumpMap");
    Transfer("occlusionTexture","_OcclusionMap");
    Transfer("emissiveTexture","_EmissionMap");
    if(material.GetTexture("_BumpMap")!=null)
    {
        material.EnableKeyword("_NORMALMAP");
        material.SetFloat("_BumpScale",source.GetFloat("normalTexture_scale"));
    }
    if(material.GetTexture("_OcclusionMap")!=null)
    {
        material.EnableKeyword("_OCCLUSIONMAP");
        material.SetFloat("_OcclusionStrength",source.GetFloat("occlusionTexture_strength"));
    }
    if(source.HasProperty("emissiveFactor"))
    {
        material.SetColor("_EmissionColor",source.GetColor("emissiveFactor"));
        if(source.GetColor("emissiveFactor").maxColorComponent>0)material.EnableKeyword("_EMISSION");
    }
    material.SetFloat("_Cull",source.HasProperty("_Cull")?source.GetFloat("_Cull"):2);
    var metal=source.GetFloat("metallicFactor");
    var rough=source.GetFloat("roughnessFactor");
    material.SetFloat("_Metallic",metal);material.SetFloat("_Smoothness",1-rough);
    if(source.HasProperty("metallicRoughnessTexture") && source.GetTexture("metallicRoughnessTexture")!=null)
    {
        var texture=source.GetTexture("metallicRoughnessTexture");
        var buffer=UnityEngine.RenderTexture.GetTemporary(texture.width,texture.height,0,UnityEngine.RenderTextureFormat.ARGB32,UnityEngine.RenderTextureReadWrite.Linear);
        var previous=UnityEngine.RenderTexture.active;
        var packed=new UnityEngine.Texture2D(texture.width,texture.height,UnityEngine.TextureFormat.RGBA32,true,true);
        try
        {
            UnityEngine.Graphics.Blit(texture,buffer);
            UnityEngine.RenderTexture.active=buffer;
            packed.ReadPixels(new UnityEngine.Rect(0,0,texture.width,texture.height),0,0);
            var pixels=packed.GetPixels32();
            for(int i=0;i<pixels.Length;i++)
            {
                var pixel=pixels[i];
                pixels[i]=new UnityEngine.Color32((byte)UnityEngine.Mathf.RoundToInt(pixel.b*metal),0,0,
                    (byte)UnityEngine.Mathf.RoundToInt(255-pixel.g*rough));
            }
            packed.SetPixels32(pixels);packed.Apply(true,false);
        }
        finally{UnityEngine.RenderTexture.active=previous;UnityEngine.RenderTexture.ReleaseTemporary(buffer);}
        packed.name=source.name+"-MetallicSmoothness";
        UnityEditor.AssetDatabase.CreateAsset(packed,folder+"/metallic-smoothness-"+index+".asset");
        material.SetTexture("_MetallicGlossMap",packed);
        material.SetFloat("_Metallic",1);material.SetFloat("_Smoothness",1);
        material.EnableKeyword("_METALLICSPECGLOSSMAP");
    }
    UnityEditor.AssetDatabase.CreateAsset(material,folder+"/material-"+index+".mat");
    return material;
}
