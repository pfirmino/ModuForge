"""Read-only compatibility evidence for a selected Unity prefab."""

import json
from pathlib import Path

from unity_command_error import run_editor_eval


def inspect_prefab(project, asset, required):
    path = Path(asset)
    if path.is_absolute():
        try:
            path = path.relative_to(project)
        except ValueError as error:
            raise ValueError("Prefab path is outside the selected Unity project.") from error
    if (path.is_absolute() or not path.parts or path.parts[0] not in {"Assets", "Packages"}
            or ".." in path.parts or path.suffix.lower() != ".prefab"):
        raise ValueError("Provide a project-relative prefab path under Assets or Packages.")
    code = f"var path = {json.dumps(path.as_posix(), ensure_ascii=False)};\n"
    code += "var required = new string[] { " + ", ".join(map(json.dumps, required)) + " };\n"
    code += r"""
var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
if (prefab == null)
    return new { status = "unknown", path, reason = "Prefab asset not found or not imported." };
var components = new System.Collections.Generic.List<object>();
var types = new System.Collections.Generic.HashSet<string>();
int missingScripts = 0;
int unresolvedReferences = 0;
var referenceId = typeof(UnityEditor.SerializedProperty).GetProperty("objectReferenceEntityIdValue")
    ?? typeof(UnityEditor.SerializedProperty).GetProperty("objectReferenceInstanceIDValue");
if (referenceId == null)
    return new { status = "unknown", path, reason = "Unity object reference identity API unavailable." };
var emptyId = System.Activator.CreateInstance(referenceId.PropertyType);
foreach (var component in prefab.GetComponentsInChildren<UnityEngine.Component>(true))
{
    if (component == null) { missingScripts++; continue; }
    var type = component.GetType();
    types.Add(type.FullName);
    var source = component is UnityEngine.MonoBehaviour behaviour
        ? UnityEditor.AssetDatabase.GetAssetPath(UnityEditor.MonoScript.FromMonoBehaviour(behaviour))
        : null;
    var references = new System.Collections.Generic.List<object>();
    var settings = new System.Collections.Generic.Dictionary<string, object>();
    var property = new UnityEditor.SerializedObject(component).GetIterator();
    while (property.NextVisible(true))
    {
        if (property.propertyType != UnityEditor.SerializedPropertyType.ObjectReference)
        {
            if (source == null || settings.Count >= 12 || property.depth != 0) continue;
            object setting = property.propertyType switch {
                UnityEditor.SerializedPropertyType.Boolean => property.boolValue,
                UnityEditor.SerializedPropertyType.Integer => property.longValue,
                UnityEditor.SerializedPropertyType.Float => property.doubleValue,
                UnityEditor.SerializedPropertyType.Enum => property.enumValueIndex,
                _ => null,
            };
            if (setting != null && property.propertyPath != "m_Enabled")
                settings[property.propertyPath] = setting;
            else if (property.isArray && property.propertyType == UnityEditor.SerializedPropertyType.Generic)
                settings[property.propertyPath] = new { count = property.arraySize };
            continue;
        }
        var value = property.objectReferenceValue;
        bool unresolved = value == null && !object.Equals(referenceId.GetValue(property), emptyId);
        if (unresolved) unresolvedReferences++;
        if (references.Count < 16)
            references.Add(new { field = property.propertyPath, assigned = value != null,
                unresolved, asset = value == null ? null : UnityEditor.AssetDatabase.GetAssetPath(value) });
    }
    if (components.Count < 48)
        components.Add(new { type = type.FullName, gameObject = component.gameObject.name, source, references, settings });
}
var missingTypes = new System.Collections.Generic.List<string>();
foreach (var expected in required)
    if (!types.Contains(expected)) missingTypes.Add(expected);
string status = missingScripts != 0 || unresolvedReferences != 0 || missingTypes.Count != 0
    ? "incompatible" : required.Length == 0 ? "inspected" : "compatible";
return new { status, path, required, missingTypes, missingScripts, unresolvedReferences,
    scope = "Required component types and visible serialized object references",
    componentTypes = types, components };
"""
    return run_editor_eval(project, code, timeout=20)


def find_prefabs(project, folder, terms):
    """Find bounded candidates by prefab filename or actual attached script type."""
    path = Path(folder)
    if (path.is_absolute() or len(path.parts) < 2 or path.parts[0] not in {"Assets", "Packages"}
            or ".." in path.parts or not (project / path).is_dir()
            or not (project / path).resolve().is_relative_to(project)):
        raise ValueError("Select one existing project-relative folder inside Assets or Packages.")
    if not isinstance(terms, list) or not 1 <= len(terms) <= 6 or any(
        not isinstance(term, str) or not 2 <= len(term) <= 48 or not term.strip() for term in terms
    ):
        raise ValueError("Supply one to six short filename or component name fragments.")
    code = f"var folder = {json.dumps(path.as_posix(), ensure_ascii=False)};\n"
    code += "var terms = new string[] { " + ", ".join(map(json.dumps, terms)) + " };\n"
    code += r"""
var ids = UnityEditor.AssetDatabase.FindAssets("t:Prefab", new [] { folder });
if (ids.Length > 128)
    return new { status = "narrow_scope", scanned = 0, total = ids.Length };
string Normalize(string value) => System.Text.RegularExpressions.Regex.Replace(value.ToLowerInvariant(), "[^a-z0-9]", "");
var needles = System.Array.ConvertAll(terms, Normalize);
var matches = new System.Collections.Generic.List<object>();
var ranked = new System.Collections.Generic.List<(int score, string path, object result)>();
foreach (var id in ids)
{
    var path = UnityEditor.AssetDatabase.GUIDToAssetPath(id);
    var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
    if (prefab == null) continue;
    var filename = Normalize(System.IO.Path.GetFileNameWithoutExtension(path));
    var scripts = new System.Collections.Generic.List<string>();
    var hits = new System.Collections.Generic.HashSet<string>();
    foreach (var needle in needles)
        if (needle.Length > 0 && filename.Contains(needle)) hits.Add(needle);
    foreach (var script in prefab.GetComponentsInChildren<UnityEngine.MonoBehaviour>(true))
    {
        if (script == null) continue;
        var name = script.GetType().FullName;
        foreach (var needle in needles)
        {
            if (needle.Length == 0 || !Normalize(name).Contains(needle)) continue;
            hits.Add(needle);
            if (!scripts.Contains(name)) scripts.Add(name);
        }
    }
    if (hits.Count > 0)
        ranked.Add((hits.Count, path, new { path, scripts, terms = hits }));
}
ranked.Sort((a,b) => a.score == b.score ? System.StringComparer.Ordinal.Compare(a.path,b.path) : b.score.CompareTo(a.score));
foreach (var candidate in ranked)
{
    if (matches.Count == 8) break;
    matches.Add(candidate.result);
}
return new { status = "searched", scanned = ids.Length, truncated = ranked.Count > matches.Count, matches };
"""
    return run_editor_eval(project, code, timeout=20)
