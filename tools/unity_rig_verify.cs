var previous=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(outputScene,UnityEditor.SceneManagement.OpenSceneMode.Additive);
try{
var root=System.Array.Find(scene.GetRootGameObjects(),g=>g.name==targetName);
var holder=root==null?null:root.transform.Find("Rig Visual");
var animator=holder==null?null:holder.GetComponentInChildren<UnityEngine.Animator>();
var body=root==null?null:root.GetComponent<UnityEngine.CharacterController>();
bool passed=animator!=null && animator.avatar!=null && animator.avatar.isHuman && animator.avatar.isValid &&
    UnityEditor.AssetDatabase.GetAssetPath(animator.avatar)==modelPath &&
    UnityEditor.AssetDatabase.GetAssetPath(animator.runtimeAnimatorController)==controllerPath &&
    !animator.applyRootMotion && body!=null;
var types=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(root.GetComponents<UnityEngine.Component>(),c=>c.GetType().FullName));
var refs=new System.Collections.Generic.List<string>();
foreach(var behavior in root.GetComponents<UnityEngine.MonoBehaviour>())
{
    using var serialized=new UnityEditor.SerializedObject(behavior);
    var it=serialized.GetIterator();
    while(it.NextVisible(true))
        if(it.propertyType==UnityEditor.SerializedPropertyType.ObjectReference && it.objectReferenceValue!=null)
        {
            var obj=it.objectReferenceValue;refs.Add(behavior.GetType().Name+"."+it.propertyPath+"="+obj.name);
        }
}
return new {verified=passed,types,refs,position=new[]{root.transform.position.x,root.transform.position.y,root.transform.position.z},
    capsuleHeight=body.height,capsuleRadius=body.radius,skinCount=holder.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>().Length};
}
finally{UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);if(previous.isLoaded)UnityEditor.SceneManagement.EditorSceneManager.SetActiveScene(previous);}
