using System;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEditor.PackageManager;
using UnityEditor.PackageManager.Requests;
using UnityEngine;

public static class ModuleProbe
{
    private static AddRequest pending;

    public static void Install()
    {
        pending = Client.Add("file:" + Environment.GetEnvironmentVariable("MODUFORGE_PACKAGE"));
        EditorApplication.update += FinishInstall;
    }

    private static void FinishInstall()
    {
        if (!pending.IsCompleted) return;
        EditorApplication.update -= FinishInstall;
        if (pending.Status != StatusCode.Success)
        {
            Debug.LogError(pending.Error.message);
            EditorApplication.Exit(1);
            return;
        }
        Debug.Log("M4_INSTALL " + pending.Result.name + " " + pending.Result.version);
        EditorApplication.Exit(0);
    }

    public static void Verify()
    {
        GameObject actor = null;
        try
        {
            var type = Type.GetType("ModuForge.Gameplay.Character.HorizontalMotor2D, ModuForge.Gameplay.Character", true);
            var package = UnityEditor.PackageManager.PackageInfo.FindForAssembly(type.Assembly);
            Require(package != null && package.name == "com.moduforge.gameplay.character" &&
                package.version == "0.1.0" && package.source == PackageSource.Local, "package identity");
            actor = new GameObject("M4 Probe Actor");
            var motor = actor.AddComponent(type);
            var body = actor.GetComponent<Rigidbody2D>();
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
            type.GetMethod("Awake", flags).Invoke(motor, null);
            var step = type.GetMethod("FixedUpdate", flags);
            var input = type.GetMethod("SetHorizontalIntent");
            using var data = new SerializedObject(motor);
            Require(Near(data.FindProperty("maximumSpeed").floatValue, 5f) &&
                Near(data.FindProperty("acceleration").floatValue, 25f), "Inspector defaults");
            body.linearVelocity = new Vector2(0f, -3f);
            input.Invoke(motor, new object[] { 2f });
            step.Invoke(motor, null);
            Require(Near(body.linearVelocityX, 25f * Time.fixedDeltaTime), "acceleration");
            for (var i = 0; i < 100; i++) step.Invoke(motor, null);
            Require(Near(body.linearVelocityX, 5f), "clamping");
            input.Invoke(motor, new object[] { 0f });
            for (var i = 0; i < 100; i++) step.Invoke(motor, null);
            Require(Near(body.linearVelocityX, 0f) && Near(body.linearVelocityY, -3f),
                "braking and preserved vertical velocity");
            File.WriteAllText(Environment.GetEnvironmentVariable("MODUFORGE_RECEIPT"),
                "{\"passed\":true,\"source\":\"local\",\"inspectorDefaults\":true,\"acceleration\":true,\"clamping\":true,\"braking\":true,\"preservedVerticalVelocity\":true}");
            EditorApplication.Exit(0);
        }
        catch (Exception error)
        {
            Debug.LogException(error);
            EditorApplication.Exit(1);
        }
        finally { if (actor != null) UnityEngine.Object.DestroyImmediate(actor); }
    }

    private static bool Near(float actual, float expected) => Mathf.Abs(actual - expected) < 0.001f;

    private static void Require(bool condition, string check)
    {
        if (!condition) throw new InvalidOperationException("M4 check failed: " + check);
    }
}
