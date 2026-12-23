var plan = Newtonsoft.Json.Linq.JObject.Parse(planJson);
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode || UnityEditor.EditorApplication.isCompiling)
    throw new System.InvalidOperationException("Wait for ready Edit Mode.");
var destination = (string)plan["scene"];
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
if (!scene.isLoaded)
{
    for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
        if (UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
            throw new System.InvalidOperationException("Save existing scene changes before opening a different scene.");
    scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(destination);
}
if (scene.isDirty)
    throw new System.InvalidOperationException("The target scene must be saved before verification.");
var roots = scene.GetRootGameObjects();
var followers = System.Array.FindAll(roots, item => item.name == (string)plan["prototype"]);
var targets = System.Array.FindAll(roots, item => item.name == (string)plan["target"]);
if (followers.Length != 1 || targets.Length != 1)
    throw new System.InvalidOperationException("Expected unique planned scene roots.");
var follower = followers[0];
var target = targets[0];
var prefab = UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(follower);
var script = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>((string)plan["script"]);
var type = script?.GetClass();
var components = type == null ? new UnityEngine.Component[0] : follower.GetComponents(type);
var property = components.Length == 1 ? new UnityEditor.SerializedObject(components[0]).FindProperty((string)plan["reference_field"]) : null;
UnityEngine.Vector3 Position(string key) => new UnityEngine.Vector3((float)plan[key][0], (float)plan[key][1], (float)plan[key][2]);
bool verified = prefab != null && property != null && property.objectReferenceValue == target &&
    UnityEngine.Vector3.Distance(follower.transform.position, Position("position")) < 0.02f &&
    UnityEngine.Vector3.Distance(target.transform.position, Position("target_position")) < 0.02f && !scene.isDirty;
return new { verified, scene = destination, prefab = UnityEditor.AssetDatabase.GetAssetPath(prefab),
    script = UnityEditor.AssetDatabase.GetAssetPath(script), owner = follower.name, reference = target.name };
