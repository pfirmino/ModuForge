using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.PackageManager;
using UnityEditor.PackageManager.Requests;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UIElements;

public static class LibraryProbe
{
    private static AddAndRemoveRequest pending;
    private static string Output => Environment.GetEnvironmentVariable("MODUFORGE_LIBRARY_EVIDENCE");
    private const BindingFlags Flags = BindingFlags.NonPublic | BindingFlags.Instance;
    private static readonly System.Collections.Generic.List<GameObject> Objects = new();

    public static void Install()
    {
        var paths = File.ReadAllLines(Path.Combine(Output, "package-paths.txt"));
        pending = Client.AddAndRemove(paths.Select(path => "file:" + path).ToArray(), Array.Empty<string>());
        EditorApplication.update += Poll;
    }

    private static void Poll()
    {
        if (!pending.IsCompleted) return;
        EditorApplication.update -= Poll;
        if (pending.Status != StatusCode.Success) Debug.LogError(pending.Error.message);
        EditorApplication.Exit(pending.Status == StatusCode.Success ? 0 : 1);
    }

    private static GameObject Make(string name)
    {
        var obj = new GameObject(name);
        Objects.Add(obj);
        return obj;
    }

    private static Component Attach(GameObject obj, string assembly, string name, string packageName)
    {
        var type = Type.GetType(assembly + "." + name + ", " + assembly, true);
        var package = UnityEditor.PackageManager.PackageInfo.FindForAssembly(type.Assembly);
        Check(package != null && package.name == packageName && package.source == PackageSource.Local, packageName);
        return obj.AddComponent(type);
    }

    private static void Call(Component target, string method, params object[] args) =>
        target.GetType().GetMethod(method, BindingFlags.Public | Flags).Invoke(target, args);

    private static void Check(bool pass, string name)
    {
        if (!pass) throw new InvalidOperationException("Check failed: " + name);
        File.AppendAllText(Path.Combine(Output, "checks.txt"), name + "\n");
    }

