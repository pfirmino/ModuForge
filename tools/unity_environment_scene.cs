var plan = Newtonsoft.Json.Linq.JObject.Parse(System.IO.File.ReadAllText(planPath));
var pipeline = UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset;
if (pipeline == null || !pipeline.supportsHDR || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode || UnityEditor.Lightmapping.isRunning)
    throw new System.InvalidOperationException("An idle HDR-capable URP editor is required.");
for (int i=0;i<UnityEngine.SceneManagement.SceneManager.sceneCount;i++)
    if (UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
        throw new System.InvalidOperationException("Save existing scene edits before creating the environment.");
if (UnityEditor.AssetDatabase.LoadMainAssetAtPath(scenePath)!=null)
    throw new System.InvalidOperationException("Destination already exists.");
UnityEngine.Vector3 Vec(Newtonsoft.Json.Linq.JToken v) => new UnityEngine.Vector3((float)v[0],(float)v[1],(float)v[2]);
UnityEngine.Color Color(Newtonsoft.Json.Linq.JToken v) => new UnityEngine.Color((float)v[0],(float)v[1],(float)v[2]);
var shader = UnityEngine.Shader.Find("Universal Render Pipeline/Lit");
if (shader==null || !shader.isSupported) throw new System.InvalidOperationException("URP Lit unavailable.");
foreach (var item in plan["placements"])
    if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>((string)item["prefab"])==null)
        throw new System.InvalidOperationException("Missing requested prefab.");
var scene=UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,UnityEditor.SceneManagement.NewSceneMode.Single);
if (!UnityEditor.AssetDatabase.IsValidFolder(folder))
    UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\','/'),System.IO.Path.GetFileName(folder));
