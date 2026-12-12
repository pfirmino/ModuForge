"""Typed Unity editor operations for scene instances."""

import json
import math
from pathlib import Path
import re


SCENE = {"type": "string", "description": "Exact loaded scene asset path from scene_list_open, including Assets/ and .unity."}
NODE = {"type": "string", "description": "Exact hierarchy path from scene_get_hierarchy, starting with /."}


def tool(name, description, properties):
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(properties),
        "additionalProperties": False,
    }}


SCENE_TOOLS = [
    tool("instantiate_prefab", "Create and save a named root prefab instance at an explicit world position. "
         "When clear_of is provided, reject placement if renderer bounds overlap that scene object.",
         {"scene": SCENE, "prefab": {"type": "string", "description": "Existing .prefab file under Assets."},
          "name": {"type": "string", "description": "Exact name for the new scene GameObject, not the prefab asset."},
          "position": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3,
                       "description": "Explicit world X, Y, Z position."}}),
    tool("attach_and_wire", "Attach or reuse one compiled MonoBehaviour on a scene object, "
         "assign another object in the same scene to its empty serialized GameObject field, "
         "and save and verify the scene. Leaves the prefab asset alone.",
         {"scene": SCENE,
          "owner": {**NODE, "description": "Path of the scene object that receives the script."},
          "reference": {**NODE, "description": "Path of the scene object that goes into the Inspector slot."},
          "script": {"type": "string", "description": "Existing .cs file under the current Unity project's Assets."}}),
    tool("assign_color_material", "Clone the first target's existing material with a new color, "
         "assign the new asset to the same material slot on only the specified scene renderers, "
         "and save and verify the scene. Leaves source materials and prefab assets alone.",
         {"scene": SCENE, "owner": {**NODE, "description": "Root or subtree allowed to receive the new material."},
          "renderers": {"type": "array", "items": NODE, "minItems": 1},
          "slot": {"type": "integer", "minimum": 0},
          "material": {"type": "string", "description": "New Assets/... .mat path in an existing folder."},
          "color": {"type": "string", "description": "Color as #RRGGBB."}}),
]

INSTANTIATE = """
var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(prefabPath);
if (prefab == null || UnityEditor.PrefabUtility.GetPrefabAssetType(prefab) == UnityEditor.PrefabAssetType.NotAPrefab)
    throw new System.InvalidOperationException("Expected a prefab asset at " + prefabPath);
var roots = System.Array.FindAll(scene.GetRootGameObjects(), root => root.name == instanceName);
if (roots.Length > 1 || (roots.Length == 1 &&
    UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(roots[0]) != prefab))
    throw new System.InvalidOperationException("The requested root name is ambiguous or belongs to another object.");
var position = new UnityEngine.Vector3((float)coordinates[0], (float)coordinates[1], (float)coordinates[2]);
var obstacle = clearOfPath == "" ? null : FindObject(clearOfPath);
void ValidatePlacement(UnityEngine.GameObject instance)
{
    if (obstacle == null) return;
    if (obstacle == instance || (instance.transform.position - obstacle.transform.position).sqrMagnitude < 0.0001f)
        throw new System.InvalidOperationException("The requested position overlaps the obstacle's origin.");
    foreach (var renderer in instance.GetComponentsInChildren<UnityEngine.Renderer>())
        foreach (var otherRenderer in obstacle.GetComponentsInChildren<UnityEngine.Renderer>())
            if (renderer.bounds.Intersects(otherRenderer.bounds))
                throw new System.InvalidOperationException("The requested position overlaps the obstacle renderer bounds.");
}
if (roots.Length == 0)
{
    UnityEditor.Undo.IncrementCurrentGroup();
    var undoGroup = UnityEditor.Undo.GetCurrentGroup();
    try
    {
        var instance = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(prefab, scene);
        UnityEditor.Undo.RegisterCreatedObjectUndo(instance, "Instantiate scene prefab");
        instance.name = instanceName;
        instance.transform.position = position;
        ValidatePlacement(instance);
        UnityEditor.Undo.CollapseUndoOperations(undoGroup);
        SaveScene();
    }
    catch
    {
        UnityEditor.Undo.RevertAllDownToGroup(undoGroup);
        throw;
    }
}
else
{
    if (roots[0].transform.position != position)
        throw new System.InvalidOperationException("The named instance exists at a different position.");
    ValidatePlacement(roots[0]);
}
return new { scene = scenePath, prefab = prefabPath, hierarchyPath = "/" + instanceName,
    position = coordinates, changed = roots.Length == 0, verified = !scene.isDirty };
"""

