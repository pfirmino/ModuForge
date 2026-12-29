if (!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != destination)
    throw new System.InvalidOperationException("The expected disposable scene is not playing.");
var actor = UnityEngine.GameObject.Find("Player");
var camera = UnityEngine.Camera.main;
var run = UnityEngine.GameObject.Find("Run").GetComponent<ModuForge.Gameplay.Prototype.PrototypeRun>();
var document = UnityEngine.GameObject.Find("HUD").GetComponent<UnityEngine.UIElements.UIDocument>();
var screen = UnityEngine.UIElements.UQueryExtensions.Q(document.rootVisualElement, "moduforge-run-screen");
if (screen == null) throw new System.InvalidOperationException("The shared run screen was not built.");
var testSettings = UnityEngine.InputSystem.InputSystem.settings;
var previousRouting = testSettings.editorInputBehaviorInPlayMode;
var previousBackground = testSettings.backgroundBehavior;
testSettings.editorInputBehaviorInPlayMode =
    UnityEngine.InputSystem.InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
testSettings.backgroundBehavior = UnityEngine.InputSystem.InputSettings.BackgroundBehavior.IgnoreFocus;
var keyboard = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Keyboard>();
var mouse = twoD ? null : UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Mouse>();
var flashTarget = twoD ? actor.GetComponentInChildren<UnityEngine.SpriteRenderer>() : null;
var originalColor = twoD ? flashTarget.color : UnityEngine.Color.clear;
var burst = twoD ? null : UnityEngine.GameObject.Find("Pickup Effect").GetComponent<UnityEngine.ParticleSystem>();
var start = actor.transform.position;
var cameraStart = camera.transform.position;
var startFrame = UnityEngine.Time.frameCount;
var rigAnimator=actor.GetComponentInChildren<UnityEngine.Animator>();
var rigStates=new System.Collections.Generic.HashSet<string>();
var deadline = UnityEditor.EditorApplication.timeSinceStartup + 24 + watchSeconds * 3;
var errors = new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback log = (message, stack, kind) =>
{
    if ((kind == UnityEngine.LogType.Error || kind == UnityEngine.LogType.Exception ||
         kind == UnityEngine.LogType.Assert) && errors.Count < 8) errors.Add(message);
};
UnityEditor.SessionState.EraseString(key);
void Input(params UnityEngine.InputSystem.Key[] keys) =>
    UnityEngine.InputSystem.InputSystem.QueueStateEvent(keyboard, new UnityEngine.InputSystem.LowLevel.KeyboardState(keys));
void Click(string label)
{
    foreach (var button in UnityEngine.UIElements.UQueryExtensions.Query<UnityEngine.UIElements.Button>(screen).ToList())
    {
        if (button.text != label || button.resolvedStyle.display == UnityEngine.UIElements.DisplayStyle.None) continue;
        using var submit = UnityEngine.UIElements.NavigationSubmitEvent.GetPooled();
        submit.target = button;
        button.SendEvent(submit);
        return;
    }
    throw new System.InvalidOperationException("Missing visible button " + label);
}
var phase = "begin";
var elapsedAt = UnityEditor.EditorApplication.timeSinceStartup;
float groundedY = start.y, jumpHeight = 0f, distance = 0f;
var pausePosition = start;
var initialHeading = 0f;
var initialOrbitPosition = UnityEngine.Vector3.zero;
float orbitDegrees = 0f;
bool orbitVerified = twoD, effectVerified = false, effectReset = false;
void Look(float horizontal) => UnityEngine.InputSystem.InputSystem.QueueDeltaStateEvent(
    mouse.delta, new UnityEngine.Vector2(horizontal, 0f));
bool moved = false, cameraFollowed = false, paused = false, resumed = false;
bool jumped = false, cleared = false, pickup = false, hudUpdated = false;
bool victory = false, restarted = false, failed = false, restartedAfterFailure = false;
var drive = twoD ? UnityEngine.InputSystem.Key.D : UnityEngine.InputSystem.Key.W;
bool ResetObserved(UnityEngine.Vector3 position) =>
    run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Playing && run.Pickups == 0 &&
    UnityEngine.Vector3.Distance(position, start) < 0.4f;
