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
bool distinctGroups = music.outputAudioMixerGroup != null &&
    System.Array.TrueForAll(sources, source => source.outputAudioMixerGroup != null &&
        source.outputAudioMixerGroup != music.outputAudioMixerGroup);
var mixer = music.outputAudioMixerGroup == null ? null : music.outputAudioMixerGroup.audioMixer;
const string musicParameter = "MusicVolume";
const string sfxParameter = "SFXVolume";
const float mutedDb = -80f;
float originalMusic = 0f, originalSfx = 0f;
bool hasControls = distinctGroups && mixer != null &&
    mixer.GetFloat(musicParameter, out originalMusic) && mixer.GetFloat(sfxParameter, out originalSfx);
var listenerMeter = hasControls ? camera.gameObject.AddComponent<ModuForge.Prototyping.AudioSignalMeter>() : null;
int busCue = 0;
for (int i = 1; i < sources.Length; i++)
    if (sources[i].clip.length > sources[busCue].clip.length) busCue = i;

int[] counts = null;
float[] threadPeaks = null;
bool basePassed = false;
int busPhase = -1;
double busPhaseStart = 0;
bool busSampling = false;
bool busPressed = false;
float busPeak = 0;
var mixPeaks = new float[5];
UnityEditor.EditorApplication.CallbackFunction tick = null;

void SendClick(int index, bool down)
{
    var state = new UnityEngine.InputSystem.LowLevel.MouseState { position = screenPoints[index] };
    UnityEngine.InputSystem.InputSystem.QueueStateEvent(mouse,
        down ? state.WithButton(UnityEngine.InputSystem.LowLevel.MouseButton.Left) : state);
}

void SetBus(string name, float level, string other, float otherLevel)
{
    if (!mixer.SetFloat(name, level) || !mixer.GetFloat(name, out var actual) ||
        UnityEngine.Mathf.Abs(actual - level) > 0.01f ||
        !mixer.GetFloat(other, out var unchanged) || UnityEngine.Mathf.Abs(unchanged - otherLevel) > 0.01f)
        throw new System.InvalidOperationException("Independent mixer volume control failed: " + name);
}

void StartBusPhase(int phase, double now)
{
    busPhase = phase;
    busPhaseStart = now;
    busSampling = false;
    busPressed = false;
    busPeak = 0;
    if (phase == 0) SetBus(sfxParameter, mutedDb, musicParameter, originalMusic);
    else if (phase == 1) SetBus(musicParameter, mutedDb, sfxParameter, mutedDb);
    else if (phase == 2) SetBus(sfxParameter, originalSfx, musicParameter, mutedDb);
    else if (phase == 3) SetBus(sfxParameter, mutedDb, musicParameter, mutedDb);
    else if (phase == 4)
    {
        SetBus(musicParameter, originalMusic, sfxParameter, mutedDb);
        SetBus(sfxParameter, originalSfx, musicParameter, originalMusic);
    }
}

void CleanUp()
{
    if (hasControls)
    {
        mixer.SetFloat(musicParameter, originalMusic);
        mixer.SetFloat(sfxParameter, originalSfx);
    }
    UnityEditor.EditorApplication.update -= tick;
    UnityEngine.Application.logMessageReceived -= capture;
    UnityEngine.InputSystem.InputSystem.RemoveDevice(mouse);
}

