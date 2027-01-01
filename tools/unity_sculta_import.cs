var parts = Newtonsoft.Json.Linq.JArray.Parse(System.IO.File.ReadAllText(payloadPath));
UnityEngine.Vector3 Vector(Newtonsoft.Json.Linq.JToken v) =>
    new UnityEngine.Vector3((float)v[0], (float)v[1], (float)v[2]);
UnityEngine.Vector2 UV(Newtonsoft.Json.Linq.JToken v) =>
    new UnityEngine.Vector2((float)v[0], (float)v[1]);
UnityEngine.Vector4 Tangent(Newtonsoft.Json.Linq.JToken v) =>
    new UnityEngine.Vector4((float)v[0], (float)v[1], (float)v[2], (float)v[3]);
float Tile(Newtonsoft.Json.Linq.JToken surface) =>
    (string)surface["tiling"] == "fine" ? 4f : (string)surface["tiling"] == "medium" ? 2f : 1f;
UnityEngine.Texture2D Pattern(string style)
{
    const int resolution = 128;
    var texture = new UnityEngine.Texture2D(resolution, resolution, UnityEngine.TextureFormat.RGBA32, true, false)
        { name = style, wrapMode = UnityEngine.TextureWrapMode.Repeat, filterMode = UnityEngine.FilterMode.Bilinear };
    var pixels = new UnityEngine.Color32[resolution * resolution];
    for (int y = 0; y < resolution; y++)
    for (int x = 0; x < resolution; x++)
    {
        float u = x/(float)resolution, v = y/(float)resolution;
        float noise = UnityEngine.Mathf.PerlinNoise(u*12f, v*12f);
        float value;
        if (style == "wood_grain")
            value = .76f + .16f*UnityEngine.Mathf.PerlinNoise(u*3f,v*26f) + .08f*UnityEngine.Mathf.PerlinNoise(u*8f,v*90f);
        else if (style == "brushed_metal")
            value = .78f + .20f*UnityEngine.Mathf.PerlinNoise(u*3f,v*80f);
        else if (style == "concrete")
            value = .68f + .30f*noise;
        else if (style == "painted_panels")
            value = (x%64 < 2 || y%64 < 2) ? .55f : .92f + .07f*noise;
        else if (style == "brick")
        {
            int row = y/16;
            value = (y%16 < 2 || (x+(row%2)*16)%32 < 2) ? .42f : .78f + .20f*noise;
        }
        else throw new System.InvalidOperationException("Unknown procedural surface " + style);
        byte intensity = (byte)UnityEngine.Mathf.RoundToInt(UnityEngine.Mathf.Clamp01(value)*255);
        pixels[y*resolution+x] = new UnityEngine.Color32(intensity,intensity,intensity,255);
    }
    texture.SetPixels32(pixels);
    texture.Apply(true, false);
    return texture;
}
float NormalStrength(Newtonsoft.Json.Linq.JToken surface) =>
    (string)surface["normal_strength"]=="strong" ? 0.85f : (string)surface["normal_strength"]=="medium" ? 0.55f : 0.25f;
