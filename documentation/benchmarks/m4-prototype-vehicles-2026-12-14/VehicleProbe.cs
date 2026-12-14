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

public static class VehicleProbe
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

    private static Type Find(string assembly, string type) => Type.GetType(assembly + "." + type + ", " + assembly, true);
    private static void Check(bool value, string message) {
        if (!value) throw new InvalidOperationException(message);
        File.AppendAllText(Path.Combine(Output, "checks.txt"), message + Environment.NewLine);
    }
    private static void SetReceiver(GameObject root, Component car) {
        var input = root.AddComponent(Find("ModuForge.Gameplay.Prototype", "PrototypeVehicleInput"));
        using var data = new SerializedObject(input);
        data.FindProperty("vehicle").objectReferenceValue = car;
        data.ApplyModifiedPropertiesWithoutUndo();
    }
    private static void Part2D(GameObject root, string name, string sprite, Vector3 position, Vector3 scale, Color color) {
        var part = new GameObject(name);
        part.transform.SetParent(root.transform, false);
        part.transform.localPosition = position;
        part.transform.localScale = scale;
        var renderer = part.AddComponent<SpriteRenderer>();
        renderer.sprite = AssetDatabase.LoadAssetAtPath<Sprite>(
            "Packages/com.moduforge.gameplay.primitives2d/Runtime/Sprites/" + sprite + ".png");
        if (renderer.sprite == null) throw new InvalidOperationException("Missing " + sprite);
        renderer.color = color;
        renderer.sortingOrder = name.StartsWith("Wheel", StringComparison.Ordinal) ? 1 : 0;
    }
    private static void Part3D(GameObject root, string name, PrimitiveType shape, Vector3 position, Vector3 scale) {
        var part = GameObject.CreatePrimitive(shape);
        part.name = name;
        part.transform.SetParent(root.transform, false);
        part.transform.localPosition = position;
        part.transform.localScale = scale;
        UnityEngine.Object.DestroyImmediate(part.GetComponent<Collider>());
        if (shape == PrimitiveType.Cylinder) part.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);
    }
    private static void Save(GameObject root) {
        var prefab = PrefabUtility.SaveAsPrefabAsset(root, "Assets/VehicleOutput/" + root.name + ".prefab");
        if (prefab == null) throw new InvalidOperationException("Prefab save failed.");
        UnityEngine.Object.DestroyImmediate(root);
    }
    private static void Step(Component car, Vector2 input) {
        var type = car.GetType();
        type.GetMethod("Awake", Flags).Invoke(car, null);
        type.GetMethod("SetDriveInput").Invoke(car, new object[] { input });
        type.GetMethod("FixedUpdate", Flags).Invoke(car, null);
    }

    public static void Verify() {
        try {
            AssetDatabase.CreateFolder("Assets", "VehicleOutput");
            var capsuleActor = new GameObject("Capsule requirement probe");
            capsuleActor.AddComponent(Find("ModuForge.Gameplay.Character", "SideViewActor"));
            Check(capsuleActor.GetComponent<CapsuleCollider2D>() != null, "2D player enforces capsule collider");
            UnityEngine.Object.DestroyImmediate(capsuleActor);
            var actor3D = new GameObject("Controller requirement probe");
            actor3D.AddComponent(Find("ModuForge.Gameplay.Character3D", "ThirdPersonActor"));
            Check(actor3D.GetComponent<CharacterController>() != null, "3D player enforces capsule CharacterController");
            UnityEngine.Object.DestroyImmediate(actor3D);
            var root2 = new GameObject("PrototypeCar2D");
            var car2 = root2.AddComponent(Find("ModuForge.Gameplay.Vehicles2D", "PrototypeCar2D"));
            var rb2 = root2.GetComponent<Rigidbody2D>();
            rb2.constraints = RigidbodyConstraints2D.FreezeRotation;
            rb2.interpolation = RigidbodyInterpolation2D.Interpolate;
            var box2 = root2.GetComponent<BoxCollider2D>();
            box2.size = new Vector2(2.2f, 1.05f);
            box2.offset = new Vector2(0f, 0.15f);
            Part2D(root2, "Body", "Square", Vector3.zero, new Vector3(2.2f, .53f, 1), new Color(.2f,.6f,.95f));
            Part2D(root2, "Cabin", "Square", new Vector3(-.1f,.38f,0), new Vector3(1.18f,.52f,1), new Color(.4f,.8f,1));
            Part2D(root2, "Wheel Rear", "Circle", new Vector3(-.7f,-.31f,0), Vector3.one * .43f, new Color(.12f,.15f,.17f));
            Part2D(root2, "Wheel Front", "Circle", new Vector3(.7f,-.31f,0), Vector3.one * .43f, new Color(.12f,.15f,.17f));
            SetReceiver(root2, car2);
            Save(root2);

            var root3 = new GameObject("PrototypeCar3D");
            var car3 = root3.AddComponent(Find("ModuForge.Gameplay.Vehicles3D", "PrototypeCar3D"));
            var rb3 = root3.GetComponent<Rigidbody>();
            rb3.constraints = RigidbodyConstraints.FreezeRotationX | RigidbodyConstraints.FreezeRotationZ;
            rb3.interpolation = RigidbodyInterpolation.Interpolate;
            var box3 = root3.GetComponent<BoxCollider>();
            box3.size = new Vector3(1.8f, 1.05f, 3.1f);
            box3.center = new Vector3(0f,.05f,0f);
            Part3D(root3, "Body", PrimitiveType.Cube, Vector3.zero, new Vector3(1.6f,.55f,3f));
            Part3D(root3, "Cabin", PrimitiveType.Cube, new Vector3(0f,.38f,-.25f), new Vector3(1.25f,.5f,1.55f));
            foreach (float x in new [] {-.72f,.72f})
            foreach (float z in new [] {-.95f,.95f})
                Part3D(root3, "Wheel", PrimitiveType.Cylinder, new Vector3(x,-.28f,z), new Vector3(.56f,.13f,.56f));
            SetReceiver(root3, car3);
            Save(root3);

            foreach (string name in new [] {"PrototypeCar2D", "PrototypeCar3D"}) {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/VehicleOutput/" + name + ".prefab");
                var replay = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
                try {
                    var components = replay.GetComponents<MonoBehaviour>();
                    Check(replay.transform.childCount >= 4 && components.Length == 2, name + " saved visuals and input adapter");
                    if (name.EndsWith("2D")) {
                        var body = replay.GetComponent<Rigidbody2D>();
                        body.linearVelocity = new Vector2(0f,-2f);
                        Step(components[0], Vector2.right);
                        Check(body.linearVelocityX > 0f && Mathf.Approximately(body.linearVelocityY,-2f), "2D acceleration preserves vertical velocity");
                    } else {
                        var body = replay.GetComponent<Rigidbody>();
                        body.linearVelocity = new Vector3(0f,-2f,0f);
                        Step(components[0], new Vector2(1f,1f));
                        Check(body.linearVelocity.z > 0f && body.linearVelocity.x > 0f &&
                            Mathf.Approximately(body.linearVelocity.y,-2f), "3D throttle and steering preserve vertical velocity");
                    }
                } finally { UnityEngine.Object.DestroyImmediate(replay); }
            }
            File.WriteAllText(Path.Combine(Output,"result.json"),"{\"passed\":true,\"prefabs\":2}");
            EditorApplication.Exit(0);
        } catch (Exception e) {
            Debug.LogException(e);
            EditorApplication.Exit(1);
        }
    }
}
