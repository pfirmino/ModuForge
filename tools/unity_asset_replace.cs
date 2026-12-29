if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode || UnityEditor.EditorApplication.isCompiling)
    throw new System.InvalidOperationException("Ready Edit Mode required.");
var source = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(sourcePath);
var replacement = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(replacementPath);
if (source == null || replacement == null || source == replacement)
    throw new System.InvalidOperationException("Choose distinct existing model and source assets.");
var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
try
{
    var root = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(source, preview);
    var model = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(replacement, preview);
    model.transform.SetPositionAndRotation(UnityEngine.Vector3.zero, UnityEngine.Quaternion.identity);
    var originals = root.GetComponentsInChildren<UnityEngine.MeshRenderer>(true);
    var incoming = model.GetComponentsInChildren<UnityEngine.MeshRenderer>(true);
    if (originals.Length == 0 || incoming.Length == 0 ||
        root.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>(true).Length != 0 ||
        model.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>(true).Length != 0 ||
        root.GetComponentsInChildren<UnityEngine.Animator>(true).Length != 0 ||
        root.GetComponentsInChildren<UnityEngine.Animation>(true).Length != 0)
        throw new System.InvalidOperationException("Static mesh replacement requires unanimated mesh renderers; rig mapping requires a separate compatible operation.");
    UnityEngine.Bounds Bounds(UnityEngine.MeshRenderer[] renderers)
    {
        var bounds = renderers[0].bounds;
        foreach (var renderer in renderers) bounds.Encapsulate(renderer.bounds);
        return bounds;
    }
    var before = Bounds(originals);
    var candidate = Bounds(incoming);
    if (candidate.size.x <= .0001f || candidate.size.y <= .0001f || candidate.size.z <= .0001f)
        throw new System.InvalidOperationException("Replacement needs nondegenerate 3D bounds.");
    var components = new System.Collections.Generic.List<UnityEngine.Component>();
    var snapshots = new System.Collections.Generic.List<string>();
    foreach (var component in root.GetComponentsInChildren<UnityEngine.Component>(true))
    {
        if (component == null) throw new System.InvalidOperationException("Missing source component.");
        if (component is UnityEngine.Renderer || component is UnityEngine.MeshFilter) continue;
        components.Add(component);
        snapshots.Add(UnityEditor.EditorJsonUtility.ToJson(component));
    }
    var holder = new UnityEngine.GameObject("Replacement Visual");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(holder, preview);
    holder.transform.SetParent(root.transform, false);
    // Copy only visual components, preserving the original physics and gameplay hierarchy.
    // Transform hierarchy is cloned without components to retain nested scale and orientation.
    var mapped = new System.Collections.Generic.Dictionary<UnityEngine.Transform,UnityEngine.Transform>();
    UnityEngine.Transform CopyTransform(UnityEngine.Transform sourceTransform)
    {
        if (mapped.TryGetValue(sourceTransform,out var existing)) return existing;
        var child = new UnityEngine.GameObject(sourceTransform.name);
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(child, preview);
        var transform = child.transform;
        transform.SetParent(sourceTransform == model.transform ? holder.transform : CopyTransform(sourceTransform.parent),false);
        transform.localPosition = sourceTransform.localPosition;
        transform.localRotation = sourceTransform.localRotation;
        transform.localScale = sourceTransform.localScale;
        mapped.Add(sourceTransform,transform);
        return transform;
    }
    var newRenderers=new System.Collections.Generic.List<UnityEngine.MeshRenderer>();
    var converted=new System.Collections.Generic.Dictionary<UnityEngine.Material,UnityEngine.Material>();
    var materialFolder=System.IO.Path.ChangeExtension(outputPath,null)+"-Materials";
    UnityEngine.Material Surface(UnityEngine.Material material)
    {
        if(material==null || !material.shader.isSupported)throw new System.InvalidOperationException("Unsupported replacement material.");
        if(!RequiresUrpLit(originals[0]) || material.shader.name=="Universal Render Pipeline/Lit")return material;
        if(converted.TryGetValue(material,out var existing))return existing;
        if(converted.Count==0)
        {
            if(UnityEditor.AssetDatabase.IsValidFolder(materialFolder))throw new System.InvalidOperationException("Material output already exists.");
            UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(materialFolder).Replace('\\','/'),System.IO.Path.GetFileName(materialFolder));
        }
        var clone=ConvertGltfSurface(material,materialFolder,converted.Count);
        converted.Add(material,clone);
        return clone;
    }
    foreach (var renderer in incoming)
    {
        var filter=renderer.GetComponent<UnityEngine.MeshFilter>();
        if (!renderer.enabled || !renderer.gameObject.activeInHierarchy) continue;
        if (filter==null || filter.sharedMesh==null || renderer.sharedMaterials.Length != filter.sharedMesh.subMeshCount)
            throw new System.InvalidOperationException("Replacement mesh/material slot mismatch.");
        var child=CopyTransform(renderer.transform).gameObject;
        child.AddComponent<UnityEngine.MeshFilter>().sharedMesh=filter.sharedMesh;
        var copy=child.AddComponent<UnityEngine.MeshRenderer>();
        copy.sharedMaterials=System.Array.ConvertAll(renderer.sharedMaterials,Surface);
        copy.shadowCastingMode=renderer.shadowCastingMode;
        copy.receiveShadows=renderer.receiveShadows;
        newRenderers.Add(copy);
    }
    if(newRenderers.Count==0)throw new System.InvalidOperationException("No visible replacement meshes.");
    var unscaled=Bounds(newRenderers.ToArray());
    // Match the predominant horizontal axis before uniform fitting.
    int yaw=0;
    if(orientationYaw>=0)
    {
        yaw=orientationYaw;
        holder.transform.localRotation=UnityEngine.Quaternion.Euler(0,yaw,0);
        unscaled=Bounds(newRenderers.ToArray());
    }
    else if(preserveProportions && (before.size.x>before.size.z)!=(unscaled.size.x>unscaled.size.z))
    {
        holder.transform.localRotation=UnityEngine.Quaternion.Euler(0,90,0);
        yaw=90;
        unscaled=Bounds(newRenderers.ToArray());
    }
    var factor=new UnityEngine.Vector3(before.size.x/unscaled.size.x,before.size.y/unscaled.size.y,before.size.z/unscaled.size.z);
    if(preserveProportions) factor=UnityEngine.Vector3.one*UnityEngine.Mathf.Min(factor.x,factor.y,factor.z);
    holder.transform.localScale=factor;
    var fitted=Bounds(newRenderers.ToArray());
    var offset=before.center-fitted.center;
    if(preserveProportions) offset.y=before.min.y-fitted.min.y;
    holder.transform.position+=offset;
    fitted=Bounds(newRenderers.ToArray());
    bool fits=preserveProportions ?
        fitted.size.x<=before.size.x+.005f && fitted.size.y<=before.size.y+.005f && fitted.size.z<=before.size.z+.005f &&
        UnityEngine.Mathf.Abs(fitted.min.y-before.min.y)<.005f &&
        UnityEngine.Mathf.Abs(fitted.center.x-before.center.x)<.005f && UnityEngine.Mathf.Abs(fitted.center.z-before.center.z)<.005f :
        UnityEngine.Vector3.Distance(before.size,fitted.size)<=.005f && UnityEngine.Vector3.Distance(before.center,fitted.center)<=.005f;
    if(!fits)
        throw new System.InvalidOperationException("Replacement did not match source bounds.");
    foreach(var renderer in originals) renderer.enabled=false;
    // Transform serialization includes child relationships indirectly; verify all nonvisual component values.
    for(int i=0;i<components.Count;i++)
        if(!(components[i] is UnityEngine.Transform) && snapshots[i]!=UnityEditor.EditorJsonUtility.ToJson(components[i]))
            throw new System.InvalidOperationException("Existing gameplay component changed.");
    if(UnityEditor.AssetDatabase.LoadMainAssetAtPath(outputPath)!=null)
        throw new System.InvalidOperationException("Choose a new variant output.");
    var saved=UnityEditor.PrefabUtility.SaveAsPrefabAsset(root,outputPath);
    if(saved==null)throw new System.InvalidOperationException("Variant save failed.");
    return new {verified=true,source=sourcePath,replacement=replacementPath,variant=outputPath,
        uniformFit=preserveProportions,yaw,convertedMaterials=converted.Count,scaleFactor=new[]{factor.x,factor.y,factor.z},inputSize=new[]{unscaled.size.x,unscaled.size.y,unscaled.size.z},originalRenderers=originals.Length,replacementRenderers=newRenderers.Count,preservedComponents=components.Count,
        sourceSize=new[]{before.size.x,before.size.y,before.size.z},replacementSize=new[]{fitted.size.x,fitted.size.y,fitted.size.z},sourceCenter=new[]{before.center.x,before.center.y,before.center.z},replacementCenter=new[]{fitted.center.x,fitted.center.y,fitted.center.z}};
}
finally { UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview); }