var ground=UnityEngine.GameObject.CreatePrimitive(UnityEngine.PrimitiveType.Cube);
ground.name="Ground";
ground.transform.position=new UnityEngine.Vector3(0,-.1f,0);
ground.transform.localScale=new UnityEngine.Vector3((float)plan["floor_size"][0],.2f,(float)plan["floor_size"][1]);
var floorMaterial=new UnityEngine.Material(shader){color=Color(plan["floor_color"])};
UnityEditor.AssetDatabase.CreateAsset(floorMaterial,folder+"/Ground-Material.mat");
ground.GetComponent<UnityEngine.MeshRenderer>().sharedMaterial=floorMaterial;
var instances=new System.Collections.Generic.List<UnityEngine.GameObject>{ground};
foreach (var item in plan["placements"])
{
    var prefab=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>((string)item["prefab"]);
    var instance=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab,scene);
    instance.name=(string)item["name"];
    instance.transform.position=Vec(item["position"]);
    instance.transform.rotation=UnityEngine.Quaternion.Euler(0,(float)item["yaw"],0);
    instances.Add(instance);
}
var copies=new System.Collections.Generic.Dictionary<UnityEngine.Mesh,UnityEngine.Mesh>();
foreach (var instance in instances)
foreach (var filter in instance.GetComponentsInChildren<UnityEngine.MeshFilter>())
{
    var mesh=filter.sharedMesh;
    if(mesh==null) throw new System.InvalidOperationException("Missing mesh on static instance.");
    if(mesh.uv2.Length!=mesh.vertexCount)
    {
        if(!copies.TryGetValue(mesh,out var copy))
        {
            copy=UnityEngine.Object.Instantiate(mesh);
            copy.name=mesh.name+"-Lightmap";
            UnityEditor.Unwrapping.GenerateSecondaryUVSet(copy);
            if(copy.uv2.Length!=copy.vertexCount) throw new System.InvalidOperationException("Lightmap UV generation failed.");
            UnityEditor.AssetDatabase.CreateAsset(copy,folder+"/LightmapMesh-"+copies.Count+".asset");
            copies.Add(mesh,copy);
        }
        filter.sharedMesh=copy;
        UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(filter);
    }
    UnityEditor.GameObjectUtility.SetStaticEditorFlags(filter.gameObject,UnityEditor.StaticEditorFlags.ContributeGI);
    UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(filter.gameObject);
}
var lamp=new UnityEngine.GameObject("Sun");
var sun=lamp.AddComponent<UnityEngine.Light>();
sun.type=UnityEngine.LightType.Directional;
sun.color=Color(plan["light_color"]);
sun.intensity=(float)plan["light_intensity"];
sun.lightmapBakeType=UnityEngine.LightmapBakeType.Mixed;
sun.shadows=UnityEngine.LightShadows.Soft;
lamp.transform.rotation=UnityEngine.Quaternion.Euler(Vec(plan["light_euler"]));
UnityEngine.RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
UnityEngine.RenderSettings.ambientLight=new UnityEngine.Color(.65f,.65f,.65f);
UnityEngine.RenderSettings.sun=sun;
var cameraObject=new UnityEngine.GameObject("Main Camera");
cameraObject.tag="MainCamera";
var camera=cameraObject.AddComponent<UnityEngine.Camera>();
camera.clearFlags=UnityEngine.CameraClearFlags.SolidColor;
camera.backgroundColor=new UnityEngine.Color(.38f,.49f,.58f);
var propRenderers=new System.Collections.Generic.List<UnityEngine.MeshRenderer>();
for(int i=1;i<instances.Count;i++) propRenderers.AddRange(instances[i].GetComponentsInChildren<UnityEngine.MeshRenderer>());
var bounds=propRenderers[0].bounds;
foreach(var renderer in propRenderers) bounds.Encapsulate(renderer.bounds);
var direction=Vec(plan["camera_offset"]).normalized;
camera.aspect=1.5f;
camera.fieldOfView=45;
float distance=bounds.size.magnitude*1.3f;
for(int iteration=0;iteration<12;iteration++)
{
    camera.transform.position=bounds.center+direction*distance;
    camera.transform.LookAt(bounds.center);
    float minX=1,maxX=0,minY=1,maxY=0;
    foreach(var renderer in propRenderers)
    {
        var b=renderer.bounds;
        for(int mask=0;mask<8;mask++)
        {
            var point=new UnityEngine.Vector3((mask&1)==0?b.min.x:b.max.x,(mask&2)==0?b.min.y:b.max.y,(mask&4)==0?b.min.z:b.max.z);
            var v=camera.WorldToViewportPoint(point);
            minX=UnityEngine.Mathf.Min(minX,v.x);maxX=UnityEngine.Mathf.Max(maxX,v.x);
            minY=UnityEngine.Mathf.Min(minY,v.y);maxY=UnityEngine.Mathf.Max(maxY,v.y);
        }
    }
    if(minX<.1f || maxX>.9f || minY<.12f || maxY>.88f) distance*=1.12f;
    else if(maxX-minX<.55f && maxY-minY<.55f) distance*=.86f;
    else break;
}
if ((float?)plan["fill_intensity"] > 0)
{
    var fillObject=new UnityEngine.GameObject("Presentation Fill");
    var fill=fillObject.AddComponent<UnityEngine.Light>();
    fill.type=UnityEngine.LightType.Directional;
    fill.color=new UnityEngine.Color(.98f,.98f,1f);
    fill.intensity=(float)plan["fill_intensity"];
    fill.lightmapBakeType=UnityEngine.LightmapBakeType.Realtime;
    fill.shadows=UnityEngine.LightShadows.None;
    fillObject.transform.rotation=UnityEngine.Quaternion.LookRotation((bounds.center-camera.transform.position).normalized);
}
camera.allowHDR=true;
var data=cameraObject.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
if(data==null) data=cameraObject.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
data.renderPostProcessing=true;
data.volumeLayerMask=1;
var volumeObject=new UnityEngine.GameObject("Environment Volume");
var volume=volumeObject.AddComponent<UnityEngine.Rendering.Volume>();
volume.isGlobal=true;
var profile=UnityEngine.ScriptableObject.CreateInstance<UnityEngine.Rendering.VolumeProfile>();
UnityEditor.AssetDatabase.CreateAsset(profile,folder+"/Volume.asset");
var grading=profile.Add<UnityEngine.Rendering.Universal.ColorAdjustments>(true);
grading.postExposure.Override((float)plan["exposure"]);
grading.saturation.Override((float)plan["saturation"]);
var vignette=profile.Add<UnityEngine.Rendering.Universal.Vignette>(true);
vignette.intensity.Override((float)plan["vignette"]);
foreach(var component in profile.components)
    UnityEditor.AssetDatabase.AddObjectToAsset(component,profile);
volume.sharedProfile=profile;
var lighting=new UnityEngine.LightingSettings();
lighting.bakedGI=true;
lighting.realtimeGI=false;
lighting.lightmapper=UnityEngine.LightingSettings.Lightmapper.ProgressiveCPU;
lighting.lightmapResolution=12;
lighting.lightmapMaxSize=512;
lighting.directSampleCount=16;
lighting.indirectSampleCount=16;
lighting.environmentSampleCount=16;
lighting.maxBounces=1;
lighting.mixedBakeMode=UnityEngine.MixedLightingMode.IndirectOnly;
UnityEditor.AssetDatabase.CreateAsset(lighting,folder+"/Lighting.asset");
UnityEditor.Lightmapping.lightingSettings=lighting;
UnityEditor.AssetDatabase.SaveAssets();
if(!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene,scenePath))
    throw new System.InvalidOperationException("Environment scene save failed.");
if(!UnityEditor.Lightmapping.BakeAsync()) throw new System.InvalidOperationException("Unity refused to start the lighting bake.");
return new { scene=scenePath, instances=instances.Count, generatedLightmapMeshes=copies.Count, bakeStarted=true, pipeline=pipeline.name };
