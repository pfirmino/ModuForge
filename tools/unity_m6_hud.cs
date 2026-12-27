var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
if (!scene.isLoaded || scene.isDirty || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Open the saved destination in Edit Mode.");
var roots = scene.GetRootGameObjects();
if (System.Array.Exists(roots, item => item.name == targetName) ||
    UnityEditor.AssetDatabase.LoadMainAssetAtPath(panelPath) != null || System.IO.File.Exists(panelPath))
    throw new System.InvalidOperationException("Choose an unused HUD root and panel asset.");
var panel = UnityEngine.ScriptableObject.CreateInstance<UnityEngine.UIElements.PanelSettings>();
UnityEditor.AssetDatabase.CreateAsset(panel, panelPath);
var root = new UnityEngine.GameObject(targetName);
UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root, scene);
var run = root.AddComponent<ModuForge.Gameplay.Prototype.PrototypeRun>();
var runProperties = new UnityEditor.SerializedObject(run);
runProperties.FindProperty("requiredPickups").intValue = required;
runProperties.ApplyModifiedPropertiesWithoutUndo();
var document = root.AddComponent<UnityEngine.UIElements.UIDocument>();
document.panelSettings = panel;
var hud = root.AddComponent<ModuForge.UI.HudValues.PrototypeRunScreen>();
var properties = new UnityEditor.SerializedObject(hud);
properties.FindProperty("run").objectReferenceValue = run;
properties.ApplyModifiedPropertiesWithoutUndo();
UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
bool verified = UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene) &&
    !scene.isDirty && document.panelSettings == panel && properties.FindProperty("run").objectReferenceValue == run;
return new { verified, asset = panelPath, scene = destination, owner = targetName };
