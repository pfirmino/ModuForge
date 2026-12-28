if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before assembly.");
var original = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
bool opened = !scene.isLoaded;
if (opened) scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(destination, UnityEditor.SceneManagement.OpenSceneMode.Additive);
if (scene.isDirty) throw new System.InvalidOperationException("The destination must be saved.");
var roots = scene.GetRootGameObjects();
UnityEngine.GameObject Existing(string name)
{
    var matches = System.Array.FindAll(roots, item => item.name == name);
    if (matches.Length != 1) throw new System.InvalidOperationException("Expected unique root " + name);
    return matches[0];
}
void Assign(UnityEngine.Component component, string field, object value)
{
    using var serialized = new UnityEditor.SerializedObject(component);
    var property = serialized.FindProperty(field);
    if (property == null) throw new System.InvalidOperationException("Missing setting " + field);
    if (value is UnityEngine.Object obj) property.objectReferenceValue = obj;
    else if (value is float number) property.floatValue = number;
    else if (value is int integer) { if (property.propertyType == UnityEditor.SerializedPropertyType.Enum) property.enumValueIndex = integer; else property.intValue = integer; }
    else if (value is string label) property.stringValue = label;
    else throw new System.InvalidOperationException("Unsupported setting " + field);
    serialized.ApplyModifiedPropertiesWithoutUndo();
}
var player = Existing("Player");
var run = Existing("Run").GetComponent<ModuForge.Gameplay.Prototype.PrototypeRun>();
var square = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Sprite>(
    "Packages/com.moduforge.prototyping/Modules/2d/gameplay/physics/com.moduforge.gameplay.primitives2d/Runtime/Sprites/Square.png");
if (square == null) throw new System.InvalidOperationException("Shared square sprite unavailable.");
var urp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline != null;
var material = urp ? UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(
    "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Unlit-Default.mat") : null;
if (urp && material == null) throw new System.InvalidOperationException("Shared URP sprite material unavailable.");
UnityEngine.GameObject Zone(string name, float x, UnityEngine.Vector2 size, UnityEngine.Color color)
{
    if (System.Array.Exists(roots, obj => obj.name == name))
        throw new System.InvalidOperationException("Existing root " + name);
    var item = new UnityEngine.GameObject(name);
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(item, scene);
    item.transform.position = new UnityEngine.Vector3(x, size.y / 2f, 0);
    item.layer = 2;
    var collider = item.AddComponent<UnityEngine.BoxCollider2D>();
    collider.isTrigger = true;
    collider.size = size;
    var visual = new UnityEngine.GameObject("Visual");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(visual, scene);
    visual.transform.SetParent(item.transform, false);
    var sprite = visual.AddComponent<UnityEngine.SpriteRenderer>();
    sprite.sprite = square;
    sprite.drawMode = UnityEngine.SpriteDrawMode.Sliced;
    sprite.size = size;
    sprite.color = color;
    if (material != null) sprite.sharedMaterial = material;
    return item;
}

try
{
    Assign(run, "requiredActivations", (int)designPlan["activation_goal"]);
    var input = player.AddComponent<ModuForge.Gameplay.Character.PrototypeActionInput2D>();
    Assign(input, "groundProbe", player.transform.Find("Ground Probe"));
    var status = player.AddComponent<ModuForge.Gameplay.Character.PrototypeSpeedStatus2D>();
    var activation = Zone("Activation", (float)designPlan["terminal_x"], new UnityEngine.Vector2(0.65f, 1.1f),
        new UnityEngine.Color(0.5f, 0.4f, 0.2f));
    var objective = activation.AddComponent<ModuForge.Gameplay.Prototype.PrototypeObjective>();
    Assign(objective, "run", run);
    Assign(objective, "kind", (int)ModuForge.Gameplay.Prototype.ObjectiveKind.Activation);
    var activationVisual = activation.AddComponent<ModuForge.Gameplay.Character.PrototypeActivationVisual2D>();
    Assign(activationVisual, "visual", activation.GetComponentInChildren<UnityEngine.SpriteRenderer>());

    void Modifier(string name, float x, float width, float amount, float duration, string label, UnityEngine.Color color)
    {
        var zone = Zone(name, x, new UnityEngine.Vector2(width, 1.4f), color);
        var sprite = zone.GetComponentInChildren<UnityEngine.SpriteRenderer>();
        if (duration > 0)
        {
            sprite.size = UnityEngine.Vector2.one * 0.45f;
            sprite.transform.localRotation = UnityEngine.Quaternion.Euler(0, 0, 45);
        }
        else
        {
            sprite.size = new UnityEngine.Vector2(width, 0.3f);
            sprite.transform.localPosition = new UnityEngine.Vector3(0, -0.55f, 0);
        }
        var component = zone.AddComponent<ModuForge.Gameplay.Character.PrototypeSpeedZone2D>();
        Assign(component, "multiplier", amount);
        Assign(component, "duration", duration);
        Assign(component, "statusLabel", label);
        Assign(component, "run", run);
        Assign(component, "visible", zone.transform.Find("Visual").gameObject);
    }
    Modifier("Timed Modifier", (float)designPlan["boost_x"], 0.65f,
        (float)designPlan["boost_multiplier"], (float)designPlan["boost_duration"], "Speed boost", UnityEngine.Color.cyan);
    Modifier("Zone Modifier", (float)designPlan["slow_x"], 1.4f,
        (float)designPlan["slow_multiplier"], 0f, "Slow zone", new UnityEngine.Color(0.65f,0.2f,0.85f,0.45f));

    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
    bool verified = UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene) && !scene.isDirty &&
        input != null && status != null && run.RequiredActivations == (int)designPlan["activation_goal"];
    return new { verified, scene = destination, activation = activation.name };
}
finally
{
    if (opened) UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene, true);
    if (original.IsValid() && original.isLoaded) UnityEditor.SceneManagement.EditorSceneManager.SetActiveScene(original);
}
