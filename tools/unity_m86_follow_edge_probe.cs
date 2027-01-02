// Independent runtime probe. It mutates only the disposable Play Mode instance.
var plan = Newtonsoft.Json.Linq.JObject.Parse(planJson);
if (!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != destination)
    throw new System.InvalidOperationException("Wrong scene or Play Mode state.");
var roots = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();
var follower = System.Array.Find(roots, item => item.name == (string)plan["prototype"]);
var target = System.Array.Find(roots, item => item.name == (string)plan["target"]);
var script = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>((string)plan["script"]);
var behavior = follower == null || script == null ? null : follower.GetComponent(script.GetClass()) as UnityEngine.Behaviour;
if (behavior == null || target == null) throw new System.InvalidOperationException("Expected the verified follow component and target.");
var reference = (string)plan["reference_field"];
var stop = (float)plan["stop_distance"];
var originalCapture = UnityEngine.Time.captureDeltaTime;
var targetPosition = target.transform.position;
var originalPosition = new UnityEngine.Vector3((float)plan["position"][0], (float)plan["position"][1], (float)plan["position"][2]);
void SetTarget(UnityEngine.GameObject value)
{
    var serialized = new UnityEditor.SerializedObject(behavior);
    serialized.FindProperty(reference).objectReferenceValue = value;
    serialized.ApplyModifiedPropertiesWithoutUndo();
}
var errors = new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback log = (message, stack, kind) => {
    if (kind == UnityEngine.LogType.Error || kind == UnityEngine.LogType.Exception) errors.Add(message);
};
UnityEngine.Application.logMessageReceived += log;
int phase = 0;
int startFrame = UnityEngine.Time.frameCount;
var phasePosition = originalPosition;
float missingDrift = 0f, insideDrift = 0f, minimum = float.MaxValue, finalDistance = 0f, maximumDelta = 0f;
SetTarget(null);
follower.transform.position = phasePosition;
UnityEditor.EditorApplication.CallbackFunction tick = null;
tick = () => {
    if (phase != 2 && UnityEngine.Time.frameCount < startFrame + 2) return;
    if (phase == 2 && UnityEngine.Time.frameCount <= startFrame) return;
    if (phase == 0)
    {
        missingDrift = UnityEngine.Vector3.Distance(follower.transform.position, phasePosition);
        SetTarget(target);
        phasePosition = targetPosition - UnityEngine.Vector3.right * (stop * 0.5f);
        follower.transform.position = phasePosition;
        startFrame = UnityEngine.Time.frameCount;
        phase = 1;
        return;
    }
    if (phase == 1)
    {
        insideDrift = UnityEngine.Vector3.Distance(follower.transform.position, phasePosition);
        // The next two actual game frames have a deliberately large delta.
        UnityEngine.Time.captureDeltaTime = 0.25f;
        follower.transform.position = targetPosition - UnityEngine.Vector3.right * (stop + 0.1f);
        startFrame = UnityEngine.Time.frameCount;
        phase = 2;
        return;
    }
    maximumDelta = UnityEngine.Mathf.Max(maximumDelta, UnityEngine.Time.deltaTime);
    finalDistance = UnityEngine.Vector3.Distance(follower.transform.position, target.transform.position);
    minimum = UnityEngine.Mathf.Min(minimum, finalDistance);
    if (UnityEngine.Time.frameCount < startFrame + 2) return;
    bool stationaryTarget = UnityEngine.Vector3.Distance(target.transform.position, targetPosition) <= 0.001f;
    bool missingTargetSafe = missingDrift <= 0.001f;
    bool insideRadiusSafe = insideDrift <= 0.001f;
    bool largeTimestepObserved = maximumDelta >= 0.20f;
    bool noOvershoot = minimum >= stop - 0.001f && UnityEngine.Mathf.Abs(finalDistance - stop) <= 0.001f;
    bool passed = missingTargetSafe && insideRadiusSafe && largeTimestepObserved && noOvershoot && stationaryTarget && errors.Count == 0;
    UnityEngine.Time.captureDeltaTime = originalCapture;
    UnityEngine.Application.logMessageReceived -= log;
    UnityEditor.EditorApplication.update -= tick;
    UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
        passed, missingTargetSafe, insideRadiusSafe, largeTimestepObserved, noOvershoot, stationaryTarget,
        missingDrift, insideDrift, maximumDelta, minimum, finalDistance, stopDistance = stop, errors }));
};
UnityEditor.EditorApplication.update += tick;
return true;
