if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Stop Play Mode before assembly.");
for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
{
    var open = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i);
    if (open.isDirty || string.IsNullOrEmpty(open.path))
        throw new System.InvalidOperationException("Save or close open untitled or modified scenes before assembly.");
}
if (System.IO.File.Exists(destination) || System.IO.File.Exists(destination + ".meta") ||
    System.IO.File.Exists(panelPath) || System.IO.File.Exists(panelPath + ".meta"))
    throw new System.InvalidOperationException("The disposable output path is already in use.");

var original = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
    UnityEditor.SceneManagement.NewSceneSetup.EmptyScene, UnityEditor.SceneManagement.NewSceneMode.Additive);
bool saved = false;
UnityEngine.GameObject Root(string name, UnityEngine.Vector3 position)
{
    var obj = new UnityEngine.GameObject(name);
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(obj, scene);
    obj.transform.position = position;
    return obj;
}
UnityEngine.Vector3 Vector(Newtonsoft.Json.Linq.JToken value) =>
    new UnityEngine.Vector3((float)value[0], (float)value[1], (float)value[2]);
UnityEngine.Component Attach(UnityEngine.GameObject obj, string type)
{
    foreach (var assembly in System.AppDomain.CurrentDomain.GetAssemblies())
    {
        var candidate = assembly.GetType(type);
        if (candidate != null) return obj.AddComponent(candidate);
    }
    throw new System.InvalidOperationException("Missing component " + type);
}
void Reference(UnityEngine.Component component, string name, UnityEngine.Object target)
{
    using var serialized = new UnityEditor.SerializedObject(component);
    var property = serialized.FindProperty(name);
    if (property == null || property.propertyType != UnityEditor.SerializedPropertyType.ObjectReference)
        throw new System.InvalidOperationException("Missing reference " + name);
    property.objectReferenceValue = target;
    serialized.ApplyModifiedPropertiesWithoutUndo();
}
void Number(UnityEngine.Component component, string name, int value)
{
    using var serialized = new UnityEditor.SerializedObject(component);
    var property = serialized.FindProperty(name);
    if (property == null) throw new System.InvalidOperationException("Missing setting " + name);
    if (property.propertyType == UnityEditor.SerializedPropertyType.Enum) property.enumValueIndex = value;
    else property.intValue = value;
    serialized.ApplyModifiedPropertiesWithoutUndo();
}
var square = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Sprite>(
    "Packages/com.moduforge.prototyping/Modules/2d/gameplay/physics/com.moduforge.gameplay.primitives2d/Runtime/Sprites/Square.png");
var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
var material = pipeline == null ? null : UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(twoD
    ? "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Unlit-Default.mat"
    : "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Lit.mat");
