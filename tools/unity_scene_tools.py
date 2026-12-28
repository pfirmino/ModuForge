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


VECTOR = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}

SCENE_TOOLS = [
    tool("create_primitive", "Create and save a named 3D primitive in the exact loaded scene, "
         "with explicit world position and scale. Use Cube for a cube floor.",
         {"scene": SCENE, "name": {"type": "string"}, "shape": {"type": "string", "enum":
          ["Cube", "Sphere", "Capsule", "Cylinder", "Plane", "Quad"]},
          "position": VECTOR, "scale": VECTOR}),
    tool("create_scene", "Create and save a new scene at an unused Assets path, opening it "
         "additively without switching the active scene. The default template includes a camera and directional light.",
         {"scene": {"type": "string", "description": "Unused Assets/... .unity path in an existing folder."},
          "template": {"type": "string", "enum": ["empty", "default"]}}),
    tool("instantiate_prefab", "Create and save a named root prefab instance at an explicit world position. "
         "Accepts an optional world Euler rotation in degrees. When clear_of is provided, "
         "reject placement if renderer bounds overlap that scene object.",
         {"scene": SCENE, "prefab": {"type": "string", "description": "Existing .prefab file under Assets."},
          "name": {"type": "string", "description": "Exact name for the new scene GameObject, not the prefab asset."},
          "position": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3,
                       "description": "Explicit world X, Y, Z position."}}),
    tool("offset_local_transform", "Move one existing scene object by a parent-local XYZ offset "
         "and optionally add local Euler angles in degrees. Verify and save the exact scene.",
         {"scene": SCENE, "target": NODE, "position_offset": VECTOR}),
    tool("attach_and_wire", "Attach or reuse one compiled MonoBehaviour on a scene object, "
         "assign a GameObject or its Rigidbody in the same scene to an empty serialized field, "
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

CREATE_PRIMITIVE = """
var matching = System.Array.FindAll(scene.GetRootGameObjects(), root => root.name == instanceName);
if (matching.Length > 1)
    throw new System.InvalidOperationException("Multiple roots have the requested name.");
if (matching.Length == 1)
{
    var existing = matching[0];
    var mesh = existing.GetComponent<UnityEngine.MeshFilter>();
    if (replaceShape == "" || existing.transform.childCount != 0 ||
        UnityEditor.PrefabUtility.IsPartOfPrefabInstance(existing) || mesh == null || mesh.sharedMesh == null ||
        mesh.sharedMesh.name != replaceShape || existing.GetComponents<UnityEngine.Component>().Length != 4)
        throw new System.InvalidOperationException("The existing root is not the requested standalone replacement primitive.");
}
var shape = System.Enum.Parse<UnityEngine.PrimitiveType>(primitiveShape);
var instance = UnityEngine.GameObject.CreatePrimitive(shape);
UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(instance, scene);
instance.name = instanceName;
instance.transform.position = new UnityEngine.Vector3((float)coordinates[0], (float)coordinates[1], (float)coordinates[2]);
instance.transform.localScale = new UnityEngine.Vector3((float)size[0], (float)size[1], (float)size[2]);
UnityEditor.Undo.RegisterCreatedObjectUndo(instance, "Create scene primitive");
if (matching.Length == 1)
    UnityEditor.Undo.DestroyObjectImmediate(matching[0]);
SaveScene();
return new { scene = scenePath, hierarchyPath = "/" + instanceName, position = coordinates, scale = size, verified = !scene.isDirty };
"""

INSTANTIATE = """
var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(prefabPath);
if (prefab == null || UnityEditor.PrefabUtility.GetPrefabAssetType(prefab) == UnityEditor.PrefabAssetType.NotAPrefab)
    throw new System.InvalidOperationException("Expected a prefab asset at " + prefabPath);
var roots = System.Array.FindAll(scene.GetRootGameObjects(), root => root.name == instanceName);
if (roots.Length > 1 || (roots.Length == 1 &&
    UnityEditor.PrefabUtility.GetCorrespondingObjectFromSource(roots[0]) != prefab))
    throw new System.InvalidOperationException("The requested root name is ambiguous or belongs to another object.");
var position = new UnityEngine.Vector3((float)coordinates[0], (float)coordinates[1], (float)coordinates[2]);
bool hasRotation = rotationDegrees.Length == 3;
var rotation = hasRotation
    ? UnityEngine.Quaternion.Euler((float)rotationDegrees[0], (float)rotationDegrees[1], (float)rotationDegrees[2])
    : UnityEngine.Quaternion.identity;
var obstacle = clearOfPath == "" ? null : FindObject(clearOfPath);
var support = supportPath == "" ? null : FindObject(supportPath);
var supportCollider = support == null ? null : support.GetComponent<UnityEngine.BoxCollider>();
if (support != null && supportCollider == null)
    throw new System.InvalidOperationException("The support object needs a box collider.");
void SeatOnSupport(UnityEngine.GameObject instance)
{
    if (supportCollider == null) return;
    var bounds = supportCollider.bounds;
    var renderers = instance.GetComponentsInChildren<UnityEngine.Renderer>();
    if (renderers.Length == 0)
        throw new System.InvalidOperationException("No renderer bounds found for the prefab instance.");
    float minY = float.PositiveInfinity;
    foreach (var renderer in renderers)
    {
        var part = renderer.bounds;
        if (part.min.x < bounds.min.x || part.max.x > bounds.max.x ||
            part.min.z < bounds.min.z || part.max.z > bounds.max.z)
            throw new System.InvalidOperationException("The requested placement extends beyond the support. " +
                "Floor X range " + bounds.min.x + " to " + bounds.max.x + ", Z range " + bounds.min.z + " to " + bounds.max.z + ". " +
                "The requested renderer footprint is X " + part.min.x + " to " + part.max.x +
                ", Z " + part.min.z + " to " + part.max.z + ". Choose a position farther from the edge.");
        minY = UnityEngine.Mathf.Min(minY, part.min.y);
    }
    instance.transform.position += UnityEngine.Vector3.up * (bounds.max.y - minY);
}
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
void FitOnSupport(UnityEngine.GameObject instance)
{
    if (!fitOnSupport) return;
    var floor = supportCollider.bounds;
    var parts = instance.GetComponentsInChildren<UnityEngine.Renderer>();
    if (parts.Length == 0)
        throw new System.InvalidOperationException("No renderer bounds found for the prefab instance.");
    var footprint = parts[0].bounds;
    foreach (var part in parts) footprint.Encapsulate(part.bounds);
    var origin = instance.transform.position;
    const float margin = 0.005f;
    float x0 = origin.x + floor.min.x - footprint.min.x + margin;
    float x1 = origin.x + floor.max.x - footprint.max.x - margin;
    float z0 = origin.z + floor.min.z - footprint.min.z + margin;
    float z1 = origin.z + floor.max.z - footprint.max.z - margin;
    if (x0 > x1 || z0 > z1)
        throw new System.InvalidOperationException("The prefab footprint does not fit on the support.");
    var obstacles = obstacle == null ? new UnityEngine.Renderer[0] :
        obstacle.GetComponentsInChildren<UnityEngine.Renderer>();
    var cameras = new System.Collections.Generic.List<UnityEngine.Camera>();
    foreach (var root in scene.GetRootGameObjects())
        cameras.AddRange(root.GetComponentsInChildren<UnityEngine.Camera>());
    var camera = cameras.Count == 1 ? cameras[0] : null;
    float y = origin.y + floor.max.y - footprint.min.y;
    float x = UnityEngine.Mathf.Clamp(origin.x, x0, x1);
    float z = UnityEngine.Mathf.Clamp(origin.z, z0, z1);
    var xs = new System.Collections.Generic.List<float> { x };
    var zs = new System.Collections.Generic.List<float> { z };
    for (int i = 0; i <= 8; i++)
    {
        xs.Add(UnityEngine.Mathf.Lerp(x0, x1, i / 8f));
        zs.Add(UnityEngine.Mathf.Lerp(z0, z1, i / 8f));
    }
    var fit = UnityEngine.Vector3.zero;
    float best = float.PositiveInfinity;
    foreach (float px in xs)
    foreach (float pz in zs)
    {
        var candidate = new UnityEngine.Vector3(px, y, pz);
        var delta = candidate - origin;
        var combined = new UnityEngine.Bounds(footprint.center + delta, footprint.size);
        bool blocked = false;
        foreach (var other in obstacles)
            if (combined.Intersects(other.bounds)) { blocked = true; break; }
        if (blocked) continue;
        if (camera != null)
        {
            var view = camera.WorldToViewportPoint(candidate);
            if (view.z <= 0 || view.x < 0 || view.x > 1 || view.y < 0 || view.y > 1) continue;
        }
        float distance = delta.sqrMagnitude;
        if (distance < best) { best = distance; fit = candidate; }
    }
    if (float.IsPositiveInfinity(best))
        throw new System.InvalidOperationException("No unoccupied support position fits the prefab.");
    instance.transform.position = fit;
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
        if (hasRotation) instance.transform.rotation = rotation;
        FitOnSupport(instance);
        SeatOnSupport(instance);
        position = instance.transform.position;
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
    if (!fitOnSupport && (roots[0].transform.position.x != position.x || roots[0].transform.position.z != position.z ||
        (support == null && roots[0].transform.position.y != position.y)))
        throw new System.InvalidOperationException("The named instance exists at a different position.");
    if (hasRotation && UnityEngine.Quaternion.Angle(roots[0].transform.rotation, rotation) > 0.05f)
        throw new System.InvalidOperationException("The named instance exists at a different world rotation.");
    position = roots[0].transform.position;
    if (fitOnSupport)
        foreach (var part in roots[0].GetComponentsInChildren<UnityEngine.Renderer>())
            if (part.bounds.min.x < supportCollider.bounds.min.x || part.bounds.max.x > supportCollider.bounds.max.x ||
                part.bounds.min.z < supportCollider.bounds.min.z || part.bounds.max.z > supportCollider.bounds.max.z)
                throw new System.InvalidOperationException("The existing instance extends beyond the requested support.");
    ValidatePlacement(roots[0]);
}
var instanceEuler = System.Array.Find(scene.GetRootGameObjects(), root => root.name == instanceName)
    .transform.eulerAngles;
return new { scene = scenePath, prefab = prefabPath, hierarchyPath = "/" + instanceName,
    position = new float[] { position.x, position.y, position.z },
    rotation = new float[] { instanceEuler.x, instanceEuler.y, instanceEuler.z },
    changed = roots.Length == 0, verified = !scene.isDirty };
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
    void RequireUnique()
    {
        if (current.Length != 1)
            throw new System.InvalidOperationException(
                (current.Length == 0 ? "Missing" : "Ambiguous") + " hierarchy path " + path +
                " in scene " + scenePath + ": found " + current.Length + " matches at this level.");
    }
    foreach (var name in System.Linq.Enumerable.Skip(segments, 1))
    {
        RequireUnique();
        var parent = current[0].transform;
        var children = new System.Collections.Generic.List<UnityEngine.GameObject>();
        for (int i = 0; i < parent.childCount; i++)
            if (parent.GetChild(i).name == name)
                children.Add(parent.GetChild(i).gameObject);
        current = children.ToArray();
    }
    RequireUnique();
    return current[0];
}

void SaveScene()
{
    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
    if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene))
        throw new System.InvalidOperationException("Unity could not save the target scene.");
}
"""

OFFSET_LOCAL_TRANSFORM = """
var target = FindObject(targetPath);
var t = target.transform;
var position = t.localPosition + new UnityEngine.Vector3(
    (float)coordinates[0], (float)coordinates[1], (float)coordinates[2]);
var rotation = t.localRotation;
if (rotationDegrees.Length == 3)
    rotation = UnityEngine.Quaternion.Euler(t.localEulerAngles + new UnityEngine.Vector3(
        (float)rotationDegrees[0], (float)rotationDegrees[1], (float)rotationDegrees[2]));
UnityEditor.Undo.IncrementCurrentGroup();
var undoGroup = UnityEditor.Undo.GetCurrentGroup();
try
{
    UnityEditor.Undo.RecordObject(t, "Offset local transform");
    t.localPosition = position;
    t.localRotation = rotation;
    if (UnityEditor.PrefabUtility.IsPartOfPrefabInstance(t))
        UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(t);
    if ((t.localPosition - position).sqrMagnitude > 0.000001f ||
        UnityEngine.Quaternion.Angle(t.localRotation, rotation) > 0.05f)
        throw new System.InvalidOperationException("The offset did not produce the expected local pose.");
    UnityEditor.Undo.FlushUndoRecordObjects();
    UnityEditor.Undo.CollapseUndoOperations(undoGroup);
    SaveScene();
}
catch
{
    UnityEditor.Undo.RevertAllDownToGroup(undoGroup);
    throw;
}
var euler = t.localEulerAngles;
return new { scene = scenePath, hierarchyPath = targetPath,
    localPosition = new float[] { position.x, position.y, position.z },
    localRotation = new float[] { euler.x, euler.y, euler.z }, changed = true, verified = !scene.isDirty };
"""

ATTACH_AND_WIRE = """
var owner = FindObject(objectPath);
var referenceObject = FindObject(targetPath);
UnityEngine.Object target = referenceObject;
var referenceType = typeof(UnityEngine.GameObject);
if (referenceKind == "Rigidbody")
{
    var bodies = referenceObject.GetComponents<UnityEngine.Rigidbody>();
    if (bodies.Length != 1)
        throw new System.InvalidOperationException("The reference object must have exactly one Rigidbody.");
    target = bodies[0];
    referenceType = typeof(UnityEngine.Rigidbody);
}
System.Type type;
if (componentName != "")
{
    var existing = System.Array.FindAll(owner.GetComponents<UnityEngine.MonoBehaviour>(), behaviour =>
        behaviour != null && (behaviour.GetType().Name == componentName ||
                              behaviour.GetType().FullName == componentName));
    if (existing.Length != 1)
        throw new System.InvalidOperationException(
            "Expected exactly one existing " + componentName + " on " + objectPath +
            " in scene " + scenePath + "; found " + existing.Length + ".");
    type = existing[0].GetType();
    scriptPath = UnityEditor.AssetDatabase.GetAssetPath(UnityEditor.MonoScript.FromMonoBehaviour(existing[0]));
}
else
{
    var script = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>(scriptPath);
    type = script?.GetClass();
}
if (type == null || type.IsAbstract || !typeof(UnityEngine.MonoBehaviour).IsAssignableFrom(type))
    throw new System.InvalidOperationException("Unity has not imported a concrete MonoBehaviour at " + scriptPath);
var flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public |
    System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.DeclaredOnly;
var candidates = new System.Collections.Generic.List<string>();
for (var baseType = type; baseType != typeof(UnityEngine.MonoBehaviour); baseType = baseType.BaseType)
    foreach (var field in baseType.GetFields(flags))
        if (field.FieldType == referenceType && !field.IsInitOnly &&
            !field.IsDefined(typeof(System.NonSerializedAttribute), false) &&
            (field.IsPublic || field.IsDefined(typeof(UnityEngine.SerializeField), false)))
            candidates.Add(field.Name);
if (fieldName == "" && candidates.Count == 1)
    fieldName = candidates[0];
if (System.Linq.Enumerable.Count(candidates, candidate => candidate == fieldName) != 1)
    throw new System.InvalidOperationException("Specify one serialized " + referenceKind + " field. Candidates: " +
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

ASSIGN_COLOR = Path(__file__).with_name("unity_urp_surface_material.cs").read_text() + """
var renderers = new System.Collections.Generic.List<UnityEngine.Renderer>();
foreach (var path in rendererPaths)
{
    var result = FindObject(path).GetComponents<UnityEngine.Renderer>();
    if (result.Length != 1 || result[0].sharedMaterials.Length <= slot || result[0].sharedMaterials[slot] == null)
        throw new System.InvalidOperationException("Expected one renderer with an assigned material in the slot: " + path);
    renderers.Add(result[0]);
}
var original = renderers[0].sharedMaterials[slot];
var requireLit = System.Linq.Enumerable.Any(renderers, RequiresUrpLit);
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
    if (requireLit && asset.shader.name != "Universal Render Pipeline/Lit")
        throw new System.InvalidOperationException("The existing output does not use URP Lit. Choose a new material path.");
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
    asset = CloneSurfaceMaterial(original, requireLit);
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
    shader = asset.shader.name, changed = true, verified = !scene.isDirty };