SCENE_SETUP = """
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode ||
    UnityEditor.EditorApplication.isCompiling ||
    UnityEditor.SceneManagement.PrefabStageUtility.GetCurrentPrefabStage() != null)
    throw new System.InvalidOperationException("Use a ready Editor in the main stage and Edit Mode.");
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(scenePath);
if (!scene.IsValid() || !scene.isLoaded)
    throw new System.InvalidOperationException("Scene is not loaded. Use the exact asset path from scene_list_open.");

UnityEngine.GameObject FindObject(string path)
{
    var segments = path.Substring(1).Split('/');
    var current = System.Array.FindAll(scene.GetRootGameObjects(), root => root.name == segments[0]);
    foreach (var name in System.Linq.Enumerable.Skip(segments, 1))
    {
        if (current.Length != 1)
            throw new System.InvalidOperationException("Missing or ambiguous hierarchy path: " + path);
        var parent = current[0].transform;
        var children = new System.Collections.Generic.List<UnityEngine.GameObject>();
        for (int i = 0; i < parent.childCount; i++)
            if (parent.GetChild(i).name == name)
                children.Add(parent.GetChild(i).gameObject);
        current = children.ToArray();
    }
    if (current.Length != 1)
        throw new System.InvalidOperationException("Missing or ambiguous hierarchy path: " + path);
    return current[0];
}

void SaveScene()
{
    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
    if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene))
        throw new System.InvalidOperationException("Unity could not save the target scene.");
}
"""

ATTACH_AND_WIRE = """
var owner = FindObject(objectPath);
var target = FindObject(targetPath);
var script = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>(scriptPath);
var type = script?.GetClass();
if (type == null || type.IsAbstract || !typeof(UnityEngine.MonoBehaviour).IsAssignableFrom(type))
    throw new System.InvalidOperationException("Unity has not imported a concrete MonoBehaviour at " + scriptPath);
var flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public |
    System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.DeclaredOnly;
var candidates = new System.Collections.Generic.List<string>();
for (var baseType = type; baseType != typeof(UnityEngine.MonoBehaviour); baseType = baseType.BaseType)
    foreach (var field in baseType.GetFields(flags))
        if (field.FieldType == typeof(UnityEngine.GameObject) && !field.IsInitOnly &&
            !field.IsDefined(typeof(System.NonSerializedAttribute), false) &&
            (field.IsPublic || field.IsDefined(typeof(UnityEngine.SerializeField), false)))
            candidates.Add(field.Name);
if (fieldName == "" && candidates.Count == 1)
    fieldName = candidates[0];
if (System.Linq.Enumerable.Count(candidates, candidate => candidate == fieldName) != 1)
    throw new System.InvalidOperationException("Specify one serialized GameObject field. Candidates: " +
        string.Join(", ", candidates));
var matches = owner.GetComponents(type);
if (matches.Length > 1)
    throw new System.InvalidOperationException("The target already has duplicate script components.");

bool changed = false;
UnityEditor.Undo.IncrementCurrentGroup();
var undoGroup = UnityEditor.Undo.GetCurrentGroup();
try
{
    var component = matches.Length == 1 ? matches[0] : null;
    if (component == null)
    {
        var count = owner.GetComponents<UnityEngine.Component>().Length;
        component = UnityEditor.Undo.AddComponent(owner, type);
        if (component == null || owner.GetComponents<UnityEngine.Component>().Length != count + 1)
            throw new System.InvalidOperationException("Script attachment failed or would add other components.");
        changed = true;
    }
    using (var serialized = new UnityEditor.SerializedObject(component))
    {
        var property = serialized.FindProperty(fieldName);
        if (property == null || property.propertyType != UnityEditor.SerializedPropertyType.ObjectReference)
            throw new System.InvalidOperationException("The field is not a serialized object reference.");
        var previous = property.objectReferenceValue;
        if (previous != null && previous != target)
            throw new System.InvalidOperationException("The field already references another object.");
        if (previous != target)
        {
            property.objectReferenceValue = target;
            serialized.ApplyModifiedProperties();
            UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(component);
            changed = true;
        }
        serialized.Update();
        if (property.objectReferenceValue != target || owner.GetComponents(type).Length != 1)
            throw new System.InvalidOperationException("Scene reference verification failed.");
    }
    UnityEditor.Undo.FlushUndoRecordObjects();
    UnityEditor.Undo.CollapseUndoOperations(undoGroup);
    if (changed || scene.isDirty)
        SaveScene();
}
catch
{
    UnityEditor.Undo.RevertAllDownToGroup(undoGroup);
    throw;
}
return new { scene = scenePath, owner = objectPath, target = targetPath, script = scriptPath,
    field = fieldName, changed, verified = !scene.isDirty };
"""