UnityEngine.Texture2D NormalMap(UnityEngine.Texture2D source, string pattern)
{
    var temporary = source.isReadable ? null : Pattern(pattern);
    var height = temporary == null ? source : temporary;
    int w=height.width,h=height.height;
    var pixels=height.GetPixels();
    var normal=new UnityEngine.Texture2D(w,h,UnityEngine.TextureFormat.RGBA32,true,true)
        {name=pattern+"-Normal",wrapMode=UnityEngine.TextureWrapMode.Repeat,filterMode=UnityEngine.FilterMode.Bilinear};
    var values=new UnityEngine.Color32[w*h];
    float Sample(int x,int y)=>pixels[((y+h)%h)*w+(x+w)%w].grayscale;
    for(int y=0;y<h;y++)
    for(int x=0;x<w;x++)
    {
        var vector=new UnityEngine.Vector3((Sample(x-1,y)-Sample(x+1,y))*2f,
            (Sample(x,y-1)-Sample(x,y+1))*2f,1).normalized;
        values[y*w+x]=new UnityEngine.Color(vector.x*.5f+.5f,vector.y*.5f+.5f,vector.z*.5f+.5f,1);
    }
    normal.SetPixels32(values);
    normal.Apply(true,false);
    if(temporary!=null) UnityEngine.Object.DestroyImmediate(temporary);
    return normal;
}
UnityEngine.Texture2D SurfaceMap(UnityEngine.Texture2D source,string pattern,float metallic,bool occlusion)
{
    var temporary=source.isReadable?null:Pattern(pattern);
    var height=temporary==null?source:temporary;
    var pixels=height.GetPixels();
    var result=new UnityEngine.Texture2D(height.width,height.height,UnityEngine.TextureFormat.RGBA32,true,true)
        {name=pattern+(occlusion?"-Occlusion":"-MetallicSmoothness"),wrapMode=UnityEngine.TextureWrapMode.Repeat,filterMode=UnityEngine.FilterMode.Bilinear};
    var output=new UnityEngine.Color32[pixels.Length];
    for(int i=0;i<pixels.Length;i++)
    {
        float h=pixels[i].grayscale;
        // URP consumes G for occlusion, R for metallic and A for smoothness.
        // This is procedural surface relief, not a geometry-baked AO map.
        output[i]=occlusion?new UnityEngine.Color(1,.70f+.30f*h,1,1):
            new UnityEngine.Color(UnityEngine.Mathf.Clamp01(metallic*(.85f+.15f*h)),0,0,.60f+.40f*h);
    }
    result.SetPixels32(output);
    result.Apply(true,false);
    if(temporary!=null) UnityEngine.Object.DestroyImmediate(temporary);
    return result;
}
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
    if (shader == null || !shader.isSupported)
        throw new System.InvalidOperationException("Required pipeline shader unavailable: " + shaderName);
    var root = new UnityEngine.GameObject(System.IO.Path.GetFileNameWithoutExtension(prefabPath));
    try
    {
        UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\','/'), System.IO.Path.GetFileName(folder));
        var textures = new System.Collections.Generic.Dictionary<string,UnityEngine.Texture2D>();
        foreach (var part in parts)
        {
            string name = (string)part["name"];
            var mesh = new UnityEngine.Mesh { name = name, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            mesh.vertices = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["vertices"], Vector));
            mesh.normals = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["normals"], Vector));
            mesh.triangles = part["indices"].ToObject<int[]>();
            mesh.uv = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["uvs"], UV));
            mesh.tangents = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["tangents"], Tangent));
            mesh.RecalculateBounds();
            UnityEditor.AssetDatabase.CreateAsset(mesh, folder + "/" + name + ".asset");
            var material = new UnityEngine.Material(shader) { name = name + "_material" };
            material.SetColor(colorProperty, Color(part["color"]).gamma);
            material.SetFloat("_Metallic", (float)part["metallic"]);
            material.SetFloat(smoothnessProperty, 1f - (float)part["roughness"]);
            var surface = part["surface"];
            if (surface != null && surface.Type != Newtonsoft.Json.Linq.JTokenType.Null && (string)surface["pattern"] != "solid")
            {
                string pattern = (string)surface["pattern"];
                UnityEngine.Texture2D texture=null;
                var existingPath=(string)surface["asset"];
                if (!string.IsNullOrEmpty(existingPath))
                {
                    texture=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(existingPath);
                    if(texture==null) throw new System.InvalidOperationException("Discovered texture no longer exists: "+existingPath);
                    var importer=UnityEditor.AssetImporter.GetAtPath(existingPath) as UnityEditor.TextureImporter;
                    var textureName=System.IO.Path.GetFileNameWithoutExtension(existingPath).ToLowerInvariant();
                    if((importer!=null && importer.textureType==UnityEditor.TextureImporterType.NormalMap) ||
                        textureName.Contains("normal") || textureName.Contains("metallic") || textureName.Contains("occlusion") || textureName.Contains("roughness") || textureName.Contains("smoothness"))
                        throw new System.InvalidOperationException("A data map cannot be used as a base-color texture: "+existingPath);
                }
                else if (!textures.TryGetValue(pattern, out texture))
                {
                    texture = Pattern(pattern);
                    UnityEditor.AssetDatabase.CreateAsset(texture, folder + "/" + pattern + "-Texture.asset");
                    textures.Add(pattern, texture);
                }
                var mapProperty = pipeline == null ? "_MainTex" : "_BaseMap";
                material.SetTexture(mapProperty, texture);
                material.SetTextureScale(mapProperty, UnityEngine.Vector2.one * Tile(surface));
                if ((bool?)surface["normal_map"]==true)
                {
                    var normalPath=(string)surface["normal_asset"];
                    UnityEngine.Texture2D normal;
                    if (!string.IsNullOrEmpty(normalPath))
                        normal=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(normalPath);
                    else
                    {
                        normalPath=folder+"/"+pattern+"-Normal.asset";
                        normal=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(normalPath);
                        if (normal==null)
                        {
                            normal=NormalMap(texture,pattern);
                            UnityEditor.AssetDatabase.CreateAsset(normal,normalPath);
                        }
                    }
                    if (normal==null) throw new System.InvalidOperationException("Normal texture unavailable.");
                    material.SetTexture("_BumpMap",normal);
                    material.SetTextureScale("_BumpMap",UnityEngine.Vector2.one*Tile(surface));
                    material.SetFloat("_BumpScale",NormalStrength(surface));
                    material.EnableKeyword("_NORMALMAP");
                }
                foreach(var map in new[]{new{field="packed_surface_map",slot="_MetallicGlossMap",suffix="-MetallicSmoothness",occlusion=false},
                                      new{field="occlusion_map",slot="_OcclusionMap",suffix="-Occlusion",occlusion=true}})
                {
                    if((bool?)surface[map.field]!=true) continue;
                    var mapPath=folder+"/"+pattern+map.suffix+(map.occlusion?"":("-"+UnityEngine.Mathf.RoundToInt((float)part["metallic"]*100)))+".asset";
                    var mapTexture=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(mapPath);
                    if(mapTexture==null)
                    {
                        mapTexture=SurfaceMap(texture,pattern,(float)part["metallic"],map.occlusion);
                        UnityEditor.AssetDatabase.CreateAsset(mapTexture,mapPath);
                    }
                    material.SetTexture(map.slot,mapTexture);
                    material.SetTextureScale(map.slot,UnityEngine.Vector2.one*Tile(surface));
                    material.EnableKeyword(map.occlusion?"_OCCLUSIONMAP":"_METALLICSPECGLOSSMAP");
                    if(map.occlusion) material.SetFloat("_OcclusionStrength",0.65f);
                }
            }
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
    int uvParts = 0;
    var texturedParts = new System.Collections.Generic.Dictionary<string,string>();
    var normalMappedParts = new System.Collections.Generic.Dictionary<string,string>();
    var packedMappedParts = new System.Collections.Generic.Dictionary<string,string>();
    var occlusionMappedParts = new System.Collections.Generic.Dictionary<string,string>();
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
        var uv = mesh.uv;
        var tangents = mesh.tangents;
        if (uv.Length != ((Newtonsoft.Json.Linq.JArray)part["uvs"]).Count ||
            tangents.Length != ((Newtonsoft.Json.Linq.JArray)part["tangents"]).Count)
            throw new System.InvalidOperationException("Saved UV or tangent count differs for " + name);
        for (int i = 0; i < uv.Length; i++)
            if ((uv[i] - UV(part["uvs"][i])).sqrMagnitude > 1e-10f)
                throw new System.InvalidOperationException("Saved UV differs for " + name);
        for (int i = 0; i < tangents.Length; i++)
            if ((tangents[i] - Tangent(part["tangents"][i])).sqrMagnitude > 1e-10f)
                throw new System.InvalidOperationException("Saved tangent differs for " + name);
        if (uv.Length > 0) uvParts++;
        if (UnityEngine.Mathf.Abs(material.GetFloat("_Metallic") - (float)part["metallic"]) > .001f ||
            UnityEngine.Mathf.Abs(material.GetFloat(smoothnessProperty) - (1f-(float)part["roughness"])) > .001f)
            throw new System.InvalidOperationException("Saved PBR finish differs for " + name);
        var surface = part["surface"];
        if (surface != null && surface.Type != Newtonsoft.Json.Linq.JTokenType.Null && (string)surface["pattern"] != "solid")
        {
            var mapProperty = pipeline == null ? "_MainTex" : "_BaseMap";
            var texture = material.GetTexture(mapProperty) as UnityEngine.Texture2D;
            var existingPath=(string)surface["asset"];
            var expectedTexturePath=string.IsNullOrEmpty(existingPath)?folder+"/"+(string)surface["pattern"]+"-Texture.asset":existingPath;
            if (texture == null || UnityEditor.AssetDatabase.GetAssetPath(texture) != expectedTexturePath ||
                material.GetTextureScale(mapProperty) != UnityEngine.Vector2.one * Tile(surface) || uv.Length != vertices.Length)
                throw new System.InvalidOperationException("Saved texture or UV binding differs for " + name);
            if (string.IsNullOrEmpty(existingPath))
            {
                var pixels = texture.GetPixels32();
                int low=255,high=0;
                foreach(var pixel in pixels) { low=System.Math.Min(low,pixel.r); high=System.Math.Max(high,pixel.r); }
                if(high-low<8) throw new System.InvalidOperationException("Texture pattern lacks contrast.");
            }
            texturedParts.Add(name, UnityEditor.AssetDatabase.GetAssetPath(texture));
            if ((bool?)surface["normal_map"]==true)
            {
                var normal=material.GetTexture("_BumpMap") as UnityEngine.Texture2D;
                var expectedNormal=(string)surface["normal_asset"];
                if(string.IsNullOrEmpty(expectedNormal)) expectedNormal=folder+"/"+(string)surface["pattern"]+"-Normal.asset";
                if(normal==null || UnityEditor.AssetDatabase.GetAssetPath(normal)!=expectedNormal ||
                    !material.IsKeywordEnabled("_NORMALMAP") ||
                    (material.GetTextureScale("_BumpMap")-UnityEngine.Vector2.one*Tile(surface)).sqrMagnitude>1e-6f ||
                    UnityEngine.Mathf.Abs(material.GetFloat("_BumpScale")-NormalStrength(surface))>1e-5f ||
                    mesh.tangents.Length!=vertices.Length)
                    throw new System.InvalidOperationException("Saved normal map or tangent binding differs for "+name);
                if(normal.isReadable)
                {
                    var normalPixels=normal.GetPixels32();
                    if(!System.Linq.Enumerable.Any(normalPixels,p=>UnityEngine.Mathf.Abs(p.r-128)>3||UnityEngine.Mathf.Abs(p.g-128)>3))
                        throw new System.InvalidOperationException("Normal map is flat for "+name);
                }
                normalMappedParts.Add(name,expectedNormal);
            }
            foreach(var map in new[]{new{field="packed_surface_map",slot="_MetallicGlossMap",suffix="-MetallicSmoothness",occlusion=false},
                                      new{field="occlusion_map",slot="_OcclusionMap",suffix="-Occlusion",occlusion=true}})
            {
                if((bool?)surface[map.field]!=true) continue;
                var expectedPath=folder+"/"+(string)surface["pattern"]+map.suffix+(map.occlusion?"":("-"+UnityEngine.Mathf.RoundToInt((float)part["metallic"]*100)))+".asset";
                var mapped=material.GetTexture(map.slot) as UnityEngine.Texture2D;
                if(mapped==null || UnityEditor.AssetDatabase.GetAssetPath(mapped)!=expectedPath ||
                    !material.IsKeywordEnabled(map.occlusion?"_OCCLUSIONMAP":"_METALLICSPECGLOSSMAP") ||
                    (material.GetTextureScale(map.slot)-UnityEngine.Vector2.one*Tile(surface)).sqrMagnitude>1e-6f)
                    throw new System.InvalidOperationException("Saved packed surface map binding differs for "+name);
                var mappedPixels=mapped.GetPixels32();
                int min=255,max=0;
                foreach(var px in mappedPixels){int value=map.occlusion?px.g:px.a;min=System.Math.Min(min,value);max=System.Math.Max(max,value);}
                if(max-min<3) throw new System.InvalidOperationException("Surface map lacks channel variation.");
                if(map.occlusion) occlusionMappedParts.Add(name,expectedPath);
                else packedMappedParts.Add(name,expectedPath);
            }
        }
        triangles += indices.Length / 3;
        var total = bounds ?? renderer.bounds;
        total.Encapsulate(renderer.bounds);
        bounds = total;
    }
    if (UnityEngine.Mathf.Abs(bounds.Value.min.y) > 0.001f)
        throw new System.InvalidOperationException("Ground pivot is incorrect.");
    var size = bounds.Value.size;
    return new { verified = true, dimensions = new[] { size.x, size.y, size.z }, triangles, partCount = parts.Count,
        groundPivot = bounds.Value.min.y, pipeline = pipeline == null ? "Built-in" : pipeline.name,
        uvParts, texturedParts, normalMappedParts, packedMappedParts, occlusionMappedParts };
}
finally { UnityEditor.PrefabUtility.UnloadPrefabContents(loaded); }