float Progress(UnityEngine.Vector3 position) => twoD ? position.x : position.z;
UnityEditor.EditorApplication.CallbackFunction tick = null;
void Cleanup()
{
    UnityEngine.Application.logMessageReceived -= log;
    UnityEditor.EditorApplication.update -= tick;
    UnityEngine.InputSystem.InputSystem.RemoveDevice(keyboard);
    if (mouse != null) UnityEngine.InputSystem.InputSystem.RemoveDevice(mouse);
    testSettings.editorInputBehaviorInPlayMode = previousRouting;
    testSettings.backgroundBehavior = previousBackground;
}
void Finish(string error)
{
    var passed = string.IsNullOrEmpty(error) && errors.Count == 0 && moved && jumped && cleared && cameraFollowed &&
        pickup && hudUpdated && orbitVerified && effectVerified && effectReset && paused && resumed && victory && restarted && failed && restartedAfterFailure;
    UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
        passed, error, phase, frames = UnityEngine.Time.frameCount - startFrame,
        moved, jumped, cleared, cameraFollowed, orbitVerified, orbitDegrees, pickup, effectVerified, effectReset, hudUpdated, paused, resumed, victory,
        restarted, failed, restartedAfterFailure, jumpHeight, distance, rigStates, errors, position = actor.transform.position.ToString()
    }));
    Cleanup();
}
tick = () =>
{
    if (!UnityEngine.Application.isPlaying)
    {
        Cleanup();
        return;
    }
    try
    {
        var now = UnityEditor.EditorApplication.timeSinceStartup;
        if(rigAnimator!=null && rigAnimator.runtimeAnimatorController!=null)
            foreach(var name in new[]{"Idle","Walk","Run","Jump"})
                if(rigAnimator.GetCurrentAnimatorStateInfo(0).IsName(name))rigStates.Add(name);
        var position = actor.transform.position;
        if (now > deadline) { Finish("Timed out waiting for " + phase); return; }
        if (phase == "begin" && now - elapsedAt > 0.35 + watchSeconds)
        {
            Click("Play");
            phase = "settle";
            elapsedAt = now;
        }
        else if (phase == "settle" && run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Playing && now - elapsedAt > 0.50)
        {
            groundedY = position.y;
            if (twoD)
            {
                Input(drive);
                phase = "move";
            }
            else
            {
                initialHeading = camera.transform.eulerAngles.y;
                initialOrbitPosition = camera.transform.position;
                Look(180f);
                phase = "orbit";
            }
        }
        else if (phase == "orbit" && UnityEngine.Mathf.Abs(
            UnityEngine.Mathf.DeltaAngle(initialHeading, camera.transform.eulerAngles.y)) > 15f)
        {
            orbitDegrees = UnityEngine.Mathf.Abs(UnityEngine.Mathf.DeltaAngle(initialHeading, camera.transform.eulerAngles.y));
            orbitVerified = UnityEngine.Vector3.Distance(camera.transform.position, initialOrbitPosition) > 0.75f &&
                UnityEngine.Vector3.Distance(position, start) < 0.4f;
            Look(-180f);
            phase = "restore orbit";
        }
        else if (phase == "restore orbit" && UnityEngine.Mathf.Abs(
            UnityEngine.Mathf.DeltaAngle(initialHeading, camera.transform.eulerAngles.y)) < 1f)
        {
            Input(drive);
            phase = "move";
        }
        else if (phase == "move" && Progress(position) > -4.35f)
        {
            moved = true;
            Input(UnityEngine.InputSystem.Key.Escape);
            phase = "pause";
        }
        else if (phase == "pause" && run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Paused)
        {
            Input();
            pausePosition = position;
            elapsedAt = now;
            phase = "pause hold";
        }
        else if (phase == "pause hold" && now - elapsedAt > 0.25)
        {
            paused = UnityEngine.Time.timeScale == 0f && (pausePosition - position).sqrMagnitude < 0.0001f;
            Click("Resume");
            phase = "resume";
        }
        else if (phase == "resume" && run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Playing)
        {
            resumed = UnityEngine.Time.timeScale > 0f;
            Input(drive);
            phase = "approach";
        }
        else if (phase == "approach" && Progress(position) > -2.45f)
        {
            Input(drive, UnityEngine.InputSystem.Key.Space);
            phase = "jump";
            elapsedAt = now;
        }
        if (phase == "jump" || phase == "advance")
        {
            jumpHeight = UnityEngine.Mathf.Max(jumpHeight, position.y - groundedY);
            jumped |= jumpHeight > 0.65f;
            cleared |= Progress(position) > -0.57f && jumped;
            cameraFollowed |= Progress(camera.transform.position) > Progress(cameraStart) + 0.6f;
            distance = UnityEngine.Mathf.Max(distance, Progress(position) - Progress(start));
            pickup |= run.Pickups == 1;
            bool effectActive = twoD ? flashTarget.color != originalColor : burst.particleCount > 0;
            effectVerified |= pickup && effectActive;
            var bar = UnityEngine.UIElements.UQueryExtensions.Q<UnityEngine.UIElements.ProgressBar>(screen);
            hudUpdated |= pickup && bar != null && bar.value > 0.99f;
            if (phase == "jump" && now - elapsedAt > 0.28)
            {
                Input(drive);
                phase = "advance";
            }
            if (run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Victory)
            {
                victory = true;
                Input();
                elapsedAt = now;
                phase = "winning reset";
            }
        }
        if (phase == "winning reset" && now - elapsedAt > 0.15 + watchSeconds)
        {
            Click("Restart");
            phase = "verify win reset";
        }
        else if (phase == "verify win reset" && ResetObserved(position))
        {
            restarted = true;
            elapsedAt = now;
            phase = "verify effect resets";
        }
        else if (phase == "verify effect resets" && (twoD ? flashTarget.color == originalColor : burst.particleCount == 0))
        {
            effectReset = true;
            elapsedAt = now;
            phase = "hazard approach";
        }
        else if (phase == "hazard approach" && now - elapsedAt > 0.35)
        {
            Input(UnityEngine.InputSystem.Key.A);
            phase = "approach edge";
        }
        else if (phase == "approach edge" && position.x < (twoD ? -8.75f : -4.75f))
        {
            Input();
            phase = "falling";
        }
        if (phase == "falling" && run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Failure)
        {
            failed = true;
            elapsedAt = now;
            phase = "failure reset";
        }
        else if (phase == "failure reset" && now - elapsedAt > 0.15 + watchSeconds)
        {
            Click("Restart");
            phase = "verify failure reset";
        }
        else if (phase == "verify failure reset" && ResetObserved(position))
        {
            restartedAfterFailure = true;
            phase = "complete";
            Finish("");
        }
    }
    catch (System.Exception error) { Finish(error.Message); }
};
UnityEngine.Application.logMessageReceived += log;
UnityEditor.EditorApplication.update += tick;
return new { armed = true };