ASSIGN_COLOR = """
var renderers = new System.Collections.Generic.List<UnityEngine.Renderer>();
foreach (var path in rendererPaths)
{
    var result = FindObject(path).GetComponents<UnityEngine.Renderer>();
    if (result.Length != 1 || result[0].sharedMaterials.Length <= slot || result[0].sharedMaterials[slot] == null)
        throw new System.InvalidOperationException("Expected one renderer with an assigned material in the slot: " + path);
    renderers.Add(result[0]);
}
var original = renderers[0].sharedMaterials[slot];
if (!original.HasProperty("_BaseColor") && !original.HasProperty("_Color"))
    throw new System.InvalidOperationException("The source material has no supported base color property.");
if (!UnityEngine.ColorUtility.TryParseHtmlString(color, out var tint))
    throw new System.InvalidOperationException("Invalid color.");

var asset = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(materialPath);
if (asset != null)
{
    foreach (var renderer in renderers)
        if (renderer.sharedMaterials[slot] != asset)
            throw new System.InvalidOperationException("The requested material path already exists. Choose a new asset path.");
    if (asset.color != tint)
        throw new System.InvalidOperationException("The existing material has a different color. Choose a new asset path.");
    if (scene.isDirty)
        SaveScene();
    return new { scene = scenePath, material = materialPath, color, count = renderers.Count,
        changed = false, verified = !scene.isDirty };
}

foreach (var renderer in renderers)
    if (renderer.sharedMaterials[slot] != original)
        throw new System.InvalidOperationException("The selected renderers must share the same source material in this slot.");
if (System.IO.File.Exists(materialPath) || UnityEditor.AssetDatabase.IsValidFolder(materialPath))
    throw new System.InvalidOperationException("The requested asset path is occupied.");
if (original.color == tint)
    throw new System.InvalidOperationException("Choose a color distinct from the source material.");

UnityEditor.Undo.IncrementCurrentGroup();
var undoGroup = UnityEditor.Undo.GetCurrentGroup();
bool created = false;
try
{
    asset = new UnityEngine.Material(original);
    asset.color = tint;
    UnityEditor.AssetDatabase.CreateAsset(asset, materialPath);
    created = UnityEditor.AssetDatabase.GetAssetPath(asset) == materialPath;
    if (!created)
        throw new System.InvalidOperationException("Unity did not create the requested material.");
    foreach (var renderer in renderers)
    {
        UnityEditor.Undo.RecordObject(renderer, "Assign scene material");
        var materials = renderer.sharedMaterials;
        materials[slot] = asset;
        renderer.sharedMaterials = materials;
        UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);
        if (renderer.sharedMaterials[slot] != asset)
            throw new System.InvalidOperationException("Renderer assignment verification failed.");
    }
    UnityEditor.Undo.FlushUndoRecordObjects();
    UnityEditor.AssetDatabase.SaveAssetIfDirty(asset);
    UnityEditor.Undo.CollapseUndoOperations(undoGroup);
    SaveScene();
}
catch
{
    UnityEditor.Undo.FlushUndoRecordObjects();
    UnityEditor.Undo.RevertAllDownToGroup(undoGroup);
    if (created)
        UnityEditor.AssetDatabase.DeleteAsset(materialPath);
    throw;
}
return new { scene = scenePath, material = materialPath, color, count = renderers.Count,
    changed = true, verified = !scene.isDirty };
"""


def hierarchy_path(value):
    if not isinstance(value, str) or not value.startswith("/") or not all(value[1:].split("/")):
        raise ValueError("Use a full, root-prefixed hierarchy path from scene_get_hierarchy.")
    return value


