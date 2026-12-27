var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (!UnityEngine.Application.isPlaying || scene.path != destination)
    throw new System.InvalidOperationException("Wrong runtime scene.");
var target = System.Array.Find(scene.GetRootGameObjects(), item => item.name == targetName);
var run = target.GetComponent<ModuForge.Gameplay.Prototype.PrototypeRun>();
var document = target.GetComponent<UnityEngine.UIElements.UIDocument>();
var hud = target.GetComponent<ModuForge.UI.HudValues.PrototypeRunScreen>();
var linked = new UnityEditor.SerializedObject(hud).FindProperty("run").objectReferenceValue == run &&
    UnityEditor.AssetDatabase.GetAssetPath(document.panelSettings) == panelPath && run.RequiredPickups == required;
var started = UnityEditor.EditorApplication.timeSinceStartup;
UnityEditor.EditorApplication.CallbackFunction tick = null;
tick = () =>
{
    var root = document.rootVisualElement;
    var screen = UnityEngine.UIElements.UQueryExtensions.Q<UnityEngine.UIElements.VisualElement>(root, "moduforge-run-screen");
    if (screen == null || screen.resolvedStyle.width <= 0)
    {
        if (UnityEditor.EditorApplication.timeSinceStartup - started < 5) return;
        UnityEditor.SessionState.SetString(key, "{\"passed\":false,\"reason\":\"HUD not laid out\"}");
        UnityEditor.EditorApplication.update -= tick;
        return;
    }
    run.Begin();
    run.Collect();
    var counter = UnityEngine.UIElements.UQueryExtensions.Q<UnityEngine.UIElements.Label>(screen);
    var bar = UnityEngine.UIElements.UQueryExtensions.Q<UnityEngine.UIElements.ProgressBar>(screen);
    var passed = linked && counter != null && counter.text.Contains($"1 / {required}") &&
        bar != null && UnityEngine.Mathf.Abs(bar.value - 1f / required) < 0.001f;
    UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
        passed, linked, counter = counter?.text, progress = bar?.value, width = screen.resolvedStyle.width }));
    UnityEditor.EditorApplication.update -= tick;
};
UnityEditor.EditorApplication.update += tick;
return true;
