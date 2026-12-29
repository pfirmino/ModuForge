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
int linked=0, lightmapped=0;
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
    foreach(var renderer in renderers) box.Encapsulate(renderer.bounds);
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
UnityEngine.Color32[] baseline=null, processed=null;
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
}
finally
{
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
return new { verified=linked>0 && lightmapped>0 && changed>100, linkedPrefabs=linked, lightmappedRenderers=lightmapped,
    lightmaps=UnityEngine.LightmapSettings.lightmaps.Length, lightingData=UnityEditor.AssetDatabase.GetAssetPath(lightingData),
    volumeProfile=UnityEditor.AssetDatabase.GetAssetPath(profile), postProcessChangedPixels=changed, groundedNonOverlapping=true, cameraCoverage=new[]{maxX-minX,maxY-minY}, shader="Universal Render Pipeline/Lit" };
