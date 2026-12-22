var plan = Newtonsoft.Json.Linq.JObject.Parse(planJson);
var destination = (string)plan["scene"];
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode || UnityEditor.EditorApplication.isCompiling)
    throw new System.InvalidOperationException("Wait for a ready Edit Mode.");
for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
    if (UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
        throw new System.InvalidOperationException("Save existing scene edits before creating a test scene.");
if (System.IO.File.Exists(destination) || UnityEditor.AssetDatabase.LoadMainAssetAtPath(destination) != null)
    throw new System.InvalidOperationException("The destination already exists.");
var cueType = System.Type.GetType("ModuForge.Prototyping.PointerAudioCue, ModuForge.Prototyping.Audio");
if (cueType == null) throw new System.InvalidOperationException("The reusable pointer audio cue is not imported.");
var mixer = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>((string)plan["mixer"]);
UnityEngine.Audio.AudioMixerGroup Group(string role)
{
    var name = (string)plan[role];
    var groups = System.Array.FindAll(mixer.FindMatchingGroups(name), group => group.name == name);
    if (groups.Length != 1) throw new System.InvalidOperationException("Expected one mixer group: " + name);
    return groups[0];
}
var musicGroup = Group("music_group");
var effectGroup = Group("effect_group");
UnityEngine.AudioClip Clip(string path)
{
    var clip = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.AudioClip>(path);
    if (clip == null || clip.length <= 0f) throw new System.InvalidOperationException("Unavailable audio clip: " + path);
    return clip;
}
var musicClip = Clip((string)plan["music"]);
var objects = (Newtonsoft.Json.Linq.JArray)plan["objects"];
foreach (var item in objects) Clip((string)item["clip"]);
var shader = UnityEngine.Shader.Find(UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline == null
    ? "Standard" : "Universal Render Pipeline/Lit");
if (shader == null || !shader.isSupported) throw new System.InvalidOperationException("No supported prototype material shader.");
void EnsureFolder(string folder)
{
    var parent = "Assets";
    foreach (var name in folder.Substring("Assets/".Length).Split('/'))
    {
        if (name.Length == 0) continue;
        var next = parent + "/" + name;
        if (!UnityEditor.AssetDatabase.IsValidFolder(next))
            UnityEditor.AssetDatabase.CreateFolder(parent, name);
        parent = next;
    }
}
var sceneFolder = System.IO.Path.GetDirectoryName(destination).Replace('\\', '/');
var materialFolder = "Assets/ModuForge/Prototypes/" + System.IO.Path.GetFileNameWithoutExtension(destination);
if (UnityEditor.AssetDatabase.IsValidFolder(materialFolder))
    throw new System.InvalidOperationException("Prototype material folder already exists.");
EnsureFolder(sceneFolder);
EnsureFolder(materialFolder);
var previous = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
    UnityEditor.SceneManagement.NewSceneSetup.EmptyScene, UnityEditor.SceneManagement.NewSceneMode.Additive);
try
{
    UnityEngine.SceneManagement.SceneManager.SetActiveScene(scene);
    var cameraObject = new UnityEngine.GameObject("Main Camera");
    cameraObject.tag = "MainCamera";
    var camera = cameraObject.AddComponent<UnityEngine.Camera>();
    cameraObject.AddComponent<UnityEngine.AudioListener>();
    camera.transform.position = new UnityEngine.Vector3(0f, 2f, -7f);
    camera.transform.LookAt(new UnityEngine.Vector3(0f, 0.5f, 0f));
    camera.orthographic = true;
    camera.orthographicSize = UnityEngine.Mathf.Max(2.2f, objects.Count * 0.9f);
    camera.clearFlags = UnityEngine.CameraClearFlags.SolidColor;
    camera.backgroundColor = new UnityEngine.Color(0.13f, 0.17f, 0.23f);
    var light = new UnityEngine.GameObject("Directional Light").AddComponent<UnityEngine.Light>();
    light.type = UnityEngine.LightType.Directional;
    light.transform.rotation = UnityEngine.Quaternion.Euler(45f, -30f, 0f);
    light.intensity = 1.2f;
    UnityEngine.AudioSource AddSource(UnityEngine.GameObject owner, UnityEngine.AudioClip clip,
        UnityEngine.Audio.AudioMixerGroup group, float level, bool background)
    {
        var source = owner.AddComponent<UnityEngine.AudioSource>();
        source.clip = clip;
        source.outputAudioMixerGroup = group;
        source.volume = level;
        source.spatialBlend = 0f;
        source.playOnAwake = background;
        source.loop = background;
        source.mute = false;
        return source;
    }
    AddSource(new UnityEngine.GameObject("Background Music"), musicClip, musicGroup, (float)plan["music_volume"], true);
    var savedObjects = new System.Collections.Generic.List<object>();
    for (int index = 0; index < objects.Count; index++)
    {
        var item = objects[index];
        var shape = System.Enum.Parse<UnityEngine.PrimitiveType>((string)item["shape"]);
        var target = UnityEngine.GameObject.CreatePrimitive(shape);
        target.name = (string)item["name"];
        target.transform.position = new UnityEngine.Vector3((index - (objects.Count - 1) * 0.5f) * 2.2f, 0.5f, 0f);
        if (!UnityEngine.ColorUtility.TryParseHtmlString((string)item["color"], out var color))
            throw new System.InvalidOperationException("Invalid target color.");
        var material = new UnityEngine.Material(shader) { color = color };
        UnityEditor.AssetDatabase.CreateAsset(material, materialFolder + "/" + target.name + ".mat");
        target.GetComponent<UnityEngine.Renderer>().sharedMaterial = material;
        var source = AddSource(target, Clip((string)item["clip"]), effectGroup, (float)item["volume"], false);
        var cue = target.AddComponent(cueType);
        var serialized = new UnityEditor.SerializedObject(cue);
        serialized.FindProperty("inputCamera").objectReferenceValue = camera;
        serialized.FindProperty("source").objectReferenceValue = source;
        serialized.ApplyModifiedPropertiesWithoutUndo();
        savedObjects.Add(new { name = target.name, clip = UnityEditor.AssetDatabase.GetAssetPath(source.clip),
            group = source.outputAudioMixerGroup.name, level = source.volume });
    }
    UnityEditor.AssetDatabase.SaveAssets();
    if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene, destination))
        throw new System.InvalidOperationException("Unity could not save the audio test scene.");
    UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene, true);
    UnityEditor.SceneManagement.EditorSceneManager.OpenScene(destination, UnityEditor.SceneManagement.OpenSceneMode.Single);
    return new { saved = true, scene = destination, objects = savedObjects, music = (string)plan["music"],
        musicGroup = musicGroup.name, effectGroup = effectGroup.name };
}
catch
{
    if (scene.isLoaded) UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene, true);
    if (previous.isLoaded) UnityEngine.SceneManagement.SceneManager.SetActiveScene(previous);
    if (!System.IO.File.Exists(destination)) UnityEditor.AssetDatabase.DeleteAsset(materialFolder);
    throw;
}
