"""Assemble and verify the packaged M4 baselines in a blank scene."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from unity_command_error import run_editor_eval
from unity_module_contract import verify_contract
from unity_slice_workflow import TOOLS, play_probe


REQUEST = re.compile(
    r'^\s*["\x27]?(?:please\s+)?(?:build|create|assemble) (?:a|the) '
    r'(2d side-view|3d third-person) prototype (?:at|in) '
    r'(Assets/[\w./ -]+\.unity)(?: using the reusable ModuForge packages)?[.!]?["\x27]?\s*$',
    re.IGNORECASE,
)
REPLAY = re.compile(
    r'^\s*["\x27]?replay the (2d side-view|3d third-person) prototype at '
    r'(Assets/[\w./ -]+\.unity)[.!]?["\x27]?\s*$',
    re.IGNORECASE,
)
RECIPES = {
    "2d side-view": ("com.moduforge.gameplay.character", "side-view"),
    "3d third-person": ("com.moduforge.gameplay.character3d", "third-person"),
}


def recipe_preflight(project, selection):
    package, name = RECIPES[selection]
    asset = f"Packages/{package}/Recipes/{name}.json"
    recipe = run_editor_eval(project, f"""
var info = UnityEditor.PackageManager.PackageInfo.FindForAssetPath({json.dumps(asset)});
if (info == null) return new {{ content = "" }};
var file = System.IO.Path.Combine(info.resolvedPath, "Recipes", {json.dumps(name + ".json")});
return new {{ content = System.IO.File.Exists(file) ? System.IO.File.ReadAllText(file) : "" }};
""", timeout=12)
    if not recipe["content"]:
        raise ValueError(f"Installed recipe unavailable: {asset}")
    recipe = json.loads(recipe["content"])
    dimension = selection[:2]
    if recipe["schemaVersion"] != 1 or recipe["dimension"] != dimension or recipe["controllerPackage"] != package:
        raise ValueError(f"Unsupported recipe or package declaration: {asset}")
    packages = [package, *recipe["sharedPackages"], "com.unity.inputsystem"]
    if dimension == "2d":
        packages.append("com.moduforge.gameplay.primitives2d")
    types = [recipe[section]["component"] for section in ("actor", "camera", "input", "run", "objectives", "ui")]
    effect = recipe["objectives"]["pickupEffect"]
    packages.append(effect["package"])
    types.extend((recipe["objectives"]["triggerAdapter"], effect["component"]))
    checks = run_editor_eval(project, f"""
var requiredPackages = new string[] {{ {", ".join(map(json.dumps, packages))} }};
var requiredTypes = new string[] {{ {", ".join(map(json.dumps, types))} }};
var missing = new System.Collections.Generic.List<string>();
foreach (var package in requiredPackages)
    if (UnityEditor.PackageManager.PackageInfo.FindForAssetPath("Packages/" + package + "/package.json") == null)
        missing.Add(package);
