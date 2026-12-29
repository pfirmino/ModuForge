var scene=UnityEngine.SceneManagement.SceneManager.GetSceneByPath(scenePath);
if(!scene.isLoaded || scene.isDirty || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode ||
    UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset==null)
    throw new System.InvalidOperationException("Ready saved URP scene required.");
var cameraRoot=System.Array.Find(scene.GetRootGameObjects(),go=>go.GetComponent<UnityEngine.Camera>()!=null);
var camera=cameraRoot.GetComponent<UnityEngine.Camera>();
if(lighting!="none")
{
    var lightRoot=new UnityEngine.GameObject("M7 Key Light");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lightRoot,scene);
    var sun=lightRoot.AddComponent<UnityEngine.Light>();
    sun.type=UnityEngine.LightType.Directional;
    sun.color=lighting=="warm"?new UnityEngine.Color(1,.88f,.72f):UnityEngine.Color.white;
    sun.intensity=1.2f;
    lightRoot.transform.rotation=UnityEngine.Quaternion.Euler(40,-35,0);
}
string asset="";
if(postprocess)
{
    var data=cameraRoot.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
    if(data==null)data=cameraRoot.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
    data.renderPostProcessing=true;data.volumeLayerMask=1;
    var root=new UnityEngine.GameObject("M7 Visual Volume");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root,scene);
    var volume=root.AddComponent<UnityEngine.Rendering.Volume>();
    volume.isGlobal=true;
    var profile=UnityEngine.ScriptableObject.CreateInstance<UnityEngine.Rendering.VolumeProfile>();
    asset=System.IO.Path.ChangeExtension(scenePath,null)+"-M7Volume.asset";
    if(UnityEditor.AssetDatabase.LoadMainAssetAtPath(asset)!=null) throw new System.InvalidOperationException("Volume path already exists.");
    UnityEditor.AssetDatabase.CreateAsset(profile,asset);
    var vignette=profile.Add<UnityEngine.Rendering.Universal.Vignette>(true);
    vignette.intensity.Override(.12f);
    UnityEditor.AssetDatabase.AddObjectToAsset(vignette,profile);
    volume.sharedProfile=profile;
    UnityEditor.AssetDatabase.SaveAssets();
}
if(!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene))
    throw new System.InvalidOperationException("Presentation scene save failed.");
return new {verified=true,asset,lighting,postprocess};
