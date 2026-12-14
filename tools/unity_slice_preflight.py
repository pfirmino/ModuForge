"""Read-only verification of selected assets for a playable slice."""

import json
from pathlib import Path
import re

from unity_command_error import run_editor_eval


ROUTE = re.compile(r'^\s*["\x27]?preflight playable slice contract (Assets/[\w ./-]+?\.json)[.!]?\s*["\x27]?\s*$', re.I)


BUILD_REQUEST = re.compile(
    r"""^\s*["']?(?:(?:please|(?:can|could) you)\s+)?(?:build|create|assemble)\b[^.!?\n]{0,240}"""
    r"\bplayable\b[^.!?\n]{0,180}\b(?:blank|empty)\s+(?:unity\s+)?scene\b", re.I,
)
OUTPUT_SCENE = re.compile(r'\b(?:save(?:\s+it)?\s+(?:as|to)|at)\s+"?(Assets/[\w./ -]+?\.unity)\b', re.I)


def playable_build_request(brief):
    if not BUILD_REQUEST.match(brief):
        return None
    targets = sorted(set(OUTPUT_SCENE.findall(brief)))
    return {
        "route": "playable_slice_build",
        "executed": False,
        "verified": False,
        "target": targets[0] if len(targets) == 1 else None,
        "stage": "capability_preflight",
    }


def preflight(project, relative):
    path = (project / relative).resolve()
    if not path.is_relative_to(project / "Assets") or not path.is_file():
        raise ValueError("Select an existing playable-slice contract inside Assets.")
    spec = json.loads(path.read_text(encoding="utf-8"))
    assets = spec.get("assets")
    if not isinstance(assets, list) or not 1 <= len(assets) <= 12:
        raise ValueError("The contract needs one to twelve assets.")
    for asset in assets:
        asset_path = Path(asset["path"])
        if (not (project / asset_path).resolve().is_relative_to(project / "Assets")
                or asset_path.is_absolute() or ".." in asset_path.parts
                or asset_path.suffix not in {".cs", ".prefab"}):
            raise ValueError("Contract paths must identify C# or prefab assets under Assets.")
    code = f"var contract = Newtonsoft.Json.Linq.JArray.Parse({json.dumps(json.dumps(assets))});\n"
    code += r"""
var evidence = new System.Collections.Generic.List<object>();
var failures = new System.Collections.Generic.List<string>();
foreach (var row in contract)
{
    var path = (string)row["path"];
    if (path.EndsWith(".prefab"))
    {
        var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
        if (prefab == null) { failures.Add(path + ": prefab is missing or not imported."); continue; }
        var components = prefab.GetComponents<UnityEngine.Component>();
        var types = new System.Collections.Generic.List<string>();
        foreach (var component in components)
            if (component != null) types.Add(component.GetType().FullName);
        foreach (var required in row["components"] ?? new Newtonsoft.Json.Linq.JArray())
            if (!types.Contains((string)required)) failures.Add(path + ": missing root component " + required + ".");
        if (row["tag"] != null && prefab.tag != (string)row["tag"])
            failures.Add(path + ": expected root tag " + row["tag"] + ", found " + prefab.tag + ".");
        evidence.Add(new { path, types, tag = prefab.tag });
    }
    else
    {
        var script = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>(path);
        var type = script?.GetClass();
        if (type == null || !typeof(UnityEngine.MonoBehaviour).IsAssignableFrom(type) || type.IsAbstract)
        {
            failures.Add(path + ": attachable compiled component was not found.");
            continue;
        }
        if (type.FullName != (string)row["type"]) failures.Add(path + ": unexpected compiled type " + type.FullName + ".");
        var fields = new System.Collections.Generic.Dictionary<string,string>();
        if (row["fields"] is Newtonsoft.Json.Linq.JObject required)
        foreach (var binding in required.Properties())
        {
            var field = type.GetField(binding.Name, System.Reflection.BindingFlags.Instance
                | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);
            var seen = field != null && !field.IsInitOnly
                && !field.IsDefined(typeof(System.NonSerializedAttribute), false)
                && (field.IsPublic || field.IsDefined(typeof(UnityEngine.SerializeField), false))
                ? field.FieldType.FullName : null;
            fields[binding.Name] = seen;
            if (seen != (string)binding.Value)
                failures.Add(path + ": " + binding.Name + " expected " + binding.Value + ", found " + (seen ?? "missing") + ".");
        }
        evidence.Add(new { path, type = type.FullName, fields });
    }
}
return new { passed = failures.Count == 0, failures, assets = evidence };
"""
    return run_editor_eval(project, code, timeout=25)