next(tool for tool in SCENE_TOOLS if tool["name"] == "attach_and_wire")["inputSchema"]["properties"]["field"] = {
    "type": "string",
    "description": "Exact serialized GameObject field name. Omit when the script has only one.",
}
next(tool for tool in SCENE_TOOLS if tool["name"] == "instantiate_prefab")["inputSchema"]["properties"]["clear_of"] = {
    **NODE, "description": "Existing scene object that the new instance must be clear of.",
}


def scene_code(name, arguments, project, asset_path):
    schema = next(tool["inputSchema"] for tool in SCENE_TOOLS if tool["name"] == name)
    if not set(schema["required"]) <= arguments.keys() <= schema["properties"].keys():
        raise ValueError("Provide the required fields listed in the tool schema.")
    scene = asset_path(project, arguments["scene"], ".unity")
    inputs = {"scenePath": scene}
    operation = ATTACH_AND_WIRE
    if name == "instantiate_prefab":
        instance_name = arguments["name"]
        if not isinstance(instance_name, str) or not instance_name.strip() or "/" in instance_name:
            raise ValueError("Use one nonempty GameObject name without hierarchy separators.")
        position = arguments["position"]
        if (not isinstance(position, list) or len(position) != 3
                or any(type(axis) not in {int, float} or not math.isfinite(axis) or abs(axis) > 3.4e38 for axis in position)):
            raise ValueError("Position must contain three finite Unity coordinates.")
        prefab = Path(arguments["prefab"])
        if prefab.is_absolute():
            prefab = prefab.resolve().relative_to(project)
        inputs.update(prefabPath=asset_path(project, prefab.as_posix(), ".prefab"), instanceName=instance_name)
        inputs["clearOfPath"] = hierarchy_path(arguments["clear_of"]) if "clear_of" in arguments else ""
        inputs["coordinates"] = position
        operation = INSTANTIATE
    elif name == "attach_and_wire":
        field = arguments.get("field", "")
        if not isinstance(field, str) or (field and not re.fullmatch(r"[A-Za-z_]\w*", field, re.ASCII)):
            raise ValueError("Provide the exact serialized field identifier.")
        script = Path(arguments["script"])
        if script.is_absolute():
            script = script.resolve()
            if not script.is_relative_to(project / "Assets"):
                raise ValueError("Script path must be inside the current project's Assets directory.")
            script = script.relative_to(project)
        inputs.update(objectPath=hierarchy_path(arguments["owner"]),
                      targetPath=hierarchy_path(arguments["reference"]), fieldName=field,
                      scriptPath=asset_path(project, script.as_posix(), ".cs"))
    else:
        renderers, slot, color = (arguments[key] for key in ("renderers", "slot", "color"))
        if not isinstance(renderers, list) or not renderers:
            raise ValueError("Provide at least one renderer hierarchy path.")
        paths = [hierarchy_path(path) for path in renderers]
        owner = hierarchy_path(arguments["owner"])
        if any(path != owner and not path.startswith(owner + "/") for path in paths):
            raise ValueError("All renderers must be within the requested owner's hierarchy.")
        if len(paths) != len(set(paths)) or type(slot) is not int or slot < 0:
            raise ValueError("Use unique renderer paths and a nonnegative integer slot.")
        if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError("Provide a color as #RRGGBB.")
        material = Path(arguments["material"])
        folder = (project / material.parent).resolve()
        if (not material.parts or material.parts[0] != "Assets" or ".." in material.parts
                or material.suffix != ".mat" or not folder.is_relative_to(project / "Assets")
                or not folder.is_dir()):
            raise ValueError("Use a .mat asset path in an existing folder under Assets.")
        if (project / material).is_symlink():
            raise ValueError("The material path is a symbolic link.")
        inputs.update(slot=slot, color=color, materialPath=material.as_posix())
        inputs["rendererPaths"] = paths
        operation = ASSIGN_COLOR
    declarations = []
    for key, value in inputs.items():
        if isinstance(value, list):
            element_type = "double" if key == "coordinates" else "string"
            literal = f"new {element_type}[] {{ {', '.join(map(json.dumps, value))} }}"
        else:
            literal = json.dumps(value)
        declarations.append(f"var {key} = {literal};")
    return "\n".join(declarations) + SCENE_SETUP + operation
