if (!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != destination)
    throw new System.InvalidOperationException("Wrong gameplay scene.");
var player = UnityEngine.GameObject.Find("Player");
var body = player.GetComponent<UnityEngine.Rigidbody2D>();
var motor = player.GetComponent<ModuForge.Gameplay.Character.HorizontalMotor2D>();
var run = UnityEngine.GameObject.Find("Run").GetComponent<ModuForge.Gameplay.Prototype.PrototypeRun>();
var document = UnityEngine.GameObject.Find("HUD").GetComponent<UnityEngine.UIElements.UIDocument>();
var terminal = UnityEngine.GameObject.Find("Activation");
var terminalVisual = terminal.GetComponentInChildren<UnityEngine.SpriteRenderer>();
var originalTerminalColor = terminalVisual.color;
var pickup = UnityEngine.GameObject.Find("Pickup");
var exit = UnityEngine.GameObject.Find("Exit");
var hazard = UnityEngine.GameObject.Find("Hazard");
var boost = UnityEngine.GameObject.Find("Timed Modifier");
var slow = UnityEngine.GameObject.Find("Zone Modifier");
var boostConfig = boost.GetComponent<ModuForge.Gameplay.Character.PrototypeSpeedZone2D>();
var slowConfig = slow.GetComponent<ModuForge.Gameplay.Character.PrototypeSpeedZone2D>();
var playerVisual = player.GetComponentInChildren<UnityEngine.SpriteRenderer>();
var boostVisual = boost.GetComponentInChildren<UnityEngine.SpriteRenderer>();
var slowVisual = slow.GetComponentInChildren<UnityEngine.SpriteRenderer>();
var pickupVisual = pickup.GetComponentInChildren<UnityEngine.SpriteRenderer>();
bool shapeCues = boostVisual != null && slowVisual != null && pickupVisual != null &&
    UnityEngine.Mathf.Abs(UnityEngine.Mathf.DeltaAngle(boostVisual.transform.localEulerAngles.z, 45f)) < 1f &&
    slowVisual.size.x > slowVisual.size.y * 3f && terminalVisual.size.y > terminalVisual.size.x * 1.4f &&
    pickupVisual.transform.localScale.x < terminalVisual.size.y;
var originalPlayerColor = playerVisual.color;
var settings = UnityEngine.InputSystem.InputSystem.settings;
var previousRouting = settings.editorInputBehaviorInPlayMode;
var previousBackground = settings.backgroundBehavior;
settings.editorInputBehaviorInPlayMode = UnityEngine.InputSystem.InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
settings.backgroundBehavior = UnityEngine.InputSystem.InputSettings.BackgroundBehavior.IgnoreFocus;
var keyboardDevice = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Keyboard>();
var keyR = UnityEngine.InputSystem.Key.R;
var keyE = UnityEngine.InputSystem.Key.E;
var keyLeft = UnityEngine.InputSystem.Key.LeftArrow;
var keyRight = UnityEngine.InputSystem.Key.RightArrow;
var keyJump = UnityEngine.InputSystem.Key.Space;
var initial = UnityEngine.GameObject.Find("Spawn").transform.position;
var errors = new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback log = (message, stack, type) =>
{
    if ((type == UnityEngine.LogType.Error || type == UnityEngine.LogType.Exception ||
         type == UnityEngine.LogType.Assert) && errors.Count < 10) errors.Add(message);
};
UnityEngine.Application.logMessageReceived += log;
void Input(params UnityEngine.InputSystem.Key[] keys) =>
    UnityEngine.InputSystem.InputSystem.QueueStateEvent(keyboardDevice,
        new UnityEngine.InputSystem.LowLevel.KeyboardState(keys));
void Place(UnityEngine.GameObject target, float? y = null)
{
    Input();
    body.linearVelocity = UnityEngine.Vector2.zero;
    body.position = new UnityEngine.Vector2(target.transform.position.x, y ?? 0.78f);
    UnityEngine.Physics2D.SyncTransforms();
}
string Label(string name)
{
    var element = UnityEngine.UIElements.UQueryExtensions.Q<UnityEngine.UIElements.Label>(document.rootVisualElement, name);
    return element == null ? "" : element.text;
}
bool Feedback(string text) => run.Feedback.Contains(text) && Label("action-feedback").Contains(text);
bool Status(string text) => run.Status.Contains(text) && Label("modifier-status").Contains(text);
bool HasOverlay(string title)
{
    var screen = UnityEngine.UIElements.UQueryExtensions.Q(document.rootVisualElement, "moduforge-run-screen");
    return screen != null && UnityEngine.UIElements.UQueryExtensions.Query<UnityEngine.UIElements.Label>(screen)
        .ToList().Exists(label => label.text == title && label.resolvedStyle.display != UnityEngine.UIElements.DisplayStyle.None);
}
bool Counter(int count)
{
    var screen = UnityEngine.UIElements.UQueryExtensions.Q(document.rootVisualElement, "moduforge-run-screen");
    var bar = screen == null ? null : UnityEngine.UIElements.UQueryExtensions.Q<UnityEngine.UIElements.ProgressBar>(screen);
    return run.Pickups == count && bar != null && UnityEngine.Mathf.Abs(bar.value - (float)count / run.RequiredPickups) < 0.01f;
}
bool ResetObserved() => run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Playing && run.Pickups == 0 &&
    run.Activations == 0 && run.Status == "" && UnityEngine.Mathf.Abs(motor.SpeedMultiplier - 1f) < 0.001f &&
    UnityEngine.Mathf.Abs(body.position.x - initial.x) < 0.4f;
