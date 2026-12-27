var plan = Newtonsoft.Json.Linq.JObject.Parse(planJson);
if (!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != destination)
    throw new System.InvalidOperationException("Wrong scene or Play Mode state.");
var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var roots = scene.GetRootGameObjects();
var follower = System.Array.Find(roots, item => item.name == (string)plan["prototype"]);
var target = System.Array.Find(roots, item => item.name == (string)plan["target"]);
if (follower == null || target == null)
    throw new System.InvalidOperationException("The planned follower or target is missing.");
var script = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>((string)plan["script"]);
var type = script == null ? null : script.GetClass();
var components = type == null ? new UnityEngine.Component[0] : follower.GetComponents(type);
bool linked = components.Length == 1 &&
    new UnityEditor.SerializedObject(components[0]).FindProperty((string)plan["reference_field"])?.objectReferenceValue == target;
float stop = (float)plan["stop_distance"];
float speed = (float)plan["speed"];
float beforeProbe = UnityEngine.Vector3.Distance(follower.transform.position, target.transform.position);
var initialPosition = new UnityEngine.Vector3((float)plan["position"][0], (float)plan["position"][1], (float)plan["position"][2]);
float expectedInitial = UnityEngine.Vector3.Distance(
    initialPosition,
    new UnityEngine.Vector3((float)plan["target_position"][0], (float)plan["target_position"][1], (float)plan["target_position"][2]));
// Reposition only the runtime test instance if execution advanced before the probe attached.
bool restartedForMeasurement = beforeProbe < expectedInitial - 0.1f;
if (restartedForMeasurement) follower.transform.position = initialPosition;
float initial = UnityEngine.Vector3.Distance(follower.transform.position, target.transform.position);
float minimum = initial;
float previousDistance = initial;
float previousTime = UnityEngine.Time.time;
float travelMeters = 0f, travelSeconds = 0f;
var targetStart = target.transform.position;
var start = UnityEngine.Time.time;
float nearSince = -1f;
var nearPosition = follower.transform.position;
float maxStationaryDrift = 0f;
var errors = new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback log = (message, stack, kind) => {
    if (kind == UnityEngine.LogType.Error || kind == UnityEngine.LogType.Exception) errors.Add(message);
};
UnityEngine.Application.logMessageReceived += log;
UnityEditor.EditorApplication.CallbackFunction tick = null;
tick = () =>
{
    float elapsed = UnityEngine.Time.time - start;
    float distance = UnityEngine.Vector3.Distance(follower.transform.position, target.transform.position);
    minimum = UnityEngine.Mathf.Min(minimum, distance);
    float deltaTime = UnityEngine.Time.time - previousTime;
    if (distance > stop + 0.18f && previousDistance > distance && deltaTime > 0)
    {
        travelMeters += previousDistance - distance;
        travelSeconds += deltaTime;
    }
    previousTime = UnityEngine.Time.time;
    previousDistance = distance;
    if (UnityEngine.Mathf.Abs(distance - stop) <= 0.18f)
    {
        if (nearSince < 0 || UnityEngine.Vector3.Distance(nearPosition, follower.transform.position) > 0.02f)
        {
            nearSince = UnityEngine.Time.time;
            nearPosition = follower.transform.position;
            maxStationaryDrift = 0f;
        }
        maxStationaryDrift = UnityEngine.Mathf.Max(maxStationaryDrift,
            UnityEngine.Vector3.Distance(nearPosition, follower.transform.position));
    }
    else nearSince = -1f;
    bool stationaryTarget = UnityEngine.Vector3.Distance(targetStart, target.transform.position) < 0.02f;
    bool stopped = nearSince >= 0f && UnityEngine.Time.time - nearSince >= 0.6f;
    bool moved = initial - minimum > 0.3f;
    float measuredSpeed = travelSeconds > 0 ? travelMeters / travelSeconds : 0f;
    bool speedVerified = travelMeters > 0.2f && UnityEngine.Mathf.Abs(measuredSpeed - speed) <= speed * 0.2f;
    bool passed = linked && moved && speedVerified && stopped && minimum >= stop - 0.18f && stationaryTarget && errors.Count == 0;
    float timeout = (expectedInitial - stop) / speed + 3f;
    if (!passed && elapsed < timeout) return;
    UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
        passed, linked, initial, expectedInitial, minimum, finalDistance = distance, stopDistance = stop,
        stationaryTarget, moved, stopped, maxStationaryDrift, measuredSpeed, speedVerified, beforeProbe, restartedForMeasurement, elapsed, errors }));
    UnityEditor.EditorApplication.update -= tick;
    UnityEngine.Application.logMessageReceived -= log;
};
UnityEditor.EditorApplication.update += tick;
return true;
