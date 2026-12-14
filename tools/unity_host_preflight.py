"""Verify the reviewed CharacterEditorPackage grounded ability host contract."""

import json
from pathlib import Path
import re

from unity_command_error import UnityCommandTimeout, run_editor_eval


PACKAGE = "Assets/CharacterEditorPackage/"
ABILITY = re.compile(r"Assets/CharacterEditorPackage/Prefabs/AbilityModules/[^\n]+?\.prefab\b")
SCENE = re.compile(r"\bAssets/(?:(?!\bAssets/|\.(?:prefab|cs)\b)[\w./ -])+?\.unity\b")
HOST_PREFAB = re.compile(r"\bin (Assets/(?:(?!\bAssets/)[\w./ -])+?\.prefab)\b")
HOST_SELECTOR = re.compile(r"\bhost\s+(/[^\s,;]+)|\btagged\s+([\w-]+)", re.I)


def scene_host_request(brief):
    scenes = set(SCENE.findall(brief)) or set(HOST_PREFAB.findall(brief))
    match = HOST_SELECTOR.search(brief)
    if len(scenes) != 1 or match is None:
        return None
    return next(iter(scenes)), {"path": match[1]} if match[1] else {"tag": match[2]}


def check_host(project, module, asset, selector, *, register=False):
    for value, suffixes in ((module, {".prefab"}), (asset, {".prefab", ".unity"})):
        path = Path(value)
        root = project / "Assets"
        if (not path.parts or path.parts[0] != "Assets" or ".." in path.parts
                or not (project / path).resolve().is_relative_to(root) or path.suffix not in suffixes):
            raise ValueError("Use a project-relative Unity asset path under Assets.")
    if set(selector) not in ({"path"}, {"tag"}) or not all(
        isinstance(value, str) and value.strip() for value in selector.values()
    ):
        raise ValueError("Identify the exact host hierarchy path or a unique tag.")
    if register:
        resolved = (project / asset).resolve()
        if not asset.endswith(".prefab") or resolved.is_relative_to(project / PACKAGE):
            raise ValueError("Registration needs an editable host prefab outside CharacterEditorPackage.")
    if not module.startswith(PACKAGE + "Prefabs/AbilityModules/"):
        return {"status": "unknown", "module": module, "asset": asset,
                "reason": "No reviewed host contract for this module path."}
    values = {"modulePath": module, "hostAsset": asset, "hostPath": selector.get("path", ""),
              "tag": selector.get("tag", ""), "codeRoot": PACKAGE + "Code/"}
    code = "".join(f"var {key} = {json.dumps(value, ensure_ascii=False)};\n"
                   for key, value in values.items())
    code += f"var register = {str(register).lower()};\n"
    code += r"""
System.Type TypeAt(string script) =>
    UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>(codeRoot + script)?.GetClass();
var ability = TypeAt("AbilityModules/GroundedControllerAbilityModule.cs");
var controller = TypeAt("EntityControllers/GroundedCharacterController.cs");
var capsule = TypeAt("Physics/CapsuleController/ControlledCapsuleCollider.cs");
var module = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(modulePath);
var unknown = new { status = "unknown", module = modulePath, asset = hostAsset,
    reason = "Module asset or reviewed grounded ability contract could not be resolved." };
if (module == null || ability == null || controller == null || capsule == null) return unknown;
var supported = System.Array.FindAll(module.GetComponentsInChildren<UnityEngine.MonoBehaviour>(true),
    candidate => candidate != null && candidate.GetType() != ability && ability.IsInstanceOfType(candidate));
if (supported.Length != 1) return unknown;

var preview = default(UnityEngine.SceneManagement.Scene);
UnityEngine.GameObject contents = null;
string PathOf(UnityEngine.Transform t) => t.parent == null ? "/" + t.name : PathOf(t.parent) + "/" + t.name;
try
{
    UnityEngine.GameObject[] roots;
    if (hostAsset.EndsWith(".unity"))
    {
        if (!UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>(hostAsset))
            return new { status = "unknown", asset = hostAsset, reason = "Scene asset is missing." };
        var loaded = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(hostAsset);
        if (loaded.IsValid() && loaded.isDirty)
            return new { status = "unknown", asset = hostAsset, reason = "Scene has unsaved changes." };
        preview = UnityEditor.SceneManagement.EditorSceneManager.OpenPreviewScene(hostAsset);
        roots = preview.GetRootGameObjects();
    }
    else
    {
        var root = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(hostAsset);
        if (root == null)
            return new { status = "unknown", asset = hostAsset, reason = "Host prefab is missing." };
        if (register)
        {
            var stage = UnityEditor.SceneManagement.PrefabStageUtility.GetCurrentPrefabStage();
            if (stage != null && stage.assetPath == hostAsset)
                return new { status = "unknown", asset = hostAsset, reason = "Close the host prefab stage before registration." };
            if (UnityEditor.PrefabUtility.GetPrefabAssetType(root) != UnityEditor.PrefabAssetType.Regular)
                return new { status = "unknown", asset = hostAsset, reason = "Registration supports a regular prefab." };
            contents = UnityEditor.PrefabUtility.LoadPrefabContents(hostAsset);
            roots = new [] { contents };
        }
        else roots = new [] { root };
    }
    var targets = new System.Collections.Generic.List<UnityEngine.GameObject>();
    foreach (var root in roots)
    foreach (var t in root.GetComponentsInChildren<UnityEngine.Transform>(true))
        if (hostPath.Length > 0 ? PathOf(t) == hostPath : t.gameObject.tag == tag) targets.Add(t.gameObject);
    if (targets.Count != 1) return new { status = "unknown", asset = hostAsset,
        reason = "Target host must resolve uniquely.", matches = targets.Count };
    var target = targets[0];
    var hosts = target.GetComponents(controller);
    var violations = new System.Collections.Generic.List<string>();
    string controlledCollider = null;
    string abilityManager = null;
    int slotCount = 0;
    int matchingSlots = 0;
    int sameTypeSlots = 0;
    bool changed = false;
    if (hosts.Length != 1)
        violations.Add("Expected one " + controller.FullName + " on " + PathOf(target.transform) +
            ", found " + hosts.Length + ".");
    else
    {
        using var serialized = new UnityEditor.SerializedObject(hosts[0]);
        var collider = serialized.FindProperty("m_ControlledCollider")?.objectReferenceValue;
        var manager = serialized.FindProperty("m_AbilityManager")?.objectReferenceValue;
        controlledCollider = collider?.GetType().FullName;
        abilityManager = manager?.GetType().FullName;
        if (!capsule.IsInstanceOfType(collider))
            violations.Add("m_ControlledCollider must reference a " + capsule.FullName + ".");
        if (manager == null) violations.Add("m_AbilityManager must reference the ability manager.");
        else
        {
            using var managerData = new UnityEditor.SerializedObject(manager);
            var slots = managerData.FindProperty("m_AbilitySlots");
            if (slots == null || !slots.isArray)
                violations.Add("The ability manager has no supported m_AbilitySlots array.");
            else
            {
                slotCount = slots.arraySize;
                for (int i = 0; i < slotCount; i++)
                {
                    var field = slots.GetArrayElementAtIndex(i).FindPropertyRelative("m_AbilityModulePrefab");
                    if (field == null || field.propertyType != UnityEditor.SerializedPropertyType.ObjectReference)
                    {
                        violations.Add("Ability slot " + i + " has an unsupported module reference.");
                        continue;
                    }
                    var existing = field.objectReferenceValue;
                    if (existing == supported[0]) matchingSlots++;
                    if (existing != null && existing.GetType() == supported[0].GetType()) sameTypeSlots++;
                }
                if (sameTypeSlots > 1 || sameTypeSlots > matchingSlots)
                    violations.Add("The ability manager already contains a duplicate or different prefab of this ability type.");
                if (register && (!(manager is UnityEngine.Component managerComponent)
                    || managerComponent.gameObject.scene != contents.scene
                    || !managerComponent.transform.IsChildOf(contents.transform)))
                    violations.Add("The ability manager is outside the editable host prefab.");
                if (register && violations.Count == 0 && matchingSlots == 0)
                {
                    slots.InsertArrayElementAtIndex(slotCount);
                    var addedSlot = slots.GetArrayElementAtIndex(slotCount);
                    addedSlot.FindPropertyRelative("m_AbilityModulePrefab").objectReferenceValue = supported[0];
                    var display = addedSlot.FindPropertyRelative("m_IsFoldingOut");
                    if (display != null) display.boolValue = false;
                    managerData.ApplyModifiedPropertiesWithoutUndo();
                    UnityEditor.PrefabUtility.SaveAsPrefabAsset(contents, hostAsset, out bool saved);
                    if (!saved) throw new System.InvalidOperationException("Unity did not save the host prefab.");
                    changed = true;
                    slotCount++;
                    matchingSlots++;
                }
            }
        }
    }
    return new { status = violations.Count == 0 ? "compatible" : "incompatible", asset = hostAsset,
        module = modulePath, moduleType = supported[0].GetType().FullName, target = PathOf(target.transform),
        requiredHost = controller.FullName, requiredCollider = capsule.FullName,
        controlledCollider, abilityManager, violations, slotCount, matchingSlots, changed,
        registration = violations.Count > 0 ? "blocked" : matchingSlots == 1 ? "registered" : "unregistered" };
}
finally
{
    if (contents != null) UnityEditor.PrefabUtility.UnloadPrefabContents(contents);
    if (preview.IsValid()) UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(preview);
}
"""
    return run_editor_eval(project, code, timeout=90 if register else 25)

def register_ability(project, module, asset, selector):
    before = check_host(project, module, asset, selector)
    if before["status"] != "compatible":
        return before
    if before["registration"] == "registered":
        return {**before, "changed": False, "verified": True}
    try:
        applied = check_host(project, module, asset, selector, register=True)
    except UnityCommandTimeout:
        # A timed-out write may still land. Inspect saved state before any retry.
        verified = check_host(project, module, asset, selector)
        if (verified.get("registration") == "registered" and verified.get("matchingSlots") == 1
                and verified.get("slotCount") == before["slotCount"] + 1):
            return {**verified, "changed": True, "verified": True, "confirmedAfterTimeout": True}
        raise
    if applied["status"] != "compatible":
        return applied
    verified = check_host(project, module, asset, selector)
    if (verified.get("registration") != "registered" or verified.get("matchingSlots") != 1
            or verified.get("slotCount") != applied["slotCount"]):
        raise ValueError("Could not verify the saved ability manager slot.")
    return {**verified, "changed": applied["changed"], "verified": True}
