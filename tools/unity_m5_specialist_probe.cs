if (!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != destination)
    throw new System.InvalidOperationException("The requested scene is not playing.");
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
var roots = System.Array.FindAll(scene.GetRootGameObjects(), item => item.name == targetName);
if (roots.Length != 1) throw new System.InvalidOperationException("Expected one target in the requested scene.");
var target = roots[0];
var started = UnityEditor.EditorApplication.timeSinceStartup;
var startY = target.transform.localPosition.y;
var oldPeak = startY;
bool loopReturned = false, loopRoseAgain = false;
var errors = new System.Collections.Generic.List<string>();
var source = target.GetComponent<UnityEngine.AudioSource>();
var particles = target.GetComponentInChildren<UnityEngine.ParticleSystem>();
var animation = target.GetComponent<UnityEngine.Animation>();
var renderer = target.GetComponent<UnityEngine.Renderer>();
int peakParticles = 0;
int peakSamples = 0;
int previousSamples = 0;
int wraps = 0;
float audioPeak = 0f;
bool played = false;
bool muteRestored = false;
bool clipLinked = false;
bool loopMatches = false;
bool groupMatches = false;
bool shaderColorMatched = false;
float low = 1f, high = 0f;
UnityEngine.Application.LogCallback capture = (message, stack, type) =>
{
    if (type == UnityEngine.LogType.Error || type == UnityEngine.LogType.Exception) errors.Add(message);
};
UnityEngine.Application.logMessageReceived += capture;
if (operation == "sound")
{
    if (source == null) throw new System.InvalidOperationException("The saved AudioSource is missing.");
    clipLinked = source.clip != null && UnityEditor.AssetDatabase.GetAssetPath(source.clip) == resource;
    loopMatches = source.loop == loop && UnityEngine.Mathf.Abs(source.volume - amount) < 0.001f;
    groupMatches = string.IsNullOrEmpty(mixerPath) ? source.outputAudioMixerGroup == null :
        source.outputAudioMixerGroup != null && source.outputAudioMixerGroup.name == groupName &&
        UnityEditor.AssetDatabase.GetAssetPath(source.outputAudioMixerGroup.audioMixer) == mixerPath;
    if (!source.playOnAwake) throw new System.InvalidOperationException("The configured playback trigger is missing.");
    // Replay the cue explicitly so the probe does not miss a short clip during domain reload.
    source.Play();
    played = source.isPlaying;
}
else if (operation == "particles")
{
    if (particles == null || particles.transform.parent != target.transform || particles.transform.localPosition.sqrMagnitude > 0.00001f)
        throw new System.InvalidOperationException("The saved particle effect is missing or not attached at the target.");
    particles.gameObject.SendMessage("EmitBurst", UnityEngine.SendMessageOptions.RequireReceiver);
}
else if (operation == "animation")
{
    var curve = UnityEditor.AnimationUtility.GetEditorCurve(animation.clip,
        UnityEditor.EditorCurveBinding.FloatCurve("", typeof(UnityEngine.Transform), "m_LocalPosition.y"));
    if (curve == null || !animation.playAutomatically)
        throw new System.InvalidOperationException("The saved clip binding or playback trigger is unavailable.");
    startY = curve.Evaluate(0);
    oldPeak = startY;
    animation.Stop();
    animation.Play();
}
else
{
    UnityEngine.ColorUtility.TryParseHtmlString(color, out var wanted);
    shaderColorMatched = renderer != null && renderer.sharedMaterial != null &&
        UnityEditor.AssetDatabase.GetAssetPath(renderer.sharedMaterial) == materialPath &&
        UnityEngine.ColorUtility.ToHtmlStringRGB(renderer.sharedMaterial.color) == UnityEngine.ColorUtility.ToHtmlStringRGB(wanted);
}
var sample = new float[64];
UnityEngine.RenderTexture pixelBuffer = operation == "shader" ? UnityEngine.RenderTexture.GetTemporary(8, 8, 0) : null;
UnityEngine.Texture2D pixelImage = operation == "shader" ? new UnityEngine.Texture2D(8, 8) : null;
UnityEditor.EditorApplication.CallbackFunction tick = null;
tick = () =>
{
    var elapsed = UnityEditor.EditorApplication.timeSinceStartup - started;
    if (operation == "sound")
    {
        played |= source.isPlaying;
        var samples = source.timeSamples;
        if (source.isPlaying && samples < previousSamples) wraps++;
        previousSamples = samples;
        peakSamples = UnityEngine.Mathf.Max(peakSamples, samples);
        if (source.isPlaying)
        {
            source.GetOutputData(sample, 0);
            foreach (var value in sample) audioPeak = UnityEngine.Mathf.Max(audioPeak, UnityEngine.Mathf.Abs(value));
        }
        if (elapsed > 0.4 && !muteRestored)
        {
            source.mute = true;
            if (source.mute)
            {
                source.mute = false;
                muteRestored = !source.mute;
            }
        }
    }
    else if (operation == "particles") peakParticles = UnityEngine.Mathf.Max(peakParticles, particles.particleCount);
    else if (operation == "animation")
    {
        var currentY = target.transform.localPosition.y;
        oldPeak = UnityEngine.Mathf.Max(oldPeak, currentY);
        if (loop && elapsed > amount * 0.65f && oldPeak > startY + distance * 0.7f &&
            currentY < startY + distance * 0.25f) loopReturned = true;
        if (loopReturned && currentY > startY + distance * 0.7f) loopRoseAgain = true;
    }
    else if (operation == "shader")
    {
        var previous = UnityEngine.RenderTexture.active;
        UnityEngine.Graphics.Blit(UnityEngine.Texture2D.whiteTexture, pixelBuffer, renderer.sharedMaterial);
        UnityEngine.RenderTexture.active = pixelBuffer;
        pixelImage.ReadPixels(new UnityEngine.Rect(0,0,8,8),0,0);
        var level = pixelImage.GetPixel(4,4).maxColorComponent;
        low = UnityEngine.Mathf.Min(low,level);
        high = UnityEngine.Mathf.Max(high,level);
        UnityEngine.RenderTexture.active = previous;
    }
    var duration = operation == "sound" ? source.clip.length + 0.35f :
        operation == "animation" ? amount * (loop ? 2f : 1f) + 0.25f : 1.4f;
    if (elapsed < duration) return;
    bool passed = false;
    if (operation == "sound") passed = clipLinked && loopMatches && groupMatches && played && peakSamples > 0 && muteRestored
        && (amount == 0f || audioPeak > 0.0001f) && (loop ? source.isPlaying && wraps > 0 : !source.isPlaying);
    else if (operation == "particles") passed = peakParticles >= (int)amount && particles.particleCount == 0;
    else if (operation == "animation") passed = animation.clip != null &&
        UnityEditor.AssetDatabase.GetAssetPath(animation.clip) == resource && oldPeak >= startY + distance * 0.75f &&
        (loop ? loopReturned && loopRoseAgain : !animation.isPlaying);
    else if (operation == "material") passed = shaderColorMatched;
    else if (operation == "shader") passed = shaderColorMatched && high - low > 0.05f;
    UnityEditor.EditorApplication.update -= tick;
    UnityEngine.Application.logMessageReceived -= capture;
    if (pixelBuffer != null) UnityEngine.RenderTexture.ReleaseTemporary(pixelBuffer);
    if (pixelImage != null) UnityEngine.Object.DestroyImmediate(pixelImage);
    UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
        passed = passed && errors.Count == 0, operation, clipLinked, loopMatches, groupMatches,
        played, peakSamples, wraps, audioPeak, muteRestored, peakParticles, peakY = oldPeak,
        startY, loopReturned, loopRoseAgain, shaderColorMatched, low, high, errors
    }));
};
UnityEditor.EditorApplication.update += tick;
return true;
