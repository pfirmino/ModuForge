// Copy an existing authored gameplay scene and replace only the visual child.
if(UnityEditor.AssetDatabase.LoadMainAssetAtPath(outputScene)!=null)throw new System.InvalidOperationException("Scene destination occupied.");
if(!UnityEditor.AssetDatabase.CopyAsset(sourceScene,outputScene))throw new System.InvalidOperationException("Scene copy failed.");
var previous=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(outputScene,UnityEditor.SceneManagement.OpenSceneMode.Additive);
try
{
    var roots=System.Array.FindAll(scene.GetRootGameObjects(),g=>g.name==targetName);
    if(roots.Length!=1)throw new System.InvalidOperationException("Expected unique gameplay root.");
    var root=roots[0];
    var body=root.GetComponent<UnityEngine.CharacterController>();
    if(body==null)throw new System.InvalidOperationException("Expected a gameplay CharacterController capsule.");
    var driver=root.GetComponent<ModuForge.Gameplay.Character3D.HumanoidLocomotionAnimator>();
    var old=root.transform.Find("Rig Visual");
    if(old!=null)
    {
        foreach(var component in root.GetComponentsInChildren<UnityEngine.Component>(true))
        {
            if(component==null || component.transform.IsChildOf(old) || component is UnityEngine.Transform || component==driver)continue;
            using var serialized=new UnityEditor.SerializedObject(component);
            var iterator=serialized.GetIterator();
            while(iterator.NextVisible(true))
            {
                if(iterator.propertyType!=UnityEditor.SerializedPropertyType.ObjectReference)continue;
                var reference=iterator.objectReferenceValue;
                var transform=reference is UnityEngine.Component c?c.transform:reference is UnityEngine.GameObject g?g.transform:null;
                if(transform!=null && transform.IsChildOf(old))
                    throw new System.InvalidOperationException("Gameplay references old rig objects; explicit remapping is required.");
            }
        }
        UnityEngine.Object.DestroyImmediate(old.gameObject);
    }
    foreach(var renderer in root.GetComponentsInChildren<UnityEngine.Renderer>(true))
        renderer.enabled=false;
    var model=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(modelPath);
    var avatar=System.Array.Find(UnityEditor.AssetDatabase.LoadAllAssetsAtPath(modelPath),a=>a is UnityEngine.Avatar av&&av.isValid&&av.isHuman) as UnityEngine.Avatar;
    var controller=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.RuntimeAnimatorController>(controllerPath);
    if(model==null||avatar==null||controller==null)throw new System.InvalidOperationException("Verified model/avatar/controller missing.");
    var holder=new UnityEngine.GameObject("Rig Visual");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(holder,scene);holder.transform.SetParent(root.transform,false);
    var instance=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(model,scene);
    instance.transform.SetParent(holder.transform,false);
    var animator=instance.GetComponent<UnityEngine.Animator>();
    if(animator==null)animator=instance.AddComponent<UnityEngine.Animator>();
    animator.avatar=avatar;animator.runtimeAnimatorController=controller;animator.applyRootMotion=false;animator.cullingMode=UnityEngine.AnimatorCullingMode.AlwaysAnimate;
    var renderers=instance.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>(true);
    if(renderers.Length==0)throw new System.InvalidOperationException("Character skin missing.");
    UnityEngine.Bounds Bounds()
    {
        var bounds=renderers[0].bounds;foreach(var renderer in renderers)bounds.Encapsulate(renderer.bounds);return bounds;
    }
    var bounds=Bounds();
    if(bounds.size.y<=.001f)throw new System.InvalidOperationException("Invalid rig height.");
    float scale=body.height/bounds.size.y;
    holder.transform.localScale=UnityEngine.Vector3.one*scale;
    bounds=Bounds();
    var targetCenter=root.transform.TransformPoint(body.center);
    holder.transform.position+=new UnityEngine.Vector3(targetCenter.x-bounds.center.x,targetCenter.y-body.height/2-bounds.min.y,targetCenter.z-bounds.center.z);
    var fitted=Bounds();
    if(driver==null)driver=root.AddComponent<ModuForge.Gameplay.Character3D.HumanoidLocomotionAnimator>();
    using(var serialized=new UnityEditor.SerializedObject(driver))
    {
        serialized.FindProperty("animator").objectReferenceValue=animator;
        serialized.FindProperty("controller").objectReferenceValue=body;
        serialized.ApplyModifiedPropertiesWithoutUndo();
    }
    UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(animator);
    if(!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene))throw new System.InvalidOperationException("Rigged scene save failed.");
    return new {verified=true,scene=outputScene,model=modelPath,controller=controllerPath,avatar=avatar.name,scale,height=fitted.size.y,
        capsuleHeight=body.height,ground=fitted.min.y,expectedGround=targetCenter.y-body.height/2,renderers=renderers.Length};
}
finally{UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);if(previous.isLoaded)UnityEditor.SceneManagement.EditorSceneManager.SetActiveScene(previous);}
