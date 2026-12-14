if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Stop Play Mode before assembly.");
for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
    if (UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
        throw new System.InvalidOperationException("An open scene has unsaved edits.");
if (System.IO.File.Exists(destination) || System.IO.File.Exists(destination + ".meta"))
    throw new System.InvalidOperationException("The destination is already in use.");
const string squarePath = "Packages/com.unity.2d.sprite/Editor/ObjectMenuCreation/DefaultAssets/Textures/v2/Square.png";
const string materialPath = "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Unlit-Default.mat";
var square = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Sprite>(squarePath);
var spriteMaterial = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(materialPath);
if (square == null || spriteMaterial == null || !spriteMaterial.shader.isSupported)
    throw new System.InvalidOperationException("Unity's square sprite and supported unlit sprite material are required.");
var original = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
    UnityEditor.SceneManagement.NewSceneSetup.EmptyScene, UnityEditor.SceneManagement.NewSceneMode.Additive);
UnityEngine.GameObject Spawn(string path, string name, UnityEngine.Vector3 position) {
    var asset = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
    var instance = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(asset, scene);
    instance.name = name;
    instance.transform.position = position;
    return instance;
}
UnityEngine.GameObject Root(string name) {
    var go = new UnityEngine.GameObject(name);
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, scene);
    return go;
}
void Bind(UnityEngine.Component component, string name, UnityEngine.Object value) {
    using var data = new UnityEditor.SerializedObject(component);
    var property = data.FindProperty(name);
    if (property == null || property.propertyType != UnityEditor.SerializedPropertyType.ObjectReference)
        throw new System.InvalidOperationException("Missing serialized binding " + name + ".");
    property.objectReferenceValue = value;
    data.ApplyModifiedPropertiesWithoutUndo();
}
void ShowBox(UnityEngine.GameObject go, UnityEngine.Color color) {
    var box = go.GetComponent<UnityEngine.BoxCollider2D>();
    if (box.offset != UnityEngine.Vector2.zero)
        throw new System.InvalidOperationException("The prototype platform recipe requires a centered box collider.");
    var renderer = go.GetComponent<UnityEngine.SpriteRenderer>() ?? go.AddComponent<UnityEngine.SpriteRenderer>();
    renderer.sprite = square;
    renderer.sharedMaterial = spriteMaterial;
    renderer.color = color;
    renderer.drawMode = UnityEngine.SpriteDrawMode.Sliced;
    renderer.size = box.size;
    renderer.enabled = true;
}
try {
    var player = Spawn(playerAsset, "Player", new UnityEngine.Vector3(-5f, 1.25f, 0f));
    var ground = Spawn(platformAsset, "Ground", new UnityEngine.Vector3(0f, -0.5f, 0f));
    ground.transform.localScale = new UnityEngine.Vector3(16f, 1f, 1f);
    var obstacle = Spawn(platformAsset, "Obstacle", new UnityEngine.Vector3(-1f, 0.3f, 0f));
    obstacle.transform.localScale = new UnityEngine.Vector3(0.65f, 0.6f, 1f);
    ShowBox(ground, new UnityEngine.Color(0.30f, 0.55f, 0.63f));
    ShowBox(obstacle, new UnityEngine.Color(0.95f, 0.54f, 0.19f));
    var character = player.GetComponent<Character>();
    using var characterData = new UnityEditor.SerializedObject(character);
    int groundMask = characterData.FindProperty("groundLayer").intValue;
    if ((groundMask & (1 << ground.layer)) == 0 ||
        ground.GetComponent<UnityEngine.BoxCollider2D>().isTrigger ||
        obstacle.GetComponent<UnityEngine.BoxCollider2D>().isTrigger)
        throw new System.InvalidOperationException("The existing player cannot stand on the platform prefab.");
    var cameraObject = Root("Main Camera");
    cameraObject.tag = "MainCamera";
    cameraObject.transform.position = new UnityEngine.Vector3(-5f, 1f, -10f);
    var camera = cameraObject.AddComponent<UnityEngine.Camera>();
    camera.orthographic = true;
    camera.clearFlags = UnityEngine.CameraClearFlags.SolidColor;
    camera.backgroundColor = new UnityEngine.Color(0.10f, 0.15f, 0.23f);
    Bind(cameraObject.AddComponent<CameraController>(), "target", player.transform);
    Bind(player.GetComponent<PlayerController>(), "inputCamera", camera);
    var session = Root("Run Session").AddComponent<LevelRunSession>();
    Bind(session, "player", character);
    var exit = Root("Exit");
    exit.transform.position = new UnityEngine.Vector3(5f, 0.8f, 0f);
    var trigger = exit.AddComponent<UnityEngine.BoxCollider2D>();
    trigger.size = new UnityEngine.Vector2(0.8f, 2.4f);
    trigger.isTrigger = true;
    Bind(exit.AddComponent<LevelExit>(), "session", session);
    if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene, destination))
        throw new System.InvalidOperationException("Unity did not save the assembled scene.");
    return new { saved = true };
} finally {
    UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene, true);
    if (original.IsValid() && original.isLoaded)
        UnityEngine.SceneManagement.SceneManager.SetActiveScene(original);
}
