var plan = Newtonsoft.Json.Linq.JObject.Parse(planJson);
if (!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != destination)
    throw new System.InvalidOperationException("The requested test scene is not playing.");
var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var roots = scene.GetRootGameObjects();
var camera = UnityEngine.Camera.main;
var music = System.Array.Find(roots, root => root.name == "Background Music").GetComponent<UnityEngine.AudioSource>();
var objects = (Newtonsoft.Json.Linq.JArray)plan["objects"];
var sources = new UnityEngine.AudioSource[objects.Count];
var cues = new ModuForge.Prototyping.PointerAudioCue[objects.Count];
var peaks = new float[objects.Count];
var meters = new ModuForge.Prototyping.AudioSignalMeter[objects.Count];
var screenPoints = new UnityEngine.Vector2[objects.Count];
var rayHits = new bool[objects.Count];
bool linked = camera != null && camera.GetComponent<UnityEngine.AudioListener>() != null &&
    music.clip != null && UnityEditor.AssetDatabase.GetAssetPath(music.clip) == (string)plan["music"] &&
    music.loop && music.playOnAwake && !music.mute &&
    UnityEngine.Mathf.Abs(music.volume - (float)plan["music_volume"]) < 0.001f &&
    music.outputAudioMixerGroup != null && music.outputAudioMixerGroup.name == (string)plan["music_group"] &&
    UnityEditor.AssetDatabase.GetAssetPath(music.outputAudioMixerGroup.audioMixer) == (string)plan["mixer"];
for (int i = 0; i < objects.Count; i++)
{
    var item = objects[i];
    var target = System.Array.Find(roots, root => root.name == (string)item["name"]);
    sources[i] = target.GetComponent<UnityEngine.AudioSource>();
    cues[i] = target.GetComponent<ModuForge.Prototyping.PointerAudioCue>();
    meters[i] = target.AddComponent<ModuForge.Prototyping.AudioSignalMeter>();
    var screen = camera.WorldToScreenPoint(target.transform.position);
    screenPoints[i] = new UnityEngine.Vector2(screen.x, screen.y);
    rayHits[i] = UnityEngine.Physics.Raycast(camera.ScreenPointToRay(screenPoints[i]), out var hit) &&
        hit.collider.gameObject == target;
    linked &= sources[i] != null && cues[i] != null && sources[i].clip != null &&
        UnityEditor.AssetDatabase.GetAssetPath(sources[i].clip) == (string)item["clip"] &&
        !sources[i].playOnAwake && !sources[i].loop && !sources[i].mute &&
        UnityEngine.Mathf.Abs(sources[i].volume - (float)item["volume"]) < 0.001f &&
        sources[i].outputAudioMixerGroup != null && sources[i].outputAudioMixerGroup.name == (string)plan["effect_group"] &&
        UnityEditor.AssetDatabase.GetAssetPath(sources[i].outputAudioMixerGroup.audioMixer) == (string)plan["mixer"];
}
var errors = new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback capture = (message, stack, type) =>
{
    if (type == UnityEngine.LogType.Error || type == UnityEngine.LogType.Exception) errors.Add(message);
};
UnityEngine.Application.logMessageReceived += capture;
var mouse = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Mouse>();
var start = UnityEditor.EditorApplication.timeSinceStartup;
var sample = new float[256];
float musicPeak = 0f, listenerPeak = 0f;
int musicStart = music.timeSamples, musicAdvance = 0;
int next = 0;
bool pressed = false;
var switchTime = start + 0.5;
UnityEditor.EditorApplication.CallbackFunction tick = null;
tick = () =>
{
    try
    {
        double now = UnityEditor.EditorApplication.timeSinceStartup;
        if (music.isPlaying)
        {
            musicAdvance = UnityEngine.Mathf.Max(musicAdvance, music.timeSamples - musicStart);
            music.GetOutputData(sample, 0);
            foreach (var value in sample) musicPeak = UnityEngine.Mathf.Max(musicPeak, UnityEngine.Mathf.Abs(value));
        }
        UnityEngine.AudioListener.GetOutputData(sample, 0);
        foreach (var value in sample) listenerPeak = UnityEngine.Mathf.Max(listenerPeak, UnityEngine.Mathf.Abs(value));
        for (int i = 0; i < sources.Length; i++)
        {
            if (!sources[i].isPlaying) continue;
            sources[i].GetOutputData(sample, 0);
            foreach (var value in sample) peaks[i] = UnityEngine.Mathf.Max(peaks[i], UnityEngine.Mathf.Abs(value));
        }
        if (next < sources.Length && now >= switchTime)
        {
            var state = new UnityEngine.InputSystem.LowLevel.MouseState { position = screenPoints[next] };
            if (!pressed)
            {
                UnityEngine.InputSystem.InputSystem.QueueStateEvent(mouse,
                    state.WithButton(UnityEngine.InputSystem.LowLevel.MouseButton.Left));
                pressed = true;
                switchTime = now + 0.2;
            }
            else
            {
                UnityEngine.InputSystem.InputSystem.QueueStateEvent(mouse, state);
                pressed = false;
                next++;
                switchTime = now + 0.9;
            }
        }
        if (next < sources.Length || now < switchTime + 0.4)
            return;
        var counts = System.Array.ConvertAll(cues, cue => cue.TriggerCount);
        var threadPeaks = System.Array.ConvertAll(meters, meter => meter.Peak);
        for (int i = 0; i < peaks.Length; i++) peaks[i] = UnityEngine.Mathf.Max(peaks[i], threadPeaks[i]);
        var passed = linked && System.Array.TrueForAll(rayHits, hit => hit) &&
            System.Array.TrueForAll(counts, count => count == 1) &&
            System.Array.TrueForAll(peaks, peak => peak > 0.00001f) &&
            musicAdvance > 0 && musicPeak > 0.00001f && listenerPeak > 0.00001f &&
            UnityEngine.AudioListener.volume > 0f && !UnityEngine.AudioListener.pause && errors.Count == 0;
        UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
            passed, linked, rayHits, counts, peaks, threadPeaks, musicAdvance, musicPeak, listenerPeak,
            listenerVolume = UnityEngine.AudioListener.volume, listenerPaused = UnityEngine.AudioListener.pause, errors }));
        UnityEditor.EditorApplication.update -= tick;
        UnityEngine.Application.logMessageReceived -= capture;
        UnityEngine.InputSystem.InputSystem.RemoveDevice(mouse);
    }
    catch (System.Exception error)
    {
        UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new { passed = false, error = error.Message }));
        UnityEditor.EditorApplication.update -= tick;
        UnityEngine.Application.logMessageReceived -= capture;
        UnityEngine.InputSystem.InputSystem.RemoveDevice(mouse);
    }
};
UnityEditor.EditorApplication.update += tick;
return true;
