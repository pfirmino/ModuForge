// Scoped sprite-sheet and texture-map replacement; existing scene/prefab objects remain intact.
var previous=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene=default(UnityEngine.SceneManagement.Scene);
UnityEngine.GameObject prefabRoot=null;
bool opened=false;
try
{
    if(scope=="instance")
    {
        var path=verifyOnly?outputPath:sourceScene;
        if(!verifyOnly)
        {
            if(UnityEditor.AssetDatabase.LoadMainAssetAtPath(outputPath)!=null)throw new System.InvalidOperationException("Output scene occupied.");
            if(!UnityEditor.AssetDatabase.CopyAsset(sourceScene,outputPath))throw new System.InvalidOperationException("Scene copy failed.");
            path=outputPath;
        }
        scene=UnityEngine.SceneManagement.SceneManager.GetSceneByPath(path);
        if(!scene.isLoaded){scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path,UnityEditor.SceneManagement.OpenSceneMode.Additive);opened=true;}
    }
    else prefabRoot=UnityEditor.PrefabUtility.LoadPrefabContents(prefabPath);
    var roots=scope=="instance"?scene.GetRootGameObjects():new[]{prefabRoot};
    var targets=System.Array.FindAll(roots,r=>r.name==targetName);
    if(targets.Length!=1)throw new System.InvalidOperationException("Expected one exact target root.");
    var target=targets[0];
    var renderer=operation=="sprite"?(UnityEngine.Renderer)target.GetComponent<UnityEngine.SpriteRenderer>():target.GetComponentInChildren<UnityEngine.MeshRenderer>();
    if(renderer==null)throw new System.InvalidOperationException("Expected compatible target renderer.");
    var animation=target.GetComponent<UnityEngine.Animation>();
    var animator=target.GetComponent<UnityEngine.Animator>();
    string Ref(UnityEngine.Object obj)=>obj==null?"":UnityEditor.AssetDatabase.GetAssetPath(obj)+"#"+obj.name;
    object State(UnityEngine.GameObject item)
    {
        var sprite=item.GetComponent<UnityEngine.SpriteRenderer>();
        var mesh=item.GetComponent<UnityEngine.MeshRenderer>();
        var anim=item.GetComponent<UnityEngine.Animation>();
        var animatorState=item.GetComponent<UnityEngine.Animator>();
        var clip=anim!=null?anim.clip:null;
        var rb2=item.GetComponent<UnityEngine.Rigidbody2D>();
        var rb3=item.GetComponent<UnityEngine.Rigidbody>();
        var maps=new System.Collections.Generic.Dictionary<string,string>();
        var material=mesh==null?null:mesh.sharedMaterial;
        if(material!=null)
            foreach(var property in new[]{"_BaseMap","_BumpMap","_MetallicGlossMap","_OcclusionMap","_EmissionMap"})
                if(material.HasProperty(property))maps[property]=Ref(material.GetTexture(property));
        var scalars=new System.Collections.Generic.Dictionary<string,float>();
        if(material!=null)
            foreach(var property in new[]{"_Metallic","_Smoothness","_BumpScale","_OcclusionStrength","_Cull"})
                if(material.HasProperty(property))scalars[property]=material.GetFloat(property);
        var visual=item.transform.Find("Replacement Visual");
        var meshVisual=visual==null?new string[0]:System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(visual.GetComponentsInChildren<UnityEngine.MeshFilter>(true),f=>Ref(f.sharedMesh)));
        var box=item.GetComponent<UnityEngine.BoxCollider2D>();
        var box3=item.GetComponent<UnityEngine.BoxCollider>();
        return new {name=item.name,prefab=UnityEditor.PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(item),
            position=new[]{item.transform.localPosition.x,item.transform.localPosition.y,item.transform.localPosition.z},
            rotation=new[]{item.transform.localRotation.x,item.transform.localRotation.y,item.transform.localRotation.z,item.transform.localRotation.w},
            scale=new[]{item.transform.localScale.x,item.transform.localScale.y,item.transform.localScale.z},
            components=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(item.GetComponents<UnityEngine.Component>(),c=>c==null?"missing":c.GetType().FullName)),
            sprite=sprite==null?"":Ref(sprite.sprite),sorting=sprite==null?0:sprite.sortingOrder,
            pixelsPerUnit=sprite==null||sprite.sprite==null?0:sprite.sprite.pixelsPerUnit,
            pivot=sprite==null||sprite.sprite==null?new float[0]:new[]{sprite.sprite.pivot.x/sprite.sprite.rect.width,sprite.sprite.pivot.y/sprite.sprite.rect.height},
            meshVisual,material=mesh==null?"":Ref(mesh.sharedMaterial),shader=material==null?"":material.shader.name,maps,scalars,texture=mesh==null||mesh.sharedMaterial==null||!mesh.sharedMaterial.HasProperty(textureProperty)?"":Ref(mesh.sharedMaterial.GetTexture(textureProperty)),
            uv=mesh==null||mesh.sharedMaterial==null||!mesh.sharedMaterial.HasProperty(textureProperty)?new float[0]:new[]{mesh.sharedMaterial.GetTextureScale(textureProperty).x,mesh.sharedMaterial.GetTextureScale(textureProperty).y,mesh.sharedMaterial.GetTextureOffset(textureProperty).x,mesh.sharedMaterial.GetTextureOffset(textureProperty).y},
            clip=Ref(clip),animatorController=animatorState==null?"":Ref(animatorState.runtimeAnimatorController),collider2D=box==null?new float[0]:new[]{box.size.x,box.size.y,box.offset.x,box.offset.y},
            collider3D=box3==null?new float[0]:new[]{box3.size.x,box3.size.y,box3.size.z,box3.center.x,box3.center.y,box3.center.z},
            rigidbody2D=rb2!=null?rb2.bodyType.ToString():null,kinematic=rb3!=null?(bool?)rb3.isKinematic:null};
    }
    var before=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(roots,State));
    string clipPath="";
    if(!verifyOnly)
    {
        if(operation=="sprite")
        {
            var candidates=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.OfType<UnityEngine.Sprite>(UnityEditor.AssetDatabase.LoadAllAssetsAtPath(replacementPath)));
            if(candidates.Length==0)throw new System.InvalidOperationException("Replacement asset has no imported sprite frames.");
            var sprite=(UnityEngine.SpriteRenderer)renderer;
            UnityEngine.Sprite Map(UnityEngine.Sprite original)
            {
                if(original==null)throw new System.InvalidOperationException("Null original sprite frame.");
                var matches=System.Array.FindAll(candidates,s=>s.name==original.name);
                if(matches.Length==0)matches=System.Array.FindAll(candidates,s=>s.rect==original.rect);
                var wanted=matches.Length==1?matches[0]:candidates.Length==1?candidates[0]:null;
                if(wanted==null || UnityEngine.Mathf.Abs(wanted.pixelsPerUnit-original.pixelsPerUnit)>.001f ||
                    UnityEngine.Vector2.Distance(wanted.rect.size/original.pixelsPerUnit,original.rect.size/original.pixelsPerUnit)>.001f ||
                    UnityEngine.Vector2.Distance(new UnityEngine.Vector2(wanted.pivot.x/wanted.rect.width,wanted.pivot.y/wanted.rect.height),new UnityEngine.Vector2(original.pivot.x/original.rect.width,original.pivot.y/original.rect.height))>.001f ||
                    wanted.border!=original.border)
                    throw new System.InvalidOperationException("Sprite frame mapping, size, pivot, PPU or border is incompatible.");
                return wanted;
            }
            var newSprite=Map(sprite.sprite);
            if(animator!=null)
            {
                if(animator.runtimeAnimatorController==null || animator.avatar!=null)
                    throw new System.InvalidOperationException("Only unrigged sprite animation controllers are supported.");
                var controller=new UnityEngine.AnimatorOverrideController(animator.runtimeAnimatorController);
                var overrides=new System.Collections.Generic.List<System.Collections.Generic.KeyValuePair<UnityEngine.AnimationClip,UnityEngine.AnimationClip>>();
                controller.GetOverrides(overrides);
                var mappedClips=new System.Collections.Generic.List<System.Collections.Generic.KeyValuePair<UnityEngine.AnimationClip,UnityEngine.AnimationClip>>();
                UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(outputFolder).Replace('\\','/'),System.IO.Path.GetFileName(outputFolder));
                int index=0;
                foreach(var pair in overrides)
                {
                    var original=pair.Value!=null?pair.Value:pair.Key;
                    var bindings=UnityEditor.AnimationUtility.GetObjectReferenceCurveBindings(original);
                    var relevant=System.Array.FindAll(bindings,b=>b.type==typeof(UnityEngine.SpriteRenderer)&&b.propertyName=="m_Sprite"&&b.path=="");
                    if(relevant.Length==0){mappedClips.Add(pair);continue;}
                    var clone=UnityEngine.Object.Instantiate(original);
                    foreach(var binding in relevant)
                    {
                        var keys=UnityEditor.AnimationUtility.GetObjectReferenceCurve(clone,binding);
                        for(int k=0;k<keys.Length;k++)keys[k].value=Map(keys[k].value as UnityEngine.Sprite);
                        UnityEditor.AnimationUtility.SetObjectReferenceCurve(clone,binding,keys);
                    }
                    UnityEditor.AssetDatabase.CreateAsset(clone,outputFolder+"/Replacement-"+index++ +".anim");
                    mappedClips.Add(new System.Collections.Generic.KeyValuePair<UnityEngine.AnimationClip,UnityEngine.AnimationClip>(pair.Key,clone));
                }
                if(index==0)throw new System.InvalidOperationException("No sprite frame curves were found on the target.");
                controller.ApplyOverrides(mappedClips);
                UnityEditor.AssetDatabase.CreateAsset(controller,outputFolder+"/Replacement.overrideController");
                animator.runtimeAnimatorController=controller;
                UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(animator);
            }
            if(animation!=null)
            {
                if(animation.clip==null || animation.GetClipCount()!=1)throw new System.InvalidOperationException("Expected one compatible legacy animation clip.");
                var clone=UnityEngine.Object.Instantiate(animation.clip);
                clone.name=animation.clip.name;
                foreach(var binding in UnityEditor.AnimationUtility.GetObjectReferenceCurveBindings(clone))
                {
                    if(binding.type!=typeof(UnityEngine.SpriteRenderer) || binding.propertyName!="m_Sprite" || binding.path!="")
                        continue;
                    var keys=UnityEditor.AnimationUtility.GetObjectReferenceCurve(clone,binding);
                    for(int i=0;i<keys.Length;i++)keys[i].value=Map(keys[i].value as UnityEngine.Sprite);
                    UnityEditor.AnimationUtility.SetObjectReferenceCurve(clone,binding,keys);
                }
                clipPath=outputFolder+"/Replacement.anim";
                if(UnityEditor.AssetDatabase.LoadMainAssetAtPath(clipPath)!=null)throw new System.InvalidOperationException("Output clip exists.");
                UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(outputFolder).Replace('\\','/'),System.IO.Path.GetFileName(outputFolder));
                UnityEditor.AssetDatabase.CreateAsset(clone,clipPath);
                var oldName=animation.clip.name;
                animation.RemoveClip(oldName);animation.AddClip(clone,clone.name);animation.clip=clone;
            }
            sprite.sprite=newSprite;
            UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(sprite);
            if(animation!=null)UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(animation);
        }
        else if(operation=="mesh")
        {
            var variant=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(replacementPath);
            var template=variant==null?null:variant.transform.Find("Replacement Visual");
            if(template==null || target.transform.Find("Replacement Visual")!=null)
                throw new System.InvalidOperationException("Expected a verified fitted visual variant and an unreplaced target.");
            foreach(var component in template.GetComponentsInChildren<UnityEngine.Component>(true))
                if(!(component is UnityEngine.Transform || component is UnityEngine.MeshFilter || component is UnityEngine.MeshRenderer))
                    throw new System.InvalidOperationException("Replacement template contains nonvisual components.");
            var originalRenderers=target.GetComponentsInChildren<UnityEngine.MeshRenderer>(true);
            if(originalRenderers.Length==0)throw new System.InvalidOperationException("Original mesh renderers missing.");
            var bounds=originalRenderers[0].bounds;
            foreach(var item in originalRenderers)bounds.Encapsulate(item.bounds);
            var clone=UnityEngine.Object.Instantiate(template.gameObject,target.transform,false);
            clone.name="Replacement Visual";
            var newRenderers=clone.GetComponentsInChildren<UnityEngine.MeshRenderer>(true);
            if(newRenderers.Length==0)throw new System.InvalidOperationException("Replacement visual is empty.");
            var fitted=newRenderers[0].bounds;
            foreach(var item in newRenderers)
            {
                fitted.Encapsulate(item.bounds);
                foreach(var material in item.sharedMaterials)
                    if(material==null || material.shader.name!="Universal Render Pipeline/Lit" || !material.shader.isSupported)
                        throw new System.InvalidOperationException("Replacement surface shader is incompatible.");
            }
            if(fitted.size.x>bounds.size.x+.005f || fitted.size.y>bounds.size.y+.005f || fitted.size.z>bounds.size.z+.005f ||
                UnityEngine.Mathf.Abs(fitted.min.y-bounds.min.y)>.005f || UnityEngine.Mathf.Abs(fitted.center.x-bounds.center.x)>.005f ||
                UnityEngine.Mathf.Abs(fitted.center.z-bounds.center.z)>.005f)
                throw new System.InvalidOperationException("Verified visual variant does not fit this target.");
            foreach(var item in originalRenderers){item.enabled=false;UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(item);}
        }
        else
        {
            var material=renderer.sharedMaterial;
            var replacement=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(replacementPath);
            var importer=UnityEditor.AssetImporter.GetAtPath(replacementPath) as UnityEditor.TextureImporter;
            if(replacement==null || importer==null || material==null || !material.HasProperty(textureProperty))
                throw new System.InvalidOperationException("Material texture property or source texture unavailable.");
            if(textureProperty!="_BumpMap" && importer.textureType==UnityEditor.TextureImporterType.NormalMap)
                throw new System.InvalidOperationException("Normal map cannot be assigned to a different texture property.");
            if((textureProperty=="_BaseMap" || textureProperty=="_EmissionMap") && !importer.sRGBTexture)
                throw new System.InvalidOperationException("Color texture requires sRGB import.");
            if(textureProperty=="_BumpMap" && importer.textureType!=UnityEditor.TextureImporterType.NormalMap)
                throw new System.InvalidOperationException("Normal map import settings incompatible.");
            if((textureProperty=="_MetallicGlossMap" || textureProperty=="_OcclusionMap") && importer.sRGBTexture)
                throw new System.InvalidOperationException("Data map must be linear.");
            var clone=CloneSurfaceMaterial(material,RequiresUrpLit(renderer));
            clone.SetTexture(textureProperty,replacement);
            if(textureProperty=="_BumpMap")clone.EnableKeyword("_NORMALMAP");
            if(textureProperty=="_MetallicGlossMap")clone.EnableKeyword("_METALLICSPECGLOSSMAP");
            if(textureProperty=="_OcclusionMap")clone.EnableKeyword("_OCCLUSIONMAP");
            if(textureProperty=="_EmissionMap")clone.EnableKeyword("_EMISSION");
            UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(outputFolder).Replace('\\','/'),System.IO.Path.GetFileName(outputFolder));
            UnityEditor.AssetDatabase.CreateAsset(clone,outputFolder+"/Replacement.mat");
            renderer.sharedMaterial=clone;
            UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);
        }
        UnityEditor.EditorUtility.SetDirty(renderer);
        if(scope=="instance")
        {
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            if(!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene))throw new System.InvalidOperationException("Scene save failed.");
        }
        else if(UnityEditor.PrefabUtility.SaveAsPrefabAsset(prefabRoot,prefabPath)==null)throw new System.InvalidOperationException("Shared prefab save failed.");
        UnityEditor.AssetDatabase.SaveAssets();
    }
    bool meshMapped=false;
    if(operation=="mesh")
    {
        var variant=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(replacementPath);
        var template=variant==null?null:variant.transform.Find("Replacement Visual");
        var visual=target.transform.Find("Replacement Visual");
        if(template!=null && visual!=null)
        {
            var expected=new System.Collections.Generic.HashSet<UnityEngine.Mesh>();
            foreach(var filter in template.GetComponentsInChildren<UnityEngine.MeshFilter>(true))expected.Add(filter.sharedMesh);
            var observed=visual.GetComponentsInChildren<UnityEngine.MeshFilter>(true);
            meshMapped=observed.Length==expected.Count;
            foreach(var filter in observed)meshMapped &= expected.Contains(filter.sharedMesh);
            foreach(var item in target.GetComponentsInChildren<UnityEngine.MeshRenderer>(true))
                meshMapped &= item.transform.IsChildOf(visual)?item.enabled:!item.enabled;
        }
    }
    bool mapped=operation=="mesh"?meshMapped:operation=="sprite"?UnityEditor.AssetDatabase.GetAssetPath(((UnityEngine.SpriteRenderer)renderer).sprite)==replacementPath:
        UnityEditor.AssetDatabase.GetAssetPath(renderer.sharedMaterial.GetTexture(textureProperty))==replacementPath;
    var frames=new System.Collections.Generic.List<string>();
    if(operation=="sprite" && animation!=null && animation.clip!=null)
        foreach(var binding in UnityEditor.AnimationUtility.GetObjectReferenceCurveBindings(animation.clip))
            if(binding.type==typeof(UnityEngine.SpriteRenderer) && binding.propertyName=="m_Sprite")
                foreach(var frame in UnityEditor.AnimationUtility.GetObjectReferenceCurve(animation.clip,binding))
                    frames.Add(UnityEditor.AssetDatabase.GetAssetPath(frame.value));
    if(operation=="sprite" && animator!=null && animator.runtimeAnimatorController!=null)
        foreach(var clip in animator.runtimeAnimatorController.animationClips)
            foreach(var binding in UnityEditor.AnimationUtility.GetObjectReferenceCurveBindings(clip))
                if(binding.type==typeof(UnityEngine.SpriteRenderer)&&binding.propertyName=="m_Sprite"&&binding.path=="")
                    foreach(var frame in UnityEditor.AnimationUtility.GetObjectReferenceCurve(clip,binding))
                        frames.Add(UnityEditor.AssetDatabase.GetAssetPath(frame.value));
    bool mappedFrames=frames.Count==0 || frames.TrueForAll(p=>p==replacementPath);
    return new {verified=mapped && mappedFrames,before,after=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(roots,State)),frames,clipPath};
}
finally
{
    if(prefabRoot!=null)UnityEditor.PrefabUtility.UnloadPrefabContents(prefabRoot);
    if(opened)UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);
    if(previous.isLoaded)UnityEditor.SceneManagement.EditorSceneManager.SetActiveScene(previous);
}
