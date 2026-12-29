var root=UnityEditor.PrefabUtility.LoadPrefabContents(outputPath);
try
{
    var original=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(sourcePath);
    var replacement=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(replacementPath);
    var saved=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(outputPath);
    bool linked=UnityEditor.PrefabUtility.GetPrefabAssetType(saved)==UnityEditor.PrefabAssetType.Variant &&
        UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(saved)==original;
    var holder=root.transform.Find("Replacement Visual");
    if(holder==null)throw new System.InvalidOperationException("Saved replacement hierarchy missing.");
    var expected=new System.Collections.Generic.HashSet<UnityEngine.Mesh>();
    foreach(var filter in replacement.GetComponentsInChildren<UnityEngine.MeshFilter>(true))
        if(filter.sharedMesh!=null)expected.Add(filter.sharedMesh);
    var visible=holder.GetComponentsInChildren<UnityEngine.MeshFilter>(true);
    bool meshes=visible.Length>0;
    foreach(var filter in visible)meshes &= expected.Contains(filter.sharedMesh) && filter.GetComponent<UnityEngine.MeshRenderer>().enabled;
    bool materials=true;
    int textures=0;
    foreach(var filter in visible)
        foreach(var material in filter.GetComponent<UnityEngine.MeshRenderer>().sharedMaterials)
        {
            materials &= material!=null && material.shader.isSupported && (!RequiresUrpLit(filter.GetComponent<UnityEngine.MeshRenderer>()) || material.shader.name=="Universal Render Pipeline/Lit");
            foreach(var property in new[]{"_BaseMap","_BumpMap","_MetallicGlossMap"})
                if(material!=null && material.HasProperty(property) && material.GetTexture(property)!=null)textures++;
        }
    bool originalsHidden=true;
    foreach(var renderer in root.GetComponentsInChildren<UnityEngine.MeshRenderer>(true))
        if(!renderer.transform.IsChildOf(holder))originalsHidden &= !renderer.enabled;
    bool rootTransformPreserved = root.transform.localPosition == original.transform.localPosition &&
        root.transform.localRotation == original.transform.localRotation && root.transform.localScale == original.transform.localScale;
    bool allGameplayInherited=true;
    int count=0;
    foreach(var component in root.GetComponentsInChildren<UnityEngine.Component>(true))
    {
        if(component==null){allGameplayInherited=false;continue;}
        if(component.transform.IsChildOf(holder) || component is UnityEngine.MeshFilter || component is UnityEngine.Renderer || component is UnityEngine.Transform) continue;
        count++;
        var inherited=UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(component);
        allGameplayInherited &= inherited!=null;
    }
    return new {verified=linked && meshes && originalsHidden && allGameplayInherited && rootTransformPreserved && materials,materials,textures,linked,meshes,originalsHidden,allGameplayInherited,rootTransformPreserved,gameplayComponents=count,visibleMeshes=visible.Length};
}
finally{UnityEditor.PrefabUtility.UnloadPrefabContents(root);}
