var parts=Newtonsoft.Json.Linq.JArray.Parse(System.IO.File.ReadAllText(payloadPath));
var source=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(sourcePath);
if(source==null || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Source prefab unavailable or Editor is playing.");
UnityEngine.Vector3 V3(Newtonsoft.Json.Linq.JToken p)=>new UnityEngine.Vector3((float)p[0],(float)p[1],(float)p[2]);
UnityEngine.Vector2 V2(Newtonsoft.Json.Linq.JToken p)=>new UnityEngine.Vector2((float)p[0],(float)p[1]);
UnityEngine.Vector4 V4(Newtonsoft.Json.Linq.JToken p)=>new UnityEngine.Vector4((float)p[0],(float)p[1],(float)p[2],(float)p[3]);
if(build)
{
    if(UnityEditor.AssetDatabase.LoadMainAssetAtPath(prefabPath)!=null || UnityEditor.AssetDatabase.IsValidFolder(folder))
        throw new System.InvalidOperationException("Variant output already exists.");
    var preview=UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
    try
    {
        var root=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(source,preview);
        UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\','/'),System.IO.Path.GetFileName(folder));
        foreach(var part in parts)
        {
            if (!(bool)part["replace"]) continue;
            string name=(string)part["name"];
            var node=root.transform.Find(name);
            if(node==null) throw new System.InvalidOperationException("Source mesh path changed: "+name);
            var filter=node.GetComponent<UnityEngine.MeshFilter>();
            var mesh=new UnityEngine.Mesh { name=name,indexFormat=UnityEngine.Rendering.IndexFormat.UInt32 };
            mesh.vertices=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["vertices"],V3));
            mesh.normals=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["normals"],V3));
            mesh.triangles=part["indices"].ToObject<int[]>();
            mesh.uv=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["uvs"],V2));
            mesh.tangents=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(part["tangents"],V4));
            mesh.RecalculateBounds();
            UnityEditor.AssetDatabase.CreateAsset(mesh,folder+"/"+name+".asset");
            filter.sharedMesh=mesh;
            UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(filter);
        }
        if(UnityEditor.PrefabUtility.SaveAsPrefabAsset(root,prefabPath)==null)
            throw new System.InvalidOperationException("Variant save failed.");
        UnityEditor.AssetDatabase.SaveAssets();
    }
    catch
    {
        UnityEditor.AssetDatabase.DeleteAsset(prefabPath);
        UnityEditor.AssetDatabase.DeleteAsset(folder);
        throw;
    }
    finally { UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview); }
    return new { saved=true };
}
var variant=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(prefabPath);
if(variant==null || UnityEditor.PrefabUtility.GetPrefabAssetType(variant)!=UnityEditor.PrefabAssetType.Variant ||
   UnityEditor.AssetDatabase.GetAssetPath(UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(variant))!=sourcePath)
    throw new System.InvalidOperationException("Output is not a linked variant of requested source.");