foreach (var type in requiredTypes)
{{
    bool found = false;
    foreach (var assembly in System.AppDomain.CurrentDomain.GetAssemblies())
        if (assembly.GetType(type) != null) {{ found = true; break; }}
    if (!found) missing.Add(type);
}}
return new {{ missing }};
""", timeout=12)
    if checks["missing"]:
        raise ValueError("Missing dependencies: " + ", ".join(checks["missing"]))
    return recipe


def saved_spec(target, recipe):
    def reference(path, kind):
        return {"path": "/" + path, "type": kind}

    def entry(name, *components, **properties):
        return {"path": "/" + name, "components": [
            {"type": component} if isinstance(component, str) else component for component in components
        ], **properties}

    def fields(component, **bindings):
        return {"type": component, "fields": bindings}

    two_d = recipe["dimension"] == "2d"
    run_type = recipe["run"]["component"]
    run = reference("Run", run_type)
    collider = "UnityEngine.BoxCollider2D" if two_d else "UnityEngine.BoxCollider"
    player = reference("Player", "UnityEngine.Transform")
    actor = recipe["actor"]["component"]
    effect = recipe["objectives"]["pickupEffect"]["component"]
    effect_path = "Player/Player Visual" if two_d else "Pickup/Pickup Effect"
    objects = [
        entry("Player", *(f"UnityEngine.{kind}" for kind in recipe["actor"]["physics"]),
              fields(actor, run=run, spawnPoint=reference("Spawn", "UnityEngine.Transform")),
              fields(recipe["input"]["component"], actor=reference("Player", actor))),
        entry("Main Camera", "UnityEngine.Camera", fields(recipe["camera"]["component"], target=player)),
        entry("Run", run_type),
        entry(effect_path, effect),
        entry("HUD", "UnityEngine.UIElements.UIDocument", fields(recipe["ui"]["component"], run=run)),
        *(entry(name, collider, **({"visibleBox2D": True} if two_d else {})) for name in ("Ground", "Obstacle")),
        *(entry(name, recipe["objectives"]["triggerAdapter"], fields(recipe["objectives"]["component"], run=run),
                **({"hasTriggerCollider2D": True} if two_d else {})) for name in ("Pickup", "Exit", "Hazard")),
    ]
    return {"asset": target, "roots": ["Spawn", *(obj["path"][1:] for obj in objects if obj["path"].count("/") == 1), *([] if two_d else ["Light"])], "objects": objects}


def run_m4(project, brief):
    replay = REPLAY.fullmatch(brief)
    match = replay or REQUEST.fullmatch(brief)
    if not match:
        return None
    selection, target = match.groups()
    selection = selection.lower()
    scene = project / target
    panel = scene.with_name(scene.stem + "-Panel.asset")
    artifacts = (scene, panel, Path(str(scene) + ".meta"), Path(str(panel) + ".meta"))
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-m4-workflow-"))
    result = {"route": "m4_prototype", "stage": "preflight", "target": target,
              "executed": False, "verified": False, "replay": replay is not None, "evidence": str(evidence)}

    def save(name, data):
        (evidence / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")

    def hashes():
        return {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in artifacts if path.exists()}

    try:
        if (".." in Path(target).parts or not scene.resolve().is_relative_to(project / "Assets")
                or not scene.parent.is_dir()):
            raise ValueError("Choose a Unity scene path in an existing Assets folder.")
        if replay and not all(path.is_file() for path in artifacts):
            raise ValueError("Replay requires a saved M4 scene and its companion panel asset.")
        if not replay and any(path.exists() for path in artifacts):
            raise ValueError("Choose an unused scene path in an existing Assets folder.")
        recipe = recipe_preflight(project, selection)
        save("recipe", recipe)
        two_d = str(recipe["dimension"] == "2d").lower()
        mode = f"var twoD = {two_d};\n"
        if not replay:
            header = (f"var destination = {json.dumps(target)};\n"
                      f"var panelPath = {json.dumps(panel.relative_to(project).as_posix())};\n"
                      f"var recipe = Newtonsoft.Json.Linq.JObject.Parse({json.dumps(json.dumps(recipe))});\n" + mode)
            result["stage"] = "assembly"
            assembly = run_editor_eval(project, header + (TOOLS / "unity_m4_assembly.cs").read_text(), timeout=65)
            result["executed"] = assembly["saved"] is True
            if not result["executed"]:
                raise ValueError("Unity did not confirm scene assembly.")
        result["stage"] = "saved_verification"
        save("expected", saved_spec(target, recipe))
        saved = verify_contract(project, evidence / "expected.json")
        save("saved", saved)
        if not saved["passed"]:
            failed = [key for key, passed in saved.get("checks", {}).items() if not passed]
            raise ValueError("Saved checks failed: " + (", ".join(failed) or str(saved.get("unavailable"))))
        result["savedChecks"] = len(saved["checks"])
        result["stage"] = "play_mode"
        original = hashes()
        runtime = play_probe(project, target, evidence.name, evidence, probe="unity_m4_play_probe.cs",
                             variables=mode, receipt_timeout=45)
        save("runtime", runtime)
        if hashes() != original:
            raise ValueError("Play Mode changed a saved scene or panel asset.")
        if not runtime["passed"]:
            failed = [name for name, passed in runtime.items()
                      if passed is False and name != "passed"]
            details = runtime["error"] or ", ".join([*runtime["errors"], *failed])
            raise ValueError(f"Play Mode failed in {runtime['phase']}: {details}")
        result.update(stage="complete", verified=True)
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    result["outputPresent"] = [str(path.relative_to(project)) for path in artifacts if path.exists()]
    save("result", result)
    return result
