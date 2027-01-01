var scene=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if(scene.path!=scenePath || UnityEditor.Lightmapping.isRunning)
    throw new System.InvalidOperationException("Expected actual completed bake in target scene.");
if(!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene))
    throw new System.InvalidOperationException("Could not save baked scene.");
UnityEditor.AssetDatabase.SaveAssets();
scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(scenePath);
var plan=Newtonsoft.Json.Linq.JObject.Parse(System.IO.File.ReadAllText(planPath));
var camera=UnityEngine.Camera.main;
var cameraData=camera.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
var volume=UnityEngine.Object.FindFirstObjectByType<UnityEngine.Rendering.Volume>();
var profile=volume.sharedProfile;
var lightingData=UnityEditor.Lightmapping.lightingDataAsset;
var lighting=UnityEditor.Lightmapping.lightingSettings;
if(lightingData==null || lighting==null || UnityEditor.AssetDatabase.GetAssetPath(lighting)!=folder+"/Lighting.asset" ||
    UnityEditor.AssetDatabase.GetAssetPath(profile)!=folder+"/Volume.asset" || !cameraData.renderPostProcessing ||
    (cameraData.volumeLayerMask.value & (1 << volume.gameObject.layer))==0 || !volume.isGlobal ||
    !profile.TryGet<UnityEngine.Rendering.Universal.ColorAdjustments>(out var grading) ||
    !profile.TryGet<UnityEngine.Rendering.Universal.Vignette>(out var vignette) ||
    !grading.postExposure.overrideState || !grading.saturation.overrideState || !vignette.intensity.overrideState)
    throw new System.InvalidOperationException("Saved lighting or Volume settings are missing.");
int linked=0, lightmapped=0, preservedMaterialBindings=0, normalMappedRenderers=0, packedMappedRenderers=0, occlusionMappedRenderers=0;
var propBounds=new System.Collections.Generic.List<UnityEngine.Bounds>();
camera.aspect=1.5f;
foreach(var item in plan["placements"])
{
    var root=System.Array.Find(scene.GetRootGameObjects(), obj=>obj.name==(string)item["name"]);
    var source=UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(root);
    if(source==null || UnityEditor.AssetDatabase.GetAssetPath(source)!=(string)item["prefab"] ||
        (root.transform.position-new UnityEngine.Vector3((float)item["position"][0],(float)item["position"][1],(float)item["position"][2])).sqrMagnitude>.000001f)
        throw new System.InvalidOperationException("Saved prefab or placement differs.");
    var renderers=root.GetComponentsInChildren<UnityEngine.MeshRenderer>();
    var box=renderers[0].bounds;
    foreach(var renderer in renderers)
    {
        box.Encapsulate(renderer.bounds);
        var originalRenderer=UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(renderer);
        if(originalRenderer==null || originalRenderer.sharedMaterials.Length!=renderer.sharedMaterials.Length)
            throw new System.InvalidOperationException("Saved material binding differs from source prefab.");
        for(int slot=0;slot<renderer.sharedMaterials.Length;slot++)
        {
            var material=renderer.sharedMaterials[slot];
            if(material!=originalRenderer.sharedMaterials[slot] || material==null || !material.shader.isSupported)
                throw new System.InvalidOperationException("Saved renderer changed a source material.");
            preservedMaterialBindings++;
            if(material.IsKeywordEnabled("_NORMALMAP"))
            {
                if(material.GetTexture("_BumpMap")==null ||
                    renderer.GetComponent<UnityEngine.MeshFilter>().sharedMesh.tangents.Length!=renderer.GetComponent<UnityEngine.MeshFilter>().sharedMesh.vertexCount)
                    throw new System.InvalidOperationException("Saved normal-mapped renderer lacks map or tangent channel.");
                normalMappedRenderers++;
            }
            if(material.IsKeywordEnabled("_METALLICSPECGLOSSMAP"))
            {
                if(material.GetTexture("_MetallicGlossMap")==null)
                    throw new System.InvalidOperationException("Saved packed-map renderer lacks its material map.");
                packedMappedRenderers++;
            }
            if(material.IsKeywordEnabled("_OCCLUSIONMAP"))
            {
                if(material.GetTexture("_OcclusionMap")==null)
                    throw new System.InvalidOperationException("Saved occlusion-mapped renderer lacks its material map.");
                occlusionMappedRenderers++;
            }
        }
    }
    if (UnityEngine.Mathf.Abs(box.min.y)>.001f)
        throw new System.InvalidOperationException("Prefab is not grounded: "+root.name);
    foreach(var previous in propBounds)
        if(previous.Intersects(box)) throw new System.InvalidOperationException("Prefab bounds overlap: "+root.name);
    propBounds.Add(box);
    linked++;
}
float minX=1,maxX=0,minY=1,maxY=0;
foreach(var box in propBounds)
for(int mask=0;mask<8;mask++)
{
    var point=new UnityEngine.Vector3((mask&1)==0?box.min.x:box.max.x,(mask&2)==0?box.min.y:box.max.y,(mask&4)==0?box.min.z:box.max.z);
    var viewport=camera.WorldToViewportPoint(point);
    if(viewport.z<=0 || viewport.x<.02f || viewport.x>.98f || viewport.y<.02f || viewport.y>.98f)
        throw new System.InvalidOperationException("A requested prop is outside the saved camera frame.");
    minX=UnityEngine.Mathf.Min(minX,viewport.x);maxX=UnityEngine.Mathf.Max(maxX,viewport.x);
    minY=UnityEngine.Mathf.Min(minY,viewport.y);maxY=UnityEngine.Mathf.Max(maxY,viewport.y);
}
if(maxX-minX<.35f && maxY-minY<.35f)
    throw new System.InvalidOperationException("Requested props occupy too little of the camera frame.");
