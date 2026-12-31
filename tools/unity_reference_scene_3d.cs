var plan = Newtonsoft.Json.Linq.JObject.Parse(planJson);
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode || System.IO.File.Exists(scenePath))
    throw new System.InvalidOperationException("Use a new scene path outside Play Mode.");
var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
    UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,UnityEditor.SceneManagement.NewSceneMode.Additive);
var preview = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
var previous = UnityEngine.RenderTexture.active;
UnityEngine.RenderTexture buffer = null;
UnityEngine.Texture2D image = null;
try
{
    int width = (int)plan["width"], height = (int)plan["height"];
    var estimated = plan["camera"];
    var cameraObject = new UnityEngine.GameObject("Reference Camera");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cameraObject,scene);
    var camera = cameraObject.AddComponent<UnityEngine.Camera>();
    camera.fieldOfView = (float)estimated["fov"];
    camera.aspect = (float)width / height;
    camera.transform.rotation = UnityEngine.Quaternion.Euler((float)estimated["elevation"],(float)estimated["yaw"],0);
    camera.transform.position = -camera.transform.forward * 10 + UnityEngine.Vector3.up;
    camera.clearFlags = UnityEngine.CameraClearFlags.SolidColor;
    if (!UnityEngine.ColorUtility.TryParseHtmlString(backgroundColor,out var color))
        throw new System.InvalidOperationException("Invalid background color.");
    camera.backgroundColor = color;
    cameraObject.tag = "MainCamera";
    var lightObject = new UnityEngine.GameObject("Reference Key Light");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lightObject,scene);
    var light = lightObject.AddComponent<UnityEngine.Light>();
    light.type = UnityEngine.LightType.Directional;
    light.intensity = 1.15f;
    light.shadows = UnityEngine.LightShadows.Soft;
    lightObject.transform.rotation = UnityEngine.Quaternion.Euler((float)estimated["light_elevation"],(float)estimated["light_yaw"],0);

    var projected = new System.Collections.Generic.Dictionary<string,object>();
    UnityEngine.Bounds BoundsOf(UnityEngine.GameObject root)
    {
        var renderers=root.GetComponentsInChildren<UnityEngine.MeshRenderer>();
        if (renderers.Length==0) throw new System.InvalidOperationException("Missing mesh renderer.");
        var bounds=renderers[0].bounds;
        foreach(var renderer in renderers) bounds.Encapsulate(renderer.bounds);
        return bounds;
    }
    UnityEngine.Vector4 Projection(UnityEngine.GameObject root)
    {
        var rect=new UnityEngine.Vector4(float.PositiveInfinity,float.PositiveInfinity,float.NegativeInfinity,float.NegativeInfinity);
        foreach(var filter in root.GetComponentsInChildren<UnityEngine.MeshFilter>())
        {
            if(filter.sharedMesh==null) throw new System.InvalidOperationException("Missing mesh.");
            foreach(var vertex in filter.sharedMesh.vertices)
            {
                var p=camera.WorldToViewportPoint(filter.transform.TransformPoint(vertex));
                if(p.z<=0) throw new System.InvalidOperationException("Mesh behind camera.");
                rect.x=UnityEngine.Mathf.Min(rect.x,p.x);rect.y=UnityEngine.Mathf.Min(rect.y,p.y);
                rect.z=UnityEngine.Mathf.Max(rect.z,p.x);rect.w=UnityEngine.Mathf.Max(rect.w,p.y);
            }
        }
        return rect;
    }
    UnityEngine.Vector3 Ground(float x,float y)
    {
        var ray=camera.ViewportPointToRay(new UnityEngine.Vector3(x,y,0));
        var plane=new UnityEngine.Plane(UnityEngine.Vector3.up,UnityEngine.Vector3.zero);
        if(!plane.Raycast(ray,out var distance) || distance>100)
            throw new System.InvalidOperationException("Reference target does not intersect estimated ground plane.");
        return ray.GetPoint(distance);
    }
    foreach(var item in plan["objects"])
    {
        var prefab=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>((string)item["path"]);
        if(prefab==null) throw new System.InvalidOperationException("Missing prefab.");
        var instance=(UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab,scene);
        instance.name=(string)item["id"];
        foreach(var renderer in instance.GetComponentsInChildren<UnityEngine.MeshRenderer>())
            if(renderer.sharedMaterial==null || renderer.sharedMaterial.shader.name!="Universal Render Pipeline/Lit" || !renderer.sharedMaterial.shader.isSupported)
                throw new System.InvalidOperationException("Invalid URP Lit surface.");
        var target=new UnityEngine.Vector4((float)item["bounds"][0],(float)item["bounds"][1],(float)item["bounds"][2],(float)item["bounds"][3]);
        bool support=(bool)item["support"];
        if(support)
        {
            // Fit the footprint to the projected supporting surface on the ground.
            var nearLeft=Ground(target.x,target.y);
            var nearRight=Ground(target.z,target.y);
            var farLeft=Ground(target.x,target.w);
            var farRight=Ground(target.z,target.w);
            var points=new[]{nearLeft,nearRight,farLeft,farRight};
            if(item["far_edge"]!=null)
            {
                var left=Ground((float)item["far_edge"][0],(float)item["far_edge"][2]);
                var right=Ground((float)item["far_edge"][1],(float)item["far_edge"][2]);
                farLeft=left;farRight=right;
                // A rectangular platform retains the far edge width in world
                // space; a clipped near edge is not a width measurement.
                nearLeft=new UnityEngine.Vector3(left.x,0,nearLeft.z);
                nearRight=new UnityEngine.Vector3(right.x,0,nearRight.z);
                points=new[]{nearLeft,nearRight,farLeft,farRight};
            }
            var min=points[0];var max=points[0];
            foreach(var point in points){min=UnityEngine.Vector3.Min(min,point);max=UnityEngine.Vector3.Max(max,point);}
            var bounds=BoundsOf(instance);
            instance.transform.localScale=new UnityEngine.Vector3((max.x-min.x)/bounds.size.x,1,(max.z-min.z)/bounds.size.z);
            bounds=BoundsOf(instance);
            instance.transform.position += new UnityEngine.Vector3((min.x+max.x)/2,-bounds.extents.y,(min.z+max.z)/2)-bounds.center;
        }
        else
        {
            instance.transform.position=Ground((target.x+target.z)/2,target.y);
            // Fit apparent silhouette while retaining the prefab's intrinsic proportions.
            for(int attempt=0;attempt<8;attempt++)
            {
                var rect=Projection(instance);
                var observedHeight=rect.w-rect.y;
                if(observedHeight<=0) throw new System.InvalidOperationException("Invalid projected silhouette.");
                var scale=UnityEngine.Mathf.Clamp((target.w-target.y)/observedHeight,.5f,2);
                instance.transform.localScale*=scale;
                var bound=BoundsOf(instance);
                instance.transform.position-=UnityEngine.Vector3.up*bound.min.y;
                rect=Projection(instance);
                var current=Ground((rect.x+rect.z)/2,rect.y);
                var desired=Ground((target.x+target.z)/2,target.y);
                instance.transform.position+=desired-current;
            }
        }
        var final=Projection(instance);
        projected.Add(instance.name,new[]{UnityEngine.Mathf.Clamp01(final.x),UnityEngine.Mathf.Clamp01(final.y),UnityEngine.Mathf.Clamp01(final.z),UnityEngine.Mathf.Clamp01(final.w)});
    }
    foreach(var root in scene.GetRootGameObjects())
    {
        var copy=UnityEngine.Object.Instantiate(root);
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(copy,preview);
        if(root==cameraObject) camera=copy.GetComponent<UnityEngine.Camera>();
    }
    camera.scene=preview;
    buffer=UnityEngine.RenderTexture.GetTemporary(width,height,24);
    camera.targetTexture=buffer;
    var request=new UnityEngine.Rendering.RenderPipeline.StandardRequest{destination=buffer};
    if(!UnityEngine.Rendering.RenderPipeline.SupportsRenderRequest(camera,request))
        throw new System.InvalidOperationException("URP camera capture unsupported.");
    UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(camera,request);
    UnityEngine.RenderTexture.active=buffer;
    image=new UnityEngine.Texture2D(width,height);
    image.ReadPixels(new UnityEngine.Rect(0,0,width,height),0,0);
    System.IO.File.WriteAllBytes(renderPath,UnityEngine.ImageConversion.EncodeToPNG(image));
    camera.targetTexture=null;
    if(!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene,scenePath))
        throw new System.InvalidOperationException("Could not save scene.");
    return new {verified=true,scene=scenePath,rootCount=scene.rootCount,projected};
}
finally
{
    UnityEngine.RenderTexture.active=previous;
    if(buffer!=null) UnityEngine.RenderTexture.ReleaseTemporary(buffer);
    if(image!=null) UnityEngine.Object.DestroyImmediate(image);
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);
    UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);
}
