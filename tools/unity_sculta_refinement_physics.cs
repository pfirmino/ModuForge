if(!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path!=destination)
    throw new System.InvalidOperationException("Expected verified Play Mode fixture scene.");
var errors=new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback capture=(message,stack,kind)=>{
    if(kind==UnityEngine.LogType.Error || kind==UnityEngine.LogType.Exception) errors.Add(message);
};
UnityEngine.Application.logMessageReceived+=capture;
var isolated=new System.Collections.Generic.List<UnityEngine.SceneManagement.Scene>();
try
{
    var paths=new[]{sourcePath,variantPath};
    var bodies=new System.Collections.Generic.List<UnityEngine.Rigidbody>();
    var referenceCounts=new System.Collections.Generic.List<int>();
    var physics=new System.Collections.Generic.List<UnityEngine.PhysicsScene>();
    foreach(var path in paths)
    {
        var scene=UnityEngine.SceneManagement.SceneManager.CreateScene("ModuForgePhysics-"+isolated.Count,
            new UnityEngine.SceneManagement.CreateSceneParameters(UnityEngine.SceneManagement.LocalPhysicsMode.Physics3D));
        isolated.Add(scene);
        var floor=UnityEngine.GameObject.CreatePrimitive(UnityEngine.PrimitiveType.Cube);
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(floor,scene);
        floor.transform.position=new UnityEngine.Vector3(0,-.25f,0);
        floor.transform.localScale=new UnityEngine.Vector3(20,.5f,20);
        var asset=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
        var root=UnityEngine.Object.Instantiate(asset);
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root,scene);
        var body=root.GetComponent<UnityEngine.Rigidbody>();
        var collider=root.GetComponent<UnityEngine.BoxCollider>();
        if(body==null || collider==null || body.isKinematic || !body.useGravity)
            throw new System.InvalidOperationException("Expected dynamic root Rigidbody and BoxCollider on both assets.");
        body.position=new UnityEngine.Vector3(0,1.5f,0);
        body.rotation=UnityEngine.Quaternion.identity;
        body.linearVelocity=UnityEngine.Vector3.zero;
        body.angularVelocity=UnityEngine.Vector3.zero;
        int referenceCount=0;
        foreach(var behavior in root.GetComponentsInChildren<UnityEngine.MonoBehaviour>(true))
        {
            if(behavior==null) throw new System.InvalidOperationException("Missing runtime script.");
            using var serialized=new UnityEditor.SerializedObject(behavior);
            var iterator=serialized.GetIterator();
            while(iterator.NextVisible(true))
                if(iterator.propertyType==UnityEditor.SerializedPropertyType.ObjectReference && iterator.objectReferenceValue==body)
                    referenceCount++;
        }
        referenceCounts.Add(referenceCount);
        bodies.Add(body);
        physics.Add(UnityEngine.PhysicsSceneExtensions.GetPhysicsScene(scene));
    }
    float maximumError=0,initial=bodies[0].position.y;
    const int steps=180;
    const float step=.02f;
    for(int i=0;i<steps;i++)
    {
        for(int k=0;k<physics.Count;k++) physics[k].Simulate(step);
        maximumError=UnityEngine.Mathf.Max(maximumError,UnityEngine.Vector3.Distance(bodies[0].position,bodies[1].position));
    }
    float sourceRest=bodies[0].position.y,variantRest=bodies[1].position.y;
    float sourceSpeed=bodies[0].linearVelocity.magnitude,variantSpeed=bodies[1].linearVelocity.magnitude;
    bool passed=errors.Count==0 && referenceCounts[0]==referenceCounts[1] && (!requireReference || referenceCounts[0]>0) && initial-sourceRest>1f && UnityEngine.Mathf.Abs(sourceRest)<.05f &&
        UnityEngine.Mathf.Abs(variantRest)<.05f && maximumError<.01f && sourceSpeed<.05f && variantSpeed<.05f;
    UnityEditor.SessionState.SetString(key,Newtonsoft.Json.JsonConvert.SerializeObject(new {passed,steps,step,
        initial,sourceRest,variantRest,sourceSpeed,variantSpeed,maximumError,referenceCounts,errors}));
}
catch(System.Exception error)
{
    UnityEditor.SessionState.SetString(key,Newtonsoft.Json.JsonConvert.SerializeObject(new {passed=false,error=error.Message,errors}));
}
finally
{
    UnityEngine.Application.logMessageReceived-=capture;
    foreach(var scene in isolated) UnityEngine.SceneManagement.SceneManager.UnloadSceneAsync(scene);
}
return true;
