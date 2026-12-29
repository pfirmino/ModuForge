var pipeline=UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset;
if(pipeline==null || !pipeline.supportsHDR)
    throw new System.InvalidOperationException("Active HDR-capable URP is required.");
var settings=new UnityEditor.SerializedObject(pipeline);
var rendererList=settings.FindProperty("m_RendererDataList");
var index=settings.FindProperty("m_DefaultRendererIndex").intValue;
var renderer=rendererList.GetArrayElementAtIndex(index).objectReferenceValue;
var entry=new UnityEditor.SerializedObject(renderer).FindProperty("postProcessData");
if(entry==null) throw new System.InvalidOperationException("Renderer has no postprocessing field.");
if(entry.objectReferenceValue!=null)
    return new { repaired=false,pipeline=pipeline.name,renderer=UnityEditor.AssetDatabase.GetAssetPath(renderer),resource=UnityEditor.AssetDatabase.GetAssetPath(entry.objectReferenceValue) };
var resource=UnityEditor.AssetDatabase.LoadMainAssetAtPath("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
if(resource==null || resource.GetType().Name!="PostProcessData")
    throw new System.InvalidOperationException("Installed URP postprocessing resource could not be discovered.");
if(UnityEditor.AssetDatabase.IsValidFolder(folder))
    throw new System.InvalidOperationException("New scene visual asset folder already exists.");
UnityEditor.AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\','/'),System.IO.Path.GetFileName(folder));
var rendererCopy=UnityEngine.Object.Instantiate(renderer);
rendererCopy.name="EnvironmentRenderer";
UnityEditor.AssetDatabase.CreateAsset(rendererCopy,folder+"/EnvironmentRenderer.asset");
var copiedSettings=new UnityEditor.SerializedObject(rendererCopy);
copiedSettings.FindProperty("postProcessData").objectReferenceValue=resource;
copiedSettings.ApplyModifiedPropertiesWithoutUndo();
var pipelineCopy=UnityEngine.Object.Instantiate(pipeline);
pipelineCopy.name="EnvironmentURP";
UnityEditor.AssetDatabase.CreateAsset(pipelineCopy,folder+"/EnvironmentURP.asset");
var copiedPipelineSettings=new UnityEditor.SerializedObject(pipelineCopy);
copiedPipelineSettings.FindProperty("m_RendererDataList").GetArrayElementAtIndex(index).objectReferenceValue=rendererCopy;
copiedPipelineSettings.ApplyModifiedPropertiesWithoutUndo();
UnityEngine.Rendering.GraphicsSettings.defaultRenderPipeline=pipelineCopy;
UnityEngine.QualitySettings.renderPipeline=pipelineCopy;
UnityEditor.AssetDatabase.SaveAssets();
return new { repaired=true,pipeline=pipelineCopy.name,renderer=UnityEditor.AssetDatabase.GetAssetPath(rendererCopy),resource=UnityEditor.AssetDatabase.GetAssetPath(resource) };