UnityEngine.GameObject Visible(string name, UnityEngine.Vector3 position, UnityEngine.Vector3 scale,
    UnityEngine.Color tint, UnityEngine.PrimitiveType shape = UnityEngine.PrimitiveType.Cube)
{
    if (twoD)
    {
        var item = Root(name, position);
        var renderer = item.AddComponent<UnityEngine.SpriteRenderer>();
        renderer.sprite = square;
        renderer.drawMode = UnityEngine.SpriteDrawMode.Sliced;
        renderer.size = UnityEngine.Vector2.one;
        renderer.color = tint;
        if (material != null) renderer.sharedMaterial = material;
        item.transform.localScale = scale;
        return item;
    }
    var obj = UnityEngine.GameObject.CreatePrimitive(shape);
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(obj, scene);
    obj.name = name;
    obj.transform.position = position;
    obj.transform.localScale = scale;
    if (material != null) obj.GetComponent<UnityEngine.MeshRenderer>().sharedMaterial = material;
    return obj;
}
try
{
    if ((twoD && square == null) || (pipeline != null && material == null))
        throw new System.InvalidOperationException("The prototype primitive visuals are unavailable for this rendering configuration.");
    var spawn = Root("Spawn", Vector(recipe["actor"]["spawn"]));
    var run = Attach(Root("Run", UnityEngine.Vector3.zero), (string)recipe["run"]["component"]);
    Number(run, "requiredPickups", (int)recipe["run"]["requiredPickups"]);
    var player = Root("Player", spawn.transform.position);
    var playerVisual = Visible("Player Visual", player.transform.position,
        twoD ? new UnityEngine.Vector3(0.7f, 1.5f, 1f) : UnityEngine.Vector3.one,
        new UnityEngine.Color(0.25f, 0.7f, 1f), UnityEngine.PrimitiveType.Capsule);
    if (!twoD) UnityEngine.Object.DestroyImmediate(playerVisual.GetComponent<UnityEngine.Collider>());
    playerVisual.transform.SetParent(player.transform, true);
    if (twoD)
    {
        var body = player.AddComponent<UnityEngine.Rigidbody2D>();
        body.constraints = UnityEngine.RigidbodyConstraints2D.FreezeRotation;
        var capsule = player.AddComponent<UnityEngine.CapsuleCollider2D>();
        capsule.size = new UnityEngine.Vector2(0.7f, 1.5f);
    }
    else player.AddComponent<UnityEngine.CharacterController>();
    var actor = Attach(player, (string)recipe["actor"]["component"]);
    Reference(actor, "run", run);
    Reference(actor, "spawnPoint", spawn.transform);
    if (twoD)
    {
        var probe = Root("Ground Probe", player.transform.position - UnityEngine.Vector3.up * 0.77f);
        probe.transform.SetParent(player.transform, true);
        Reference(actor, "groundProbe", probe.transform);
        Number(actor, "groundLayers", 1 << 0);
        player.layer = 2;
    }

    foreach (var solid in recipe["solids"])
    {
        var obj = Visible((string)solid["name"], Vector(solid["position"]), Vector(solid["scale"]),
            (string)solid["name"] == "Ground" ? new UnityEngine.Color(0.38f, 0.55f, 0.65f) : new UnityEngine.Color(0.9f, 0.55f, 0.25f));
        if (twoD) obj.AddComponent<UnityEngine.BoxCollider2D>();
    }

    var cameraObject = Root("Main Camera", player.transform.position + new UnityEngine.Vector3(0f, 1f, -8f));
    cameraObject.tag = "MainCamera";
    var camera = cameraObject.AddComponent<UnityEngine.Camera>();
    camera.clearFlags = UnityEngine.CameraClearFlags.SolidColor;
    camera.backgroundColor = new UnityEngine.Color(0.10f, 0.13f, 0.20f);
    var follow = Attach(cameraObject, (string)recipe["camera"]["component"]);
    Reference(follow, "target", player.transform);
    var input = Attach(player, (string)recipe["input"]["component"]);
    Reference(input, "actor", actor);
    if (!twoD)
    {
        Reference(actor, "cameraHeading", camera.transform);
        Reference(input, "lookReceiver", follow);
        Number(follow, "obstructionLayers", 1 << 0);
        player.layer = 2;
        var light = Root("Light", UnityEngine.Vector3.up * 4f).AddComponent<UnityEngine.Light>();
        light.type = UnityEngine.LightType.Directional;
        light.transform.rotation = UnityEngine.Quaternion.Euler(50f, -35f, 0f);
    }

    foreach (var entry in recipe["objectives"]["entries"])
    {
        string kind = (string)entry["kind"];
        var obj = Root(kind, Vector(entry["position"]));
        obj.layer = 2;
        var scale = entry["scale"] == null
            ? (kind == "Pickup" ? new UnityEngine.Vector3(0.8f, 2.5f, 0.8f) : new UnityEngine.Vector3(1.2f, 3f, 1.2f))
            : Vector(entry["scale"]);
        if (twoD)
        {
            var collider = obj.AddComponent<UnityEngine.BoxCollider2D>();
            collider.size = scale;
            collider.isTrigger = true;
        }
        else
        {
            var collider = obj.AddComponent<UnityEngine.BoxCollider>();
            collider.size = scale;
            collider.isTrigger = true;
            obj.AddComponent<UnityEngine.Rigidbody>().isKinematic = true;
        }
        var view = Visible(kind + " Visual", obj.transform.position,
            kind == "Pickup" ? UnityEngine.Vector3.one * 0.45f : scale,
            kind == "Hazard" ? UnityEngine.Color.red : kind == "Pickup" ? UnityEngine.Color.yellow : UnityEngine.Color.green);
        if (!twoD) UnityEngine.Object.DestroyImmediate(view.GetComponent<UnityEngine.Collider>());
        view.transform.SetParent(obj.transform, true);
        var objective = Attach(obj, (string)recipe["objectives"]["component"]);
        Number(objective, "kind", kind == "Pickup" ? 0 : kind == "Hazard" ? 1 : 2);
        Reference(objective, "run", run);
        if (kind == "Pickup")
        {
            Reference(objective, "pickupVisual", view);
            var effectSpec = recipe["objectives"]["pickupEffect"];
            var effectHost = playerVisual;
            if (!twoD)
            {
                effectHost = Root("Pickup Effect", obj.transform.position);
                effectHost.transform.SetParent(obj.transform, true);
                var particles = effectHost.AddComponent<UnityEngine.ParticleSystem>();
                var settings = particles.main;
                settings.playOnAwake = false;
                settings.loop = false;
                settings.startLifetime = 0.45f;
                settings.startSpeed = 2f;
                settings.startSize = 0.2f;
                settings.startColor = UnityEngine.Color.yellow;
                var emission = particles.emission;
                emission.enabled = false;
                var particleRenderer = effectHost.GetComponent<UnityEngine.ParticleSystemRenderer>();
                particleRenderer.sharedMaterial = pipeline == null
                    ? UnityEditor.AssetDatabase.GetBuiltinExtraResource<UnityEngine.Material>("Default-Particle.mat")
                    : UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(
                        "Packages/com.unity.render-pipelines.universal/Runtime/Materials/ParticlesUnlit.mat");
                if (particleRenderer.sharedMaterial == null)
                    throw new System.InvalidOperationException("The pickup particle material is unavailable.");
            }
            var effect = Attach(effectHost, (string)effectSpec["component"]);
            var accepted = (UnityEngine.Events.UnityEvent)objective.GetType().GetField("accepted",
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).GetValue(objective);
            var listener = (UnityEngine.Events.UnityAction)System.Delegate.CreateDelegate(
                typeof(UnityEngine.Events.UnityAction), effect, (string)effectSpec["method"]);
            UnityEditor.Events.UnityEventTools.AddPersistentListener(accepted, listener);
            UnityEditor.EditorUtility.SetDirty(objective);
        }
        Attach(obj, (string)recipe["objectives"]["triggerAdapter"]);
    }

    var panel = UnityEngine.ScriptableObject.CreateInstance<UnityEngine.UIElements.PanelSettings>();
    UnityEditor.AssetDatabase.CreateAsset(panel, panelPath);
    var hud = Root("HUD", UnityEngine.Vector3.zero);
    var document = hud.AddComponent<UnityEngine.UIElements.UIDocument>();
    document.panelSettings = panel;
    Reference(Attach(hud, (string)recipe["ui"]["component"]), "run", run);
    saved = UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene, destination);
    if (!saved) throw new System.InvalidOperationException("Unity did not save the scene.");
    return new { saved };
}
finally
{
    UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene, true);
    if (original.IsValid() && original.isLoaded)
        UnityEngine.SceneManagement.SceneManager.SetActiveScene(original);
    if (!saved && UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.UIElements.PanelSettings>(panelPath) != null)
        UnityEditor.AssetDatabase.DeleteAsset(panelPath);
}