var original=UnityEditor.PrefabUtility.LoadPrefabContents(sourcePath);
var refined=UnityEditor.PrefabUtility.LoadPrefabContents(prefabPath);
try
{
    if(original.GetComponentsInChildren<UnityEngine.Component>(true).Length!=refined.GetComponentsInChildren<UnityEngine.Component>(true).Length ||
        original.GetComponentsInChildren<UnityEngine.Collider>(true).Length!=refined.GetComponentsInChildren<UnityEngine.Collider>(true).Length ||
        original.GetComponentsInChildren<UnityEngine.Rigidbody>(true).Length!=refined.GetComponentsInChildren<UnityEngine.Rigidbody>(true).Length)
        throw new System.InvalidOperationException("Variant component or physics count differs.");
    UnityEngine.Bounds? bounds=null;
    int triangles=0, replaced=0;
    string RelativePath(UnityEngine.Transform node, UnityEngine.Transform parent)
    {
        var names = new System.Collections.Generic.Stack<string>();
        while(node!=null && node!=parent){names.Push(node.name);node=node.parent;}
        return node==parent?string.Join("/",names):null;
    }
    string ReferenceKey(UnityEngine.Object value,UnityEngine.GameObject root)
    {
        if(value==null) return "null";
        var component=value as UnityEngine.Component;
        var obj=component==null?value as UnityEngine.GameObject:component.gameObject;
        if(obj!=null)
        {
            var path=RelativePath(obj.transform,root.transform);
            if(path!=null)
            {
                if(component==null) return "local:"+path+":GameObject";
                int index=System.Array.IndexOf(obj.GetComponents(component.GetType()),component);
                return "local:"+path+":"+component.GetType().FullName+":"+index;
            }
        }
        if(UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(value,out string guid,out long localId))
            return "asset:"+guid+":"+localId;
        throw new System.InvalidOperationException("Cannot verify an external serialized reference "+value.name);
    }
    int verifiedReferences=0;
    foreach(var behavior in original.GetComponentsInChildren<UnityEngine.MonoBehaviour>(true))
    {
        if(behavior==null) throw new System.InvalidOperationException("Missing source script.");
        var path=RelativePath(behavior.transform,original.transform);
        var otherNode=string.IsNullOrEmpty(path)?refined.transform:refined.transform.Find(path);
        var originalComponents=behavior.GetComponents(behavior.GetType());
        int occurrence=System.Array.IndexOf(originalComponents,behavior);
        var otherComponents=otherNode.GetComponents(behavior.GetType());
        if(occurrence<0 || occurrence>=otherComponents.Length)
            throw new System.InvalidOperationException("Variant script not preserved.");
        using var sourceSerialized=new UnityEditor.SerializedObject(behavior);
        using var variantSerialized=new UnityEditor.SerializedObject(otherComponents[occurrence]);
        var iterator=sourceSerialized.GetIterator();
        while(iterator.NextVisible(true))
        {
            if(iterator.propertyType!=UnityEditor.SerializedPropertyType.ObjectReference || iterator.propertyPath=="m_Script") continue;
            var counterpart=variantSerialized.FindProperty(iterator.propertyPath);
            if(counterpart==null || ReferenceKey(iterator.objectReferenceValue,original)!=ReferenceKey(counterpart.objectReferenceValue,refined))
                throw new System.InvalidOperationException("Serialized reference changed: "+path+"/"+iterator.propertyPath);
            if(iterator.objectReferenceValue!=null) verifiedReferences++;
        }
    }

    var originalBox=original.GetComponent<UnityEngine.BoxCollider>();
    var refinedBox=refined.GetComponent<UnityEngine.BoxCollider>();
    var originalBody=original.GetComponent<UnityEngine.Rigidbody>();
    var refinedBody=refined.GetComponent<UnityEngine.Rigidbody>();
    if(originalBox!=null && (refinedBox==null || originalBox.center!=refinedBox.center || originalBox.size!=refinedBox.size ||
        originalBox.isTrigger!=refinedBox.isTrigger || originalBox.sharedMaterial!=refinedBox.sharedMaterial))
        throw new System.InvalidOperationException("Inherited BoxCollider settings changed.");
    if(originalBody!=null && (refinedBody==null || originalBody.mass!=refinedBody.mass || originalBody.useGravity!=refinedBody.useGravity ||
        originalBody.constraints!=refinedBody.constraints || originalBody.isKinematic!=refinedBody.isKinematic))
        throw new System.InvalidOperationException("Inherited Rigidbody settings changed.");
    foreach(var part in parts)
    {
        string name=(string)part["name"];
        var before=original.transform.Find(name);
        var after=refined.transform.Find(name);
        var mesh=after.GetComponent<UnityEngine.MeshFilter>().sharedMesh;
        var renderer=after.GetComponent<UnityEngine.MeshRenderer>();
        var beforeRenderer=before.GetComponent<UnityEngine.MeshRenderer>();
        if(before.localPosition!=after.localPosition || before.localScale!=after.localScale || before.localRotation!=after.localRotation ||
            renderer.sharedMaterial!=beforeRenderer.sharedMaterial ||
            ((bool)part["replace"] ? UnityEditor.AssetDatabase.GetAssetPath(mesh)!=folder+"/"+name+".asset" : mesh!=before.GetComponent<UnityEngine.MeshFilter>().sharedMesh) ||
            !System.Linq.Enumerable.SequenceEqual(mesh.triangles,part["indices"].ToObject<int[]>()))
            throw new System.InvalidOperationException("Variant transform, inherited material or mesh differs: "+name);
        var vertices=mesh.vertices;
        var normals=mesh.normals;
        if(vertices.Length!=((Newtonsoft.Json.Linq.JArray)part["vertices"]).Count || normals.Length!=vertices.Length)
            throw new System.InvalidOperationException("Variant mesh vertex count differs.");
        for(int i=0;i<vertices.Length;i++)
            if((vertices[i]-V3(part["vertices"][i])).sqrMagnitude>1e-10f || (normals[i]-V3(part["normals"][i])).sqrMagnitude>1e-10f)
                throw new System.InvalidOperationException("Variant mesh data differs.");
        if((bool)part["replace"]) replaced++;
        triangles+=mesh.triangles.Length/3;
        var total=bounds??renderer.bounds;total.Encapsulate(renderer.bounds);bounds=total;
    }
    if(UnityEngine.Mathf.Abs(bounds.Value.min.y)>.001f)
        throw new System.InvalidOperationException("Variant ground pivot changed.");
    var size=bounds.Value.size;
    return new { verified=true, variant=true, dimensions=new[]{size.x,size.y,size.z}, triangles,
        colliders=refined.GetComponentsInChildren<UnityEngine.Collider>(true).Length,
        rigidbodies=refined.GetComponentsInChildren<UnityEngine.Rigidbody>(true).Length, inheritedMaterials=true,replacedMeshes=replaced,physicsSettingsPreserved=true, verifiedReferences };
}
finally
{
    UnityEditor.PrefabUtility.UnloadPrefabContents(refined);
    UnityEditor.PrefabUtility.UnloadPrefabContents(original);
}