    public static void Verify()
    {
        var mode = Physics2D.simulationMode;
        PanelSettings panel = null;
        int exit = 0;
        try
        {
            Attach(Make("motor"), "ModuForge.Gameplay.Character", "HorizontalMotor2D", "com.moduforge.gameplay.character");
            var platform = Make("platform");
            var body = platform.AddComponent<Rigidbody2D>();
            body.bodyType = RigidbodyType2D.Kinematic;
            var shuttle = Attach(platform, "ModuForge.Gameplay.Platforms2D", "ShuttlePlatform2D", "com.moduforge.gameplay.platforms2d");
            Physics2D.simulationMode = SimulationMode2D.Script;
            Call(shuttle, "OnEnable");
            Call(shuttle, "FixedUpdate");
            Physics2D.Simulate(Time.fixedDeltaTime);
            Check(body.position.x > 0 && Mathf.Abs(body.position.y) < 0.0001f, "platform simulated movement");

            var sensor = Attach(Make("sensor"), "ModuForge.Gameplay.Interactables3D", "TriggerOccupancy3D", "com.moduforge.gameplay.interactables3d");
            int entry = 0, leave = 0;
            ((UnityEvent)sensor.GetType().GetField("firstEntered", Flags).GetValue(sensor)).AddListener(() => entry++);
            ((UnityEvent)sensor.GetType().GetField("lastExited", Flags).GetValue(sensor)).AddListener(() => leave++);
            var first = Make("first").AddComponent<BoxCollider>();
            var second = Make("second").AddComponent<BoxCollider>();
            Call(sensor, "OnTriggerEnter", first);
            Call(sensor, "OnTriggerEnter", second);
            Call(sensor, "OnTriggerExit", first);
            Check(entry == 1 && leave == 0, "trigger retains remaining occupant");
            Call(sensor, "OnTriggerExit", second);
            Check(leave == 1, "trigger sends final exit");

            var sprite = Make("sprite");
            var renderer = sprite.AddComponent<SpriteRenderer>();
            renderer.color = Color.red;
            var flash = Attach(sprite, "ModuForge.Effects.SpriteFlash", "SpriteFlash2D", "com.moduforge.effects.sprite-flash");
            Call(flash, "Awake");
            Call(flash, "Flash");
            Call(flash, "Flash");
            Check(renderer.color == Color.white, "sprite flash applies tint");
            Call(flash, "OnDisable");
            Check(renderer.color == Color.red, "sprite flash restores tint");

            var emitter = Make("emitter");
            var burst = Attach(emitter, "ModuForge.Effects.ParticleBurst", "ParticleBurst", "com.moduforge.effects.particle-burst");
            var particles = emitter.GetComponent<ParticleSystem>();
            particles.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            Call(burst, "Awake");
            Call(burst, "EmitBurst");
            Check(particles.particleCount == 12, "particle burst count");

            var hud = Make("hud");
            var doc = hud.AddComponent<UIDocument>();
            panel = ScriptableObject.CreateInstance<PanelSettings>();
            doc.panelSettings = panel;
            var values = Attach(hud, "ModuForge.UI.HudValues", "HudValues", "com.moduforge.ui.hud-values");
            var bar = new ProgressBar { name = "progress", lowValue = 10, highValue = 30 };
            var label = new Label { name = "counter" };
            doc.rootVisualElement.Add(bar);
            doc.rootVisualElement.Add(label);
            Call(values, "OnEnable");
            Call(values, "SetProgress", 0.5f);
            Call(values, "SetCount", 17);
            Check(Mathf.Approximately(bar.value, 20f) && label.text == "17", "HUD progress and counter values");
            var core = "ModuForge.Gameplay.Prototype";
            var run = Attach(Make("run"), core, "PrototypeRun", "com.moduforge.gameplay.prototype");
            var two = Attach(Make("2D actor"), "ModuForge.Gameplay.Character", "SideViewActor", "com.moduforge.gameplay.character");
            var three = Attach(Make("3D actor"), "ModuForge.Gameplay.Character3D", "ThirdPersonActor", "com.moduforge.gameplay.character3d");
            foreach (var actor in new[] {two, three})
            {
                using var actorData = new SerializedObject(actor);
                actorData.FindProperty("run").objectReferenceValue = run;
                actorData.ApplyModifiedPropertiesWithoutUndo();
                Call(actor, "Awake");
                Call(actor, "OnEnable");
            }
            Attach(Make("2D camera"), "ModuForge.Gameplay.Character", "SideViewCamera", "com.moduforge.gameplay.character");
            Attach(Make("3D camera"), "ModuForge.Gameplay.Character3D", "ThirdPersonCamera", "com.moduforge.gameplay.character3d");
            var input = Attach(Make("input"), core, "PrototypeInput", "com.moduforge.gameplay.prototype");
            Call(input, "Awake");
            Check(input.GetType().GetField("defaults", Flags).GetValue(input) != null, "default Input System actions construct");
            Call(input, "OnDestroy");

            var pickup = Attach(Make("pickup"), core, "PrototypeObjective", "com.moduforge.gameplay.prototype");
            using (var objective = new SerializedObject(pickup))
            {
                objective.FindProperty("run").objectReferenceValue = run;
                objective.ApplyModifiedPropertiesWithoutUndo();
            }
            Call(pickup, "OnEnable");
            var interact = pickup.GetType().GetMethod("TryInteract");
            var phase = run.GetType().GetProperty("Phase");
            var attemptExit = run.GetType().GetMethod("TryExit");
            var startingScale = Time.timeScale;
            Call(run, "Begin");
            Check(phase.GetValue(run).ToString() == "Playing" && !(bool)attemptExit.Invoke(run, null),
                "start and pickup-gated exit");
            Call(run, "Pause");
            Check(Time.timeScale == 0f && !(bool)interact.Invoke(pickup, new object[] { two }),
                "pause blocks pickup");
            Call(run, "Resume");
            Check(Time.timeScale == startingScale && (bool)interact.Invoke(pickup, new object[] { two }) &&
                !(bool)interact.Invoke(pickup, new object[] { three }), "resume and pickup consumed once");
            Check((bool)attemptExit.Invoke(run, null) && phase.GetValue(run).ToString() == "Victory", "exit reaches victory");
            Call(run, "Restart");
            Check((int)run.GetType().GetProperty("Pickups").GetValue(run) == 0 &&
                (bool)interact.Invoke(pickup, new object[] { three }), "restart resets pickup for 3D actor");
            Call(run, "Fail");
            Check(phase.GetValue(run).ToString() == "Failure", "hazard reaches failure");

            var screen = Attach(hud, "ModuForge.UI.HudValues", "PrototypeRunScreen", "com.moduforge.ui.hud-values");
            using (var screenData = new SerializedObject(screen))
            {
                screenData.FindProperty("run").objectReferenceValue = run;
                screenData.ApplyModifiedPropertiesWithoutUndo();
            }
            Call(screen, "OnEnable");
            Check(doc.rootVisualElement.Q("moduforge-run-screen") != null, "shared UI Toolkit screen builds");
            File.WriteAllText(Path.Combine(Output, "result.json"), "{\"passed\":true,\"packages\":8}");
        }
        catch (Exception error) { Debug.LogException(error); exit = 1; }
        finally
        {
            Physics2D.simulationMode = mode;
            foreach (var obj in Objects) UnityEngine.Object.DestroyImmediate(obj);
            if (panel != null) UnityEngine.Object.DestroyImmediate(panel);
        }
        EditorApplication.Exit(exit);
    }
}
