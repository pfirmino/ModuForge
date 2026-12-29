var original=UnityEditor.PrefabUtility.LoadPrefabContents(sourcePath);
var root=UnityEditor.PrefabUtility.LoadPrefabContents(outputPath);
try
{
    var holder=root.transform.Find("Replacement Visual");
    if(holder==null)throw new System.InvalidOperationException("Replacement hierarchy missing.");
    UnityEngine.Bounds Bounds(UnityEngine.MeshRenderer[] renderers)
    {
        var bounds=renderers[0].bounds;
        foreach(var renderer in renderers)bounds.Encapsulate(renderer.bounds);
        return bounds;
    }
    var target=Bounds(original.GetComponentsInChildren<UnityEngine.MeshRenderer>());
    var renderers=holder.GetComponentsInChildren<UnityEngine.MeshRenderer>();
    holder.localScale=UnityEngine.Vector3.one;
    holder.localRotation=UnityEngine.Quaternion.Euler(0,correctionYaw,0)*holder.localRotation;
    var unscaled=Bounds(renderers);
    var ratios=new UnityEngine.Vector3(target.size.x/unscaled.size.x,target.size.y/unscaled.size.y,target.size.z/unscaled.size.z);
    float factor=UnityEngine.Mathf.Min(ratios.x,ratios.y,ratios.z);
    holder.localScale=UnityEngine.Vector3.one*factor;
    var fitted=Bounds(renderers);
    var offset=target.center-fitted.center;
    offset.y=target.min.y-fitted.min.y;
    holder.position+=offset;
    fitted=Bounds(renderers);
    if(fitted.size.x>target.size.x+.005f || fitted.size.y>target.size.y+.005f || fitted.size.z>target.size.z+.005f ||
        UnityEngine.Mathf.Abs(fitted.min.y-target.min.y)>.005f)
        throw new System.InvalidOperationException("Corrected visual does not fit original bounds.");
    if(UnityEditor.PrefabUtility.SaveAsPrefabAsset(root,outputPath)==null)
        throw new System.InvalidOperationException("Correction save failed.");
    return new {verified=true,yaw=correctionYaw,uniformScale=factor,finalSize=new[]{fitted.size.x,fitted.size.y,fitted.size.z}};
}
finally
{
    UnityEditor.PrefabUtility.UnloadPrefabContents(root);
    UnityEditor.PrefabUtility.UnloadPrefabContents(original);
}
