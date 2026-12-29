var scene=UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
if(!UnityEngine.Application.isPlaying || !scene.isLoaded)throw new System.InvalidOperationException("Expected Play Mode rig scene.");
var root=System.Array.Find(scene.GetRootGameObjects(),g=>g.name==targetName);
var animator=root.transform.Find("Rig Visual").GetComponentInChildren<UnityEngine.Animator>();
var skin=animator.GetComponentInChildren<UnityEngine.SkinnedMeshRenderer>();
var driver=root.GetComponent<ModuForge.Gameplay.Character3D.HumanoidLocomotionAnimator>();
if(driver!=null)driver.enabled=false;
// Hold controller transitions during the independent per-clip deformation probe.
animator.SetBool("Grounded",true);
var clips=new[]{"Idle","Walk","Run","Jump"};
var bones=new[]{UnityEngine.HumanBodyBones.Hips,UnityEngine.HumanBodyBones.Head,UnityEngine.HumanBodyBones.LeftUpperLeg,
 UnityEngine.HumanBodyBones.RightUpperLeg,UnityEngine.HumanBodyBones.LeftUpperArm,UnityEngine.HumanBodyBones.RightUpperArm};
var transforms=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(bones,b=>animator.GetBoneTransform(b)));
if(System.Array.Exists(transforms,t=>t==null))throw new System.InvalidOperationException("Missing runtime humanoid bone.");
var mesh=new UnityEngine.Mesh();
var errors=new System.Collections.Generic.List<string>();
var receipts=new System.Collections.Generic.List<object>();
UnityEngine.Application.LogCallback capture=(message,trace,type)=>{if(type==UnityEngine.LogType.Error||type==UnityEngine.LogType.Exception)errors.Add(message);};
UnityEngine.Application.logMessageReceived+=capture;
int index=0;double started=UnityEditor.EditorApplication.timeSinceStartup;
UnityEngine.Quaternion[] initial=null;UnityEngine.Vector3[] initialMesh=null;
bool passed=true;
float peakAngle=0,peakMesh=0;
var rootStart=root.transform.position;
void SelectClip(string name)
{
    animator.SetBool("Grounded",name!="Jump");
    animator.SetFloat("Speed",name=="Run"?2f:name=="Walk"?1f:0f);
    animator.Play(name,0,0);
}
SelectClip(clips[index]);
void RenderPose(string name)
{
    var preview=UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
    var previews=new System.Collections.Generic.List<UnityEngine.Mesh>();
    var previous=UnityEngine.RenderTexture.active;
    UnityEngine.RenderTexture buffer=null;
    UnityEngine.Texture2D image=null;
    try
    {
        var renderers=animator.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>(true);
        var bounds=new UnityEngine.Bounds();
        bool found=false;
        foreach(var renderer in renderers)
        {
            var baked=new UnityEngine.Mesh();
            previews.Add(baked);renderer.BakeMesh(baked);
            var item=new UnityEngine.GameObject(renderer.name);
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(item,preview);
            item.transform.SetPositionAndRotation(renderer.transform.position,renderer.transform.rotation);
            item.transform.localScale=renderer.transform.lossyScale;
            item.AddComponent<UnityEngine.MeshFilter>().sharedMesh=baked;
            var visual=item.AddComponent<UnityEngine.MeshRenderer>();visual.sharedMaterials=renderer.sharedMaterials;
            if(!found){bounds=visual.bounds;found=true;}else bounds.Encapsulate(visual.bounds);
        }
        if(!found)throw new System.InvalidOperationException("No baked skin to render.");
        var photo=new UnityEngine.GameObject("Rig Preview Camera");
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(photo,preview);
        var camera=photo.AddComponent<UnityEngine.Camera>();camera.scene=preview;
        camera.orthographic=true;camera.orthographicSize=bounds.size.magnitude*.57f;
        camera.transform.position=bounds.center+root.transform.forward*(bounds.size.magnitude+2f);
        camera.transform.LookAt(bounds.center);
        camera.clearFlags=UnityEngine.CameraClearFlags.SolidColor;camera.backgroundColor=new UnityEngine.Color(.15f,.19f,.25f);
        foreach(var angles in new[]{new UnityEngine.Vector3(30,-30,0),new UnityEngine.Vector3(25,150,0)})
        {
            var lamp=new UnityEngine.GameObject("Rig Preview Light");UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lamp,preview);
            var light=lamp.AddComponent<UnityEngine.Light>();light.type=UnityEngine.LightType.Directional;light.intensity=.7f;lamp.transform.rotation=UnityEngine.Quaternion.Euler(angles);
        }
        buffer=UnityEngine.RenderTexture.GetTemporary(512,512,24);image=new UnityEngine.Texture2D(512,512);
        camera.targetTexture=buffer;
        var request=new UnityEngine.Rendering.RenderPipeline.StandardRequest{destination=buffer};
        UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(camera,request);
        UnityEngine.RenderTexture.active=buffer;image.ReadPixels(new UnityEngine.Rect(0,0,512,512),0,0);
        var bytes=UnityEngine.ImageConversion.EncodeToPNG(image);
        System.IO.File.WriteAllBytes(System.IO.Path.Combine(System.IO.Path.GetDirectoryName(renderPath),name+".png"),bytes);
        System.IO.File.WriteAllBytes(renderPath,bytes);
    }
    finally
    {
        UnityEngine.RenderTexture.active=previous;
        if(buffer!=null)UnityEngine.RenderTexture.ReleaseTemporary(buffer);
        if(image!=null)UnityEngine.Object.DestroyImmediate(image);
        UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);
        foreach(var baked in previews)UnityEngine.Object.DestroyImmediate(baked);
    }
}
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
    try
    {
        double elapsed=UnityEditor.EditorApplication.timeSinceStartup-started;
        if(elapsed<.08)return;
        var state=animator.GetCurrentAnimatorStateInfo(0);
        if(initial==null)
        {
            initial=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(transforms,t=>t.localRotation));
            skin.BakeMesh(mesh);initialMesh=mesh.vertices;
        }
        else
        {
            for(int i=0;i<transforms.Length;i++)peakAngle=UnityEngine.Mathf.Max(peakAngle,UnityEngine.Quaternion.Angle(initial[i],transforms[i].localRotation));
            skin.BakeMesh(mesh);var vertices=mesh.vertices;
            for(int i=0;i<vertices.Length;i+=UnityEngine.Mathf.Max(1,vertices.Length/200))
                peakMesh=UnityEngine.Mathf.Max(peakMesh,UnityEngine.Vector3.Distance(initialMesh[i],vertices[i]));
        }
        if(elapsed<.48)return;
        bool current=state.IsName(clips[index]) && state.normalizedTime>0 && peakAngle>.05f && peakMesh>.00001f;
        receipts.Add(new {name=clips[index],passed=current,normalizedTime=state.normalizedTime,boneDegrees=peakAngle,meshDisplacement=peakMesh});
        passed &= current;
        RenderPose(clips[index]);
        index++;
        if(index<clips.Length)
        {
            SelectClip(clips[index]);started=UnityEditor.EditorApplication.timeSinceStartup;initial=null;initialMesh=null;peakAngle=0;peakMesh=0;
            return;
        }
        UnityEditor.EditorApplication.update-=tick;UnityEngine.Application.logMessageReceived-=capture;UnityEngine.Object.DestroyImmediate(mesh);
        UnityEditor.SessionState.SetString(key,Newtonsoft.Json.JsonConvert.SerializeObject(new {passed=passed&&errors.Count==0,clips=receipts,rootMotionDisabled=!animator.applyRootMotion,errors}));
    }
    catch(System.Exception error)
    {
        UnityEditor.EditorApplication.update-=tick;UnityEngine.Application.logMessageReceived-=capture;UnityEngine.Object.DestroyImmediate(mesh);
        UnityEditor.SessionState.SetString(key,Newtonsoft.Json.JsonConvert.SerializeObject(new {passed=false,error=error.Message,clips=receipts,errors}));
    }
};
UnityEditor.EditorApplication.update+=tick;
return true;