foreach(var root in scene.GetRootGameObjects())
foreach(var renderer in root.GetComponentsInChildren<UnityEngine.MeshRenderer>())
{
    if(renderer.sharedMaterial.shader.name!="Universal Render Pipeline/Lit" || renderer.lightmapIndex<0 ||
       renderer.lightmapIndex>=UnityEngine.LightmapSettings.lightmaps.Length ||
       renderer.GetComponent<UnityEngine.MeshFilter>().sharedMesh.uv2.Length==0)
        throw new System.InvalidOperationException("Saved renderer lacks URP Lit or baked lightmap: "+renderer.name);
    lightmapped++;
}
var buffer=UnityEngine.RenderTexture.GetTemporary(768,512,24,UnityEngine.RenderTextureFormat.ARGBHalf);
var original=UnityEngine.RenderTexture.active;
var originalTarget=camera.targetTexture;
var originalPost=cameraData.renderPostProcessing;
var image=new UnityEngine.Texture2D(768,512);
UnityEngine.Color32[] baseline=null, processed=null, noFill=null;
var fillRoot=System.Array.Find(scene.GetRootGameObjects(),obj=>obj.name=="Presentation Fill");
var fill=fillRoot==null?null:fillRoot.GetComponent<UnityEngine.Light>();
bool originalFill=fill!=null && fill.enabled;
if ((float?)plan["fill_intensity"]>0 && (fill==null || !originalFill || UnityEngine.Mathf.Abs(fill.intensity-(float)plan["fill_intensity"])>.001f))
    throw new System.InvalidOperationException("Saved presentation fill is missing.");
try
{
    camera.targetTexture=buffer;
    for(int i=0;i<2;i++)
    {
        cameraData.renderPostProcessing=i==1;
        var request=new UnityEngine.Rendering.RenderPipeline.StandardRequest { destination=buffer };
        if(!UnityEngine.Rendering.RenderPipeline.SupportsRenderRequest(camera,request))
            throw new System.InvalidOperationException("URP does not support camera preview rendering.");
        UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(camera,request);
        UnityEngine.RenderTexture.active=buffer;
        image.ReadPixels(new UnityEngine.Rect(0,0,768,512),0,0);
        image.Apply();
        System.IO.File.WriteAllBytes(i==0?beforePath:afterPath,UnityEngine.ImageConversion.EncodeToPNG(image));
        if(i==0) baseline=image.GetPixels32(); else processed=image.GetPixels32();
    }
    if(fill!=null)
    {
        fill.enabled=false;
        var comparisonRequest=new UnityEngine.Rendering.RenderPipeline.StandardRequest { destination=buffer };
        UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(camera,comparisonRequest);
        UnityEngine.RenderTexture.active=buffer;
        image.ReadPixels(new UnityEngine.Rect(0,0,768,512),0,0);
        image.Apply();
        noFill=image.GetPixels32();
        System.IO.File.WriteAllBytes(System.IO.Path.Combine(System.IO.Path.GetDirectoryName(afterPath),"fill-off.png"),UnityEngine.ImageConversion.EncodeToPNG(image));
    }
}
finally
{
    if(fill!=null) fill.enabled=originalFill;
    camera.targetTexture=originalTarget;
    cameraData.renderPostProcessing=originalPost;
    UnityEngine.RenderTexture.active=original;
    UnityEngine.RenderTexture.ReleaseTemporary(buffer);
    UnityEngine.Object.DestroyImmediate(image);
}
int changed=0;
for(int i=0;i<baseline.Length;i++)
    if(System.Math.Abs(baseline[i].r-processed[i].r)+System.Math.Abs(baseline[i].g-processed[i].g)+System.Math.Abs(baseline[i].b-processed[i].b)>5)
        changed++;
int brighter=0;
double fillGain=0;
if(noFill!=null)
{
    for(int i=0;i<processed.Length;i++)
    {
        int gain=processed[i].r+processed[i].g+processed[i].b-noFill[i].r-noFill[i].g-noFill[i].b;
        if(gain>12){brighter++;fillGain+=gain/3.0;}
    }
    if(brighter<500) throw new System.InvalidOperationException("Presentation fill did not visibly improve the rendered lighting.");
}
return new { verified=linked>0 && lightmapped>0 && changed>100, fillBrighterPixels=brighter, fillAverageGain=brighter==0?0:fillGain/brighter, linkedPrefabs=linked, lightmappedRenderers=lightmapped,
    preservedMaterialBindings, normalMappedRenderers, packedMappedRenderers, occlusionMappedRenderers,
    lightmaps=UnityEngine.LightmapSettings.lightmaps.Length, lightingData=UnityEditor.AssetDatabase.GetAssetPath(lightingData),
    volumeProfile=UnityEditor.AssetDatabase.GetAssetPath(profile), postProcessChangedPixels=changed, groundedNonOverlapping=true, cameraCoverage=new[]{maxX-minX,maxY-minY}, shader="Universal Render Pipeline/Lit" };
