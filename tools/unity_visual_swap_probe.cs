var scene=UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
if(!scene.isLoaded || !UnityEngine.Application.isPlaying)throw new System.InvalidOperationException("Expected requested Play Mode scene.");
var targets=new System.Collections.Generic.List<UnityEngine.GameObject>();
foreach(var name in runtimeTargets)
{
    var matches=System.Array.FindAll(scene.GetRootGameObjects(),g=>g.name==name);
    if(matches.Length!=1)throw new System.InvalidOperationException("Expected unique runtime target.");
    targets.Add(matches[0]);
}
var started=UnityEditor.EditorApplication.timeSinceStartup;
if(operation=="mesh")
    foreach(var target in targets)
    {
        var body=target.GetComponent<UnityEngine.Rigidbody>();
        if(body==null || body.isKinematic)throw new System.InvalidOperationException("Expected dynamic replacement fixture Rigidbody.");
        body.position=new UnityEngine.Vector3(body.position.x,1.5f,body.position.z);
        body.linearVelocity=UnityEngine.Vector3.zero;
    }
var errors=new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback capture=(message,stack,kind)=>{if(kind==UnityEngine.LogType.Error||kind==UnityEngine.LogType.Exception)errors.Add(message);};
UnityEngine.Application.logMessageReceived+=capture;
var seen=new System.Collections.Generic.HashSet<string>();
bool refs=true,physics=true,rendered=false;
var states=new System.Collections.Generic.List<string>();
bool animationPlaying=false;float maxAnimationTime=0;
UnityEditor.EditorApplication.CallbackFunction tick=null;
tick=()=>{
    foreach(var target in targets)
    {
        if(operation=="sprite")
        {
            var sprite=target.GetComponent<UnityEngine.SpriteRenderer>();
            refs &= sprite!=null && sprite.sprite!=null && UnityEditor.AssetDatabase.GetAssetPath(sprite.sprite)==replacementPath;
            if(sprite!=null && sprite.sprite!=null)seen.Add(sprite.sprite.name);
            var animation=target.GetComponent<UnityEngine.Animation>();
            if(animation!=null)
            {
                animationPlaying |= animation.isPlaying;
                foreach(UnityEngine.AnimationState state in animation)
                {
                    if(!states.Contains(state.name))states.Add(state.name);
                    maxAnimationTime=UnityEngine.Mathf.Max(maxAnimationTime,state.time);
                }
            }
            var animator=target.GetComponent<UnityEngine.Animator>();
            if(animator!=null && animator.runtimeAnimatorController!=null)
            {
                var state=animator.GetCurrentAnimatorStateInfo(0);
                animationPlaying |= animator.isActiveAndEnabled;
                maxAnimationTime=UnityEngine.Mathf.Max(maxAnimationTime,state.normalizedTime);
            }
            var collider=target.GetComponent<UnityEngine.Collider2D>();
            var body=target.GetComponent<UnityEngine.Rigidbody2D>();
            physics &= collider!=null && body!=null && collider.OverlapPoint(target.transform.position);
        }
        else if(operation=="mesh")
        {
            var visual=target.transform.Find("Replacement Visual");
            var variant=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(replacementPath);
            var template=variant==null?null:variant.transform.Find("Replacement Visual");
            refs &= visual!=null && template!=null;
            if(visual!=null && template!=null)
            {
                var expected=new System.Collections.Generic.HashSet<UnityEngine.Mesh>();
                foreach(var filter in template.GetComponentsInChildren<UnityEngine.MeshFilter>())expected.Add(filter.sharedMesh);
                foreach(var filter in visual.GetComponentsInChildren<UnityEngine.MeshFilter>())refs &= expected.Contains(filter.sharedMesh);
            }
            var body=target.GetComponent<UnityEngine.Rigidbody>();
            var collider=target.GetComponent<UnityEngine.Collider>();
            bool wired=false;
            foreach(var behavior in target.GetComponentsInChildren<UnityEngine.MonoBehaviour>(true))
            {
                if(behavior==null)continue;
                using var serialized=new UnityEditor.SerializedObject(behavior);
                var iterator=serialized.GetIterator();
                while(iterator.NextVisible(true))if(iterator.propertyType==UnityEditor.SerializedPropertyType.ObjectReference && iterator.objectReferenceValue==body)wired=true;
            }
            physics &= body!=null && collider!=null && wired;
            if(UnityEditor.EditorApplication.timeSinceStartup-started>=2.5)
                physics &= body.position.y<.05f && body.linearVelocity.magnitude<.1f;
        }
        else
        {
            var renderer=target.GetComponent<UnityEngine.MeshRenderer>();
            refs &= renderer!=null && renderer.sharedMaterial!=null && UnityEditor.AssetDatabase.GetAssetPath(renderer.sharedMaterial.GetTexture(textureProperty))==replacementPath;
            var collider=target.GetComponent<UnityEngine.Collider>();
            var body=target.GetComponent<UnityEngine.Rigidbody>();
            physics &= collider!=null && body!=null && collider.bounds.Contains(target.transform.position);
        }
    }
    if(UnityEditor.EditorApplication.timeSinceStartup-started<(operation=="mesh"?2.5:1.2))return;
    UnityEditor.EditorApplication.update-=tick;
    UnityEngine.Application.logMessageReceived-=capture;
    var camera=UnityEngine.Camera.main;
    if(camera!=null)
    {
        var buffer=UnityEngine.RenderTexture.GetTemporary(512,288,24);
        var previous=UnityEngine.RenderTexture.active;
        var image=new UnityEngine.Texture2D(512,288);
        try
        {
            var request=new UnityEngine.Rendering.RenderPipeline.StandardRequest{destination=buffer};
            UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(camera,request);
            UnityEngine.RenderTexture.active=buffer;
            image.ReadPixels(new UnityEngine.Rect(0,0,512,288),0,0);
            System.IO.File.WriteAllBytes(renderPath,UnityEngine.ImageConversion.EncodeToPNG(image));rendered=true;
        }
        catch(System.Exception error){errors.Add(error.Message);}
        finally{UnityEngine.RenderTexture.active=previous;UnityEngine.RenderTexture.ReleaseTemporary(buffer);UnityEngine.Object.DestroyImmediate(image);}
    }
    UnityEditor.SessionState.SetString(key,Newtonsoft.Json.JsonConvert.SerializeObject(new{
        passed=refs && physics && rendered && (operation!="sprite" || seen.Count>=requiredFrames) && errors.Count==0,
        refs,physics,rendered,frames=seen.Count,targets=targets.Count,animationPlaying,maxAnimationTime,states,errors}));
};
UnityEditor.EditorApplication.update+=tick;
return true;
