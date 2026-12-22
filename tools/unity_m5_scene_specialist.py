"""Bounded scene prototyping operations and focused runtime verification."""

import json
from pathlib import Path
import re
import subprocess
import tempfile

from unity_command_error import run_editor_eval
from unity_slice_workflow import play_probe

ROOT = Path(__file__).resolve().parent.parent
TARGET = r' in (Assets/[\w ./-]+?\.unity) on ([\w -]+?)'
REQUESTS = {
    "sound": re.compile(r'^\s*["\x27]?configure prototype sound' + TARGET +
                        r' using (Assets/[\w ./-]+?\.(?:wav|ogg|mp3)) at volume (\d+(?:\.\d+)?) '
                        r'(looping|once)(?: through (Assets/[\w ./-]+?\.mixer) group ([\w -]+?))?[.!]?["\x27]?\s*$', re.I),
    "particles": re.compile(r'^\s*["\x27]?configure prototype particles' + TARGET +
                            r' with (\d+) particles colored (#[0-9a-fA-F]{6})[.!]?["\x27]?\s*$', re.I),
    "material": re.compile(r'^\s*["\x27]?configure prototype material' + TARGET +
                           r' colored (#[0-9a-fA-F]{6})[.!]?["\x27]?\s*$', re.I),
    "shader": re.compile(r'^\s*["\x27]?configure prototype shader pulse' + TARGET +
                         r' colored (#[0-9a-fA-F]{6})[.!]?["\x27]?\s*$', re.I),
    "animation": re.compile(r'^\s*["\x27]?configure prototype vertical animation' + TARGET +
                            r' by (\d+(?:\.\d+)?) meters? in (\d+(?:\.\d+)?) seconds? '
                            r'(looping|once)[.!]?["\x27]?\s*$', re.I),
}


def run_m5_scene_specialist(project, brief, asset_path):
    matched = next(((operation, pattern.fullmatch(brief)) for operation, pattern in REQUESTS.items()
                    if pattern.fullmatch(brief)), None)
    if not matched:
        return None
    operation, match = matched
    destination, target_name, *values = match.groups()
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-m5-scene-"))
    result = {"route": "m5_scene_specialist", "operation": operation, "stage": "preflight",
              "verified": False, "scene": destination, "evidence": str(evidence),
              "specialist": {"sound": "sound designer", "particles": "VFX and materials",
                             "material": "VFX and materials", "shader": "VFX and materials",
                             "animation": "animation"}[operation]}
    try:
        destination = asset_path(project, destination, ".unity")
        resource, mixer_path, group_name, material_path, color = "", "", "", "", ""
        amount, distance, loop = 0.0, 0.0, False
        if operation == "sound":
            resource, raw, mode, mixer_path, group_name = values
            resource = asset_path(project, resource, Path(resource).suffix.lower())
            amount, loop = float(raw), mode.lower() == "looping"
            if not 0 <= amount <= 1:
                raise ValueError("Volume must be between 0 and 1.")
            if mixer_path:
                mixer_path = asset_path(project, mixer_path, ".mixer")
                result["specialist"] = "sound mixing"
            else:
                result["specialist"] = "sound designer"
        elif operation == "particles":
            amount, color = int(values[0]), values[1]
            if not 1 <= amount <= 200:
                raise ValueError("Use 1–200 particles.")
        elif operation in {"material", "shader"}:
            color = values[0]
            material_path = f"Assets/{Path(destination).stem}-{target_name}-{operation}.mat"
        else:
            distance, amount = map(float, values[:2])
            loop = values[2].lower() == "looping"
            if not 0.1 <= distance <= 10 or not 0.4 <= amount <= 5:
                raise ValueError("Use a sensible movement distance and clip duration.")
            resource = f"Assets/{Path(destination).stem}-{target_name}.anim"
        header = "".join(f"var {name} = {json.dumps(value)};\n" for name, value in {
            "destination": destination, "targetName": target_name,
        }.items())
        run_editor_eval(project, header + """
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before configuring the scene.");
for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
    if (UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
        throw new System.InvalidOperationException("Save open scene edits before configuring a prototype.");
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
if (!scene.isLoaded) scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(destination);
if (System.Array.FindAll(scene.GetRootGameObjects(), item => item.name == targetName).Length != 1)
    throw new System.InvalidOperationException("Expected one target root.");
return true;
""", timeout=15)
        required_modules = {"sound": ["com.unity.modules.audio"], "animation": ["com.unity.modules.animation"],
                            "particles": ["com.unity.modules.particlesystem", "com.moduforge.prototyping"]}
        for module in required_modules.get(operation, []):
            run_editor_eval(project, f"""
var packages = UnityEditor.PackageManager.PackageInfo.GetAllRegisteredPackages();
if (!System.Array.Exists(packages, package => package.name == {json.dumps(module)}))
    throw new System.InvalidOperationException("Required Unity built-in package is missing: " + {json.dumps(module)});
return true;
""", timeout=15)
        if operation == "shader":
            resource = "Assets/ModuForge/PrototypePulse.shader"
            if (project / "Assets/ModuForge-PrototypePulse.shader").is_file():
                resource = "Assets/ModuForge-PrototypePulse.shader"
            source = (ROOT / "packages/com.moduforge.prototyping/Runtime/Shaders/PrototypePulse.shader").read_text()
            run_editor_eval(project, f"""
var path = {json.dumps(resource)};
var source = {json.dumps(source)};
if (System.IO.File.Exists(path) && System.IO.File.ReadAllText(path) != source)
    throw new System.InvalidOperationException("The shader path is occupied by a different asset.");
if (!System.IO.File.Exists(path))
{{
    if (!UnityEditor.AssetDatabase.IsValidFolder("Assets/ModuForge"))
        UnityEditor.AssetDatabase.CreateFolder("Assets", "ModuForge");
    System.IO.File.WriteAllText(path, source);
}}
UnityEditor.AssetDatabase.ImportAsset(path, UnityEditor.ImportAssetOptions.ForceSynchronousImport);
return true;
""", timeout=25)
        config = {"operation": operation, "resource": resource, "mixerPath": mixer_path or "",
                  "groupName": group_name or "", "materialPath": material_path, "color": color,
                  "amount": amount, "distance": distance, "loop": loop}
        variables = "".join(f"var {key} = {json.dumps(value)};\n" for key, value in config.items()
                            if key not in {"amount", "distance"})
        variables += f"float amount = {amount}f;\nfloat distance = {distance}f;\n"
        result["stage"] = "assembly"
        result["saved"] = run_editor_eval(project, header + variables +
            (ROOT / "tools/unity_m5_scene_specialist.cs").read_text(), timeout=45)
        if not result["saved"]["saved"]:
            raise ValueError("Unity did not save the scene.")
        result["stage"] = "play_mode"
        result["runtime"] = play_probe(project, destination, evidence.name, evidence,
                                       probe="unity_m5_specialist_probe.cs",
                                       variables=f"var targetName = {json.dumps(target_name)};\n"+variables,
                                       receipt_timeout=20)
        if not result["runtime"]["passed"]:
            raise ValueError("The focused runtime verification did not pass.")
        result.update(stage="complete", verified=True)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    (evidence / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
