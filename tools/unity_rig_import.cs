// Import isolated humanoid copies. Unity's importer owns avatar generation.
if(UnityEditor.AssetDatabase.IsValidFolder(outputFolder))throw new System.InvalidOperationException("Rig output folder already exists.");
UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(outputFolder).Replace('\\','/'),System.IO.Path.GetFileName(outputFolder));
string Copy(string input,string name)
{
    if(!input.EndsWith(".fbx",System.StringComparison.OrdinalIgnoreCase))throw new System.InvalidOperationException("Expected an FBX model.");
    var path=outputFolder+"/"+name+".fbx";
    if(!UnityEditor.AssetDatabase.CopyAsset(input,path))throw new System.InvalidOperationException("Unable to copy source FBX.");
    return path;
}
UnityEngine.Avatar Avatar(string path)
{
    var avatars=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.OfType<UnityEngine.Avatar>(UnityEditor.AssetDatabase.LoadAllAssetsAtPath(path)));
    var avatar=System.Array.Find(avatars,a=>a.isValid&&a.isHuman);
    if(avatar==null)throw new System.InvalidOperationException("Humanoid avatar is invalid: "+path);
    return avatar;
}
object InspectModel(string path)
{
    var model=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
    if(model==null)throw new System.InvalidOperationException("Imported character missing.");
    var avatar=Avatar(path);
    var renderers=model.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>(true);
    if(renderers.Length==0)throw new System.InvalidOperationException("Expected a skinned character.");
    int bones=0,vertices=0;
    foreach(var renderer in renderers)
    {
        if(renderer.sharedMesh==null || renderer.rootBone==null || renderer.bones.Length==0 ||
            renderer.sharedMesh.bindposeCount!=renderer.bones.Length)
            throw new System.InvalidOperationException("Skinned mesh bind poses or bones are invalid.");
        foreach(var bone in renderer.bones)
            if(bone==null || !bone.IsChildOf(model.transform))throw new System.InvalidOperationException("Skin references a missing or external bone.");
        foreach(var material in renderer.sharedMaterials)
            if(material==null || material.shader.name!="Universal Render Pipeline/Lit" || !material.shader.isSupported)
                throw new System.InvalidOperationException("Humanoid requires compatible URP Lit materials.");
        bones+=renderer.bones.Length;vertices+=renderer.sharedMesh.vertexCount;
    }
    var preview=UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
    try
    {
        var instance=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(model,preview);
        var animator=instance.GetComponent<UnityEngine.Animator>();
        if(animator==null)animator=instance.AddComponent<UnityEngine.Animator>();
        animator.avatar=avatar;
        var required=new[]{UnityEngine.HumanBodyBones.Hips,UnityEngine.HumanBodyBones.Head,UnityEngine.HumanBodyBones.LeftUpperArm,
          UnityEngine.HumanBodyBones.RightUpperArm,UnityEngine.HumanBodyBones.LeftHand,UnityEngine.HumanBodyBones.RightHand,
          UnityEngine.HumanBodyBones.LeftUpperLeg,UnityEngine.HumanBodyBones.RightUpperLeg,UnityEngine.HumanBodyBones.LeftFoot,UnityEngine.HumanBodyBones.RightFoot};
        var mapped=new System.Collections.Generic.List<string>();
        foreach(var bone in required)
        {
            var transform=animator.GetBoneTransform(bone);
            if(transform==null)throw new System.InvalidOperationException("Missing required humanoid bone: "+bone);
            mapped.Add(bone+":"+transform.name);
        }
        return new {path,avatar=avatar.name,human=avatar.isHuman,valid=avatar.isValid,bones,vertices,mapped};
    }
    finally{UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);}
}
string ImportModel(string input,string name)
{
    var path=Copy(input,name);
    var importer=UnityEditor.AssetImporter.GetAtPath(path) as UnityEditor.ModelImporter;
    if(importer==null)throw new System.InvalidOperationException("Missing model importer.");
    importer.animationType=UnityEditor.ModelImporterAnimationType.Human;
    importer.avatarSetup=UnityEditor.ModelImporterAvatarSetup.CreateFromThisModel;
    importer.optimizeGameObjects=false;
    importer.SaveAndReimport();
    return path;
}
var source=ImportModel(sourceModel,"SourceHumanoid");
var candidate=ImportModel(replacementModel,"ReplacementHumanoid");
var sourceInspection=InspectModel(source);
var replacementInspection=InspectModel(candidate);
var avatar=Avatar(source);
var importedClips=new System.Collections.Generic.Dictionary<string,UnityEngine.AnimationClip>();
var receipts=new System.Collections.Generic.List<object>();
foreach(var token in Newtonsoft.Json.Linq.JObject.Parse(clipPaths))
{
    var name=token.Key;var original=(string)token.Value;
    var path=Copy(original,name);
    var importer=UnityEditor.AssetImporter.GetAtPath(path) as UnityEditor.ModelImporter;
    importer.animationType=UnityEditor.ModelImporterAnimationType.Human;
    importer.avatarSetup=UnityEditor.ModelImporterAvatarSetup.CopyFromOther;
    importer.sourceAvatar=avatar;importer.importAnimation=true;importer.optimizeGameObjects=false;
    var settings=importer.clipAnimations;
    if(settings.Length==0)settings=importer.defaultClipAnimations;
    if(settings.Length!=1)throw new System.InvalidOperationException("Expected a single animation clip in "+original);
    settings[0].name=name;settings[0].loopTime=name!="Jump";
    settings[0].lockRootPositionXZ=true;settings[0].lockRootHeightY=true;settings[0].lockRootRotation=true;
    importer.clipAnimations=settings;importer.SaveAndReimport();
    var clips=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Where(System.Linq.Enumerable.OfType<UnityEngine.AnimationClip>(UnityEditor.AssetDatabase.LoadAllAssetsAtPath(path)),c=>!c.name.StartsWith("__preview__")));
    if(clips.Length!=1 || !clips[0].humanMotion || clips[0].length<=.1f)
        throw new System.InvalidOperationException("Invalid retargetable clip: "+original);
    importedClips.Add(name,clips[0]);
    receipts.Add(new {name,path,original,human=clips[0].humanMotion,length=clips[0].length});
}
var controllerPath=outputFolder+"/SharedHumanoid.controller";
var controller=UnityEditor.Animations.AnimatorController.CreateAnimatorControllerAtPath(controllerPath);
controller.AddParameter("Speed",UnityEngine.AnimatorControllerParameterType.Float);
controller.AddParameter("Grounded",UnityEngine.AnimatorControllerParameterType.Bool);
var machine=controller.layers[0].stateMachine;
var states=new System.Collections.Generic.Dictionary<string,UnityEditor.Animations.AnimatorState>();
foreach(var entry in importedClips)
{
    var state=machine.AddState(entry.Key);state.motion=entry.Value;
    states.Add(entry.Key,state);
    if(entry.Key=="Idle")machine.defaultState=state;
}
void Transition(string from,string to,bool grounded,float minimum,float maximum)
{
    var transition=states[from].AddTransition(states[to]);
    transition.hasExitTime=false;transition.duration=.08f;transition.canTransitionToSelf=false;
    transition.AddCondition(grounded?UnityEditor.Animations.AnimatorConditionMode.If:UnityEditor.Animations.AnimatorConditionMode.IfNot,0,"Grounded");
    if(minimum>=0)transition.AddCondition(UnityEditor.Animations.AnimatorConditionMode.Greater,minimum,"Speed");
    if(maximum>=0)transition.AddCondition(UnityEditor.Animations.AnimatorConditionMode.Less,maximum,"Speed");
}
foreach(var from in states.Keys)
{
    if(from!="Jump")Transition(from,"Jump",false,-1,-1);
    if(from!="Idle")Transition(from,"Idle",true,-1,.5f);
    if(from!="Walk")Transition(from,"Walk",true,.5f,1.5f);
    if(from!="Run")Transition(from,"Run",true,1.5f,-1);
}
UnityEditor.AssetDatabase.SaveAssets();
return new {verified=true,source,candidate,sourceInspection,replacementInspection,controllerPath,clips=receipts};