void Finish()
{
    bool levelsRestored = !hasControls ||
        (mixer.GetFloat(musicParameter, out var musicLevel) && UnityEngine.Mathf.Abs(musicLevel - originalMusic) < 0.01f &&
         mixer.GetFloat(sfxParameter, out var sfxLevel) && UnityEngine.Mathf.Abs(sfxLevel - originalSfx) < 0.01f);
    var finalCounts = System.Array.ConvertAll(cues, cue => cue.TriggerCount);
    bool repeatClicks = true;
    if (hasControls)
        for (int i = 0; i < finalCounts.Length; i++)
            repeatClicks &= finalCounts[i] == (i == busCue ? 3 : 1);
    bool busControlsPassed = hasControls && levelsRestored && repeatClicks &&
        mixPeaks[0] > 0.0001f && mixPeaks[1] < UnityEngine.Mathf.Max(0.001f, mixPeaks[0] * 0.02f) &&
        mixPeaks[2] > 0.002f && mixPeaks[3] < UnityEngine.Mathf.Max(0.001f, mixPeaks[2] * 0.02f) &&
        mixPeaks[4] > 0.0001f;
    bool passed = basePassed && (!hasControls || busControlsPassed) && errors.Count == 0;
    UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
        passed, linked, distinctGroups, rayHits, counts, peaks, threadPeaks, musicAdvance, musicPeak, listenerPeak,
        hasControls, busControlsPassed, levelsRestored, finalCounts, repeatCue = busCue,
        musicOnlyPeak = mixPeaks[0], bothMutedPeak = mixPeaks[1], sfxOnlyPeak = mixPeaks[2],
        sfxMutedPeak = mixPeaks[3], restoredMusicPeak = mixPeaks[4],
        listenerVolume = UnityEngine.AudioListener.volume, listenerPaused = UnityEngine.AudioListener.pause, errors }));
    CleanUp();
}

tick = () =>
{
    try
    {
        double now = UnityEditor.EditorApplication.timeSinceStartup;
        if (busPhase >= 0)
        {
            if (!busSampling)
            {
                if (now - busPhaseStart < 0.35) return;
                listenerMeter.ResetPeak();
                busPhaseStart = now;
                busSampling = true;
                if (busPhase == 2 || busPhase == 3)
                {
                    SendClick(busCue, true);
                    busPressed = true;
                }
                return;
            }

            UnityEngine.AudioListener.GetOutputData(sample, 0);
            foreach (var value in sample) busPeak = UnityEngine.Mathf.Max(busPeak, UnityEngine.Mathf.Abs(value));
            busPeak = UnityEngine.Mathf.Max(busPeak, listenerMeter.Peak);
            if (busPressed && now - busPhaseStart > 0.15)
            {
                SendClick(busCue, false);
                busPressed = false;
            }
            var duration = busPhase == 2 || busPhase == 3
                ? UnityEngine.Mathf.Max(0.6f, sources[busCue].clip.length + 0.3f) : 0.6f;
            if (now - busPhaseStart < duration) return;
            mixPeaks[busPhase] = busPeak;
            if (busPhase < 4) StartBusPhase(busPhase + 1, now);
            else Finish();
            return;
        }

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
            SendClick(next, !pressed);
            if (!pressed)
            {
                pressed = true;
                switchTime = now + 0.2;
            }
            else
            {
                pressed = false;
                switchTime = now + UnityEngine.Mathf.Max(0.9f, sources[next].clip.length + 0.15f);
                next++;
            }
        }
        if (next < sources.Length || now < switchTime + 0.4) return;
        counts = System.Array.ConvertAll(cues, cue => cue.TriggerCount);
        threadPeaks = System.Array.ConvertAll(meters, meter => meter.Peak);
        for (int i = 0; i < peaks.Length; i++) peaks[i] = UnityEngine.Mathf.Max(peaks[i], threadPeaks[i]);
        basePassed = linked && System.Array.TrueForAll(rayHits, hit => hit) &&
            System.Array.TrueForAll(counts, count => count == 1) &&
            System.Array.TrueForAll(peaks, peak => peak > 0.00001f) &&
            musicAdvance > 0 && musicPeak > 0.00001f && listenerPeak > 0.00001f &&
            UnityEngine.AudioListener.volume > 0f && !UnityEngine.AudioListener.pause && errors.Count == 0;
        if (basePassed && hasControls) StartBusPhase(0, now);
        else Finish();
    }
    catch (System.Exception error)
    {
        UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new { passed = false, error = error.Message }));
        CleanUp();
    }
};
UnityEditor.EditorApplication.update += tick;
return true;