"""


def hierarchy_path(value):
    if not isinstance(value, str) or not value.startswith("/") or not all(value[1:].split("/")):
        raise ValueError("Use a full, root-prefixed hierarchy path from scene_get_hierarchy.")
    return value


next(tool for tool in SCENE_TOOLS if tool["name"] == "offset_local_transform")["inputSchema"]["properties"]["rotation_offset"] = {
    **VECTOR, "description": "Optional local Euler degree offsets as [X, Y, Z].",
}

WIRING_SCHEMA = next(tool for tool in SCENE_TOOLS if tool["name"] == "attach_and_wire")["inputSchema"]
WIRING_SCHEMA["required"].remove("script")
WIRING_SCHEMA["properties"]["script"]["description"] = (
    "Existing .cs asset path when attaching a script. Provide script or component, never both."
)
WIRING_SCHEMA["properties"]["component"] = {
    "type": "string",
    "description": "Exact class name or fully qualified type of an already attached MonoBehaviour. "
                   "Use for wiring only; Unity resolves its source. Provide component or script, never both.",
}
WIRING_SCHEMA["properties"]["field"] = {
    "type": "string",
    "description": "Exact serialized GameObject field name. Omit when the script has only one.",
}
next(tool for tool in SCENE_TOOLS if tool["name"] == "instantiate_prefab")["inputSchema"]["properties"]["rotation"] = {
    **VECTOR, "description": "Optional world Euler rotation in degrees, as [X, Y, Z].",
}
next(tool for tool in SCENE_TOOLS if tool["name"] == "instantiate_prefab")["inputSchema"]["properties"]["on_top_of"] = {
    **NODE, "description": "Optional floor object. Keep explicit X/Z and seat the renderer bounds on its box collider.",
}
next(tool for tool in SCENE_TOOLS if tool["name"] == "instantiate_prefab")["inputSchema"]["properties"]["fit_on_support"] = {
    "type": "boolean", "description": "Fit a proposed pose to the support when the brief leaves exact coordinates open.",
}
next(tool for tool in SCENE_TOOLS if tool["name"] == "instantiate_prefab")["inputSchema"]["properties"]["clear_of"] = {
    **NODE, "description": "Existing scene object that the new instance must be clear of.",
}


next(tool for tool in SCENE_TOOLS if tool["name"] == "attach_and_wire")["inputSchema"]["properties"]["reference_type"] = {
    "type": "string", "enum": ["GameObject", "Rigidbody"],
    "description": "Type of reference to assign. Omit for GameObject.",
}

next(tool for tool in SCENE_TOOLS if tool["name"] == "create_primitive")["inputSchema"]["properties"]["replace_shape"] = {
    "type": "string", "enum": ["Cube", "Sphere", "Capsule", "Cylinder", "Plane", "Quad"],
    "description": "Optional existing shape to replace at this exact root name. Omit for creation only.",
}


def new_scene_arguments(project, arguments):
    if arguments.keys() != {"scene", "template"}:
        raise ValueError("Provide exactly scene and template.")
    path = Path(arguments["scene"])
    folder = (project / path.parent).resolve()
    if (not path.parts or path.parts[0] != "Assets" or ".." in path.parts or path.suffix != ".unity"
            or not folder.is_relative_to(project / "Assets") or not folder.is_dir()
            or (project / path).exists() or (project / path).is_symlink()):
        raise ValueError("Choose an unused .unity path in an existing folder under Assets.")
    template = arguments["template"]
    if template not in {"empty", "default"}:
        raise ValueError("Choose empty or default scene template.")
    return path.as_posix(), template


def vector(value):
    if (not isinstance(value, list) or len(value) != 3 or
            any(type(axis) not in {int, float} or abs(axis) > 3.4e38 or not math.isfinite(axis) for axis in value)):
        raise ValueError("Provide three finite Unity coordinates.")
    return value


def scene_code(name, arguments, project, asset_path):
    schema = next(tool["inputSchema"] for tool in SCENE_TOOLS if tool["name"] == name)
    if not set(schema["required"]) <= arguments.keys() <= schema["properties"].keys():
        raise ValueError("Provide the required fields listed in the tool schema.")
    scene_arg = Path(arguments["scene"])
    if scene_arg.is_absolute():
        scene_arg = scene_arg.resolve().relative_to(project)
    scene = asset_path(project, scene_arg.as_posix(), ".unity")
    inputs = {"scenePath": scene}
    operation = ATTACH_AND_WIRE
    if name in {"instantiate_prefab", "create_primitive"}:
        instance_name = arguments["name"]
        if not isinstance(instance_name, str) or not instance_name.strip() or "/" in instance_name:
            raise ValueError("Use one nonempty GameObject name without hierarchy separators.")
        inputs.update(instanceName=instance_name, coordinates=vector(arguments["position"]))
        if name == "create_primitive":
            shape = arguments["shape"]
            size = vector(arguments["scale"])
            if shape not in {"Cube", "Sphere", "Capsule", "Cylinder", "Plane", "Quad"} or min(size) <= 0:
                raise ValueError("Choose a supported primitive shape and positive scale.")
            replaced = arguments.get("replace_shape", "")
            if replaced not in {"", "Cube", "Sphere", "Capsule", "Cylinder", "Plane", "Quad"}:
                raise ValueError("Choose a supported existing primitive shape.")
            inputs.update(primitiveShape=shape, size=size, replaceShape=replaced)
            operation = CREATE_PRIMITIVE
        else:
            prefab = Path(arguments["prefab"])
            if prefab.is_absolute():
                prefab = prefab.resolve().relative_to(project)
            inputs["prefabPath"] = asset_path(project, prefab.as_posix(), ".prefab")
            for argument, parameter in (("clear_of", "clearOfPath"), ("on_top_of", "supportPath")):
                value = arguments.get(argument, "")
                inputs[parameter] = "" if value == "" else hierarchy_path(value)
            inputs["rotationDegrees"] = vector(arguments["rotation"]) if "rotation" in arguments else []
            fit = arguments.get("fit_on_support", False)
            if type(fit) is not bool or (fit and not inputs["supportPath"]):
                raise ValueError("fit_on_support requires a named support.")
            inputs["fitOnSupport"] = fit
            operation = INSTANTIATE
    elif name == "offset_local_transform":
        inputs.update(targetPath=hierarchy_path(arguments["target"]), coordinates=vector(arguments["position_offset"]),
                      rotationDegrees=vector(arguments["rotation_offset"]) if "rotation_offset" in arguments else [])
        operation = OFFSET_LOCAL_TRANSFORM
    elif name == "attach_and_wire":
        field = arguments.get("field", "")
        if not isinstance(field, str) or (field and not re.fullmatch(r"[A-Za-z_]\w*", field, re.ASCII)):
            raise ValueError("Provide the exact serialized field identifier.")
        if ("script" in arguments) == ("component" in arguments):
            raise ValueError("Provide exactly one of script (asset path) or component (existing type).")
        component = arguments.get("component", "")
        if "component" in arguments and (not isinstance(component, str) or
                not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", component, re.ASCII)):
            raise ValueError("Provide the name of an existing MonoBehaviour type.")
        script_path = ""
        if "script" in arguments:
            script = Path(arguments["script"])
            if script.is_absolute():
                script = script.resolve()
                if not script.is_relative_to(project / "Assets"):
                    raise ValueError("Script path must be inside the current project's Assets directory.")
                script = script.relative_to(project)
            script_path = asset_path(project, script.as_posix(), ".cs")
        reference_type = arguments.get("reference_type", "GameObject")
        if reference_type not in {"GameObject", "Rigidbody"}:
            raise ValueError("Choose GameObject or Rigidbody reference type.")
        inputs.update(referenceKind=reference_type, objectPath=hierarchy_path(arguments["owner"]),
                      targetPath=hierarchy_path(arguments["reference"]), fieldName=field,
                      scriptPath=script_path, componentName=component)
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
            element_type = "double" if key in {"coordinates", "size", "rotationDegrees"} else "string"
            literal = f"new {element_type}[] {{ {', '.join(map(json.dumps, value))} }}"
        else:
            literal = json.dumps(value)
        declarations.append(f"var {key} = {literal};")
    return "\n".join(declarations) + SCENE_SETUP + operation