bool movement = false, jump = false, collected = false, activated = false, exitLocked = false;
bool activationLocked = false, lockedFeedback = false, victory = false, failure = false;
bool restartVictory = false, restartFailure = false, pickupHud = false, activationHud = false, resetHud = false;
bool boostApplied = false, boostSpeed = false, boostExpired = false, boostConsumed = false;
bool slowApplied = false, slowSpeed = false, slowExited = false, pickupEffect = false, landingCue = false;
bool activationVisual = false, keyboard = false, statusText = false;
float baseSpeed = 0, peakBoost = 0, measuredSlow = 0, jumpStart = 0, moveStart = 0;
float boostAt = 0, phaseAt = UnityEngine.Time.time;
var phase = "ready";
var deadline = UnityEditor.EditorApplication.timeSinceStartup + 35;
UnityEditor.EditorApplication.CallbackFunction tick = null;
void Step(string next) { phase = next; phaseAt = UnityEngine.Time.time; }
void Cleanup()
{
    UnityEngine.Application.logMessageReceived -= log;
    UnityEditor.EditorApplication.update -= tick;
    UnityEngine.InputSystem.InputSystem.RemoveDevice(keyboardDevice);
    settings.editorInputBehaviorInPlayMode = previousRouting;
    settings.backgroundBehavior = previousBackground;
}
void Finish(string error)
{
    var passed = string.IsNullOrEmpty(error) && errors.Count == 0 &&
        movement && jump && collected && activated && exitLocked && activationLocked && lockedFeedback &&
        victory && failure && restartVictory && restartFailure && pickupHud && activationHud && resetHud &&
        boostApplied && boostSpeed && boostExpired && boostConsumed && slowApplied && slowSpeed && slowExited &&
        pickupEffect && landingCue && activationVisual && keyboard && statusText && shapeCues;
    UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new {
        passed, error, phase, movement, jump, collected, activated, exitLocked, activationLocked, lockedFeedback,
        victory, failure, restartVictory, restartFailure, pickupHud, activationHud, resetHud,
        boostApplied, boostSpeed, boostExpired, boostConsumed, slowApplied, slowSpeed, slowExited,
        pickupEffect, landingCue, activationVisual, keyboard, statusText, shapeCues, baseSpeed, peakBoost, measuredSlow,
        errors, playerPosition = body.position.ToString(), pickups = run.Pickups, activations = run.Activations,
        feedback = run.Feedback, status = run.Status
    }));
    Cleanup();
}
tick = () =>
{
    if (!UnityEngine.Application.isPlaying) { Cleanup(); return; }
    try
    {
        if (UnityEditor.EditorApplication.timeSinceStartup > deadline) { Finish("Timed out in " + phase); return; }
        float elapsed = UnityEngine.Time.time - phaseAt;
        switch (phase)
        {
            case "ready":
                Input(keyR); Step("begin"); break;
            case "begin":
                if (run.Phase != ModuForge.Gameplay.Prototype.RunPhase.Playing) break;
                Input(); keyboard = true; Step("settle"); break;
            case "settle":
                if (elapsed < 0.4f) break;
                moveStart = body.position.x;
                Input(keyLeft); Step("move"); break;
            case "move":
                baseSpeed = UnityEngine.Mathf.Max(baseSpeed, UnityEngine.Mathf.Abs(body.linearVelocityX));
                if (moveStart - body.position.x < 0.35f || baseSpeed < motor.MaximumSpeed * 0.85f) break;
                movement = true; Input(); Step("jump settle"); break;
            case "jump settle":
                if (elapsed < 0.25f) break;
                jumpStart = body.position.y; Input(keyJump); Step("jump"); break;
            case "jump":
                if (body.position.y - jumpStart < 0.35f) break;
                jump = true; Input(); Step("landing"); break;
            case "landing":
                if (!Feedback("Landed") || UnityEngine.Mathf.Abs(body.position.y - jumpStart) > 0.2f) break;
                landingCue = true; Place(terminal); Step("activation approach"); break;
            case "activation approach":
                if (elapsed < 0.15f) break;
                Input(keyE); Step("activation locked"); break;
            case "activation locked":
                if (!Feedback("Activation locked")) break;
                activationLocked = run.Activations == 0;
                Place(exit); Step("exit locked"); break;
            case "exit locked":
                if (!Feedback("Exit locked")) break;
                exitLocked = run.Phase == ModuForge.Gameplay.Prototype.RunPhase.Playing;
                lockedFeedback = activationLocked && exitLocked;
                Place(boost); Step("boost"); break;
            case "boost":
                if (UnityEngine.Mathf.Abs(motor.SpeedMultiplier - boostConfig.Multiplier) > 0.001f || !Status(boostConfig.StatusLabel)) break;
                boostApplied = true; boostAt = UnityEngine.Time.time;
                boostConsumed = !boost.transform.Find("Visual").gameObject.activeSelf;
                statusText = true; Input(keyLeft); Step("boost motion"); break;
            case "boost motion":
                peakBoost = UnityEngine.Mathf.Max(peakBoost, UnityEngine.Mathf.Abs(body.linearVelocityX));
                if (peakBoost < motor.MaximumSpeed * boostConfig.Multiplier * 0.85f) break;
                boostSpeed = peakBoost > baseSpeed * 1.10f;
                Place(boost); Step("boost reentry"); break;
            case "boost reentry":
                if (elapsed < 0.14f) break;
                Place(UnityEngine.GameObject.Find("Spawn")); Step("boost expiry"); break;
            case "boost expiry":
                if (UnityEngine.Mathf.Abs(motor.SpeedMultiplier - 1f) > 0.001f || run.Status != "") break;
                boostExpired = UnityEngine.Mathf.Abs(UnityEngine.Time.time - boostAt - boostConfig.Duration) < 0.3f;
                Place(slow); Step("slow"); break;
            case "slow":
                if (UnityEngine.Mathf.Abs(motor.SpeedMultiplier - slowConfig.Multiplier) > 0.001f || !Status(slowConfig.StatusLabel)) break;
                slowApplied = true; statusText &= true;
                Input(keyRight); Step("slow motion"); break;
            case "slow motion":
                measuredSlow = UnityEngine.Mathf.Max(measuredSlow, UnityEngine.Mathf.Abs(body.linearVelocityX));
                if (elapsed < 0.20f) break;
                slowSpeed = measuredSlow > 0.1f && measuredSlow < baseSpeed * 0.9f &&
                    UnityEngine.Mathf.Abs(measuredSlow - motor.MaximumSpeed * slowConfig.Multiplier) < 0.6f;
                Place(UnityEngine.GameObject.Find("Spawn")); Step("slow exit"); break;
            case "slow exit":
                if (UnityEngine.Mathf.Abs(motor.SpeedMultiplier - 1f) > 0.001f || run.Status != "") break;
                slowExited = true; Place(pickup); Step("pickup"); break;
            case "pickup":
                if (run.Pickups != 1) break;
                collected = !pickup.transform.Find("Pickup Visual").gameObject.activeSelf;
                pickupHud = Counter(1);
                pickupEffect |= playerVisual.color != originalPlayerColor;
                if (!pickupEffect && elapsed < 0.35f) break;
                Place(terminal); Step("terminal approach"); break;
            case "terminal approach":
                if (elapsed < 0.15f) break;
                Input(keyE); Step("activate"); break;
            case "activate":
                if (run.Activations != 1) break;
                activated = true;
                activationHud = Label("objective-status").Contains("1 / 1") && Feedback("Activated");
                if (terminalVisual.color == originalTerminalColor) break;
                activationVisual = true; Place(exit); Step("victory"); break;
            case "victory":
                if (run.Phase != ModuForge.Gameplay.Prototype.RunPhase.Victory || !HasOverlay("Victory")) break;
                victory = true; Input(keyR); Step("restart victory"); break;
            case "restart victory":
                if (!ResetObserved()) break;
                restartVictory = true; resetHud = Counter(0) && Label("objective-status").Contains("0 / 1") && Feedback("Restarted");
                Input(); Place(hazard, hazard.transform.position.y); Step("failure"); break;
            case "failure":
                if (run.Phase != ModuForge.Gameplay.Prototype.RunPhase.Failure || !HasOverlay("Try again")) break;
                failure = true; Input(keyR); Step("restart failure"); break;
            case "restart failure":
                if (!ResetObserved()) break;
                restartFailure = true;
                resetHud &= Counter(0) && Label("objective-status").Contains("0 / 1");
                Input(); Finish(""); break;
        }
    }
    catch (System.Exception error) { Finish(error.ToString()); }
};
UnityEditor.EditorApplication.update += tick;
return true;
