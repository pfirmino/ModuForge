"""Read a scene's colocated module contract and materialize a verified copy."""

import json
from pathlib import Path
import re
import subprocess

from unity_command_error import run_editor_eval
from unity_workflow_state import record_tool, remaining_time


ROUTE = re.compile(
    r'^\s*["\x27]?assemble (?:a|an) (?:disposable|isolated) copy of '
    r'(Assets/[\w./ -]+?\.unity) (?:at|to) (Assets/[\w./ -]+?\.unity) '
    r'using its module contract[.!]?\s*["\x27]?\s*$', re.I,
)
VERIFIER = Path(__file__).with_name("unity-verify")


def verify_contract(project, contract_path, asset=None):
    command = [str(VERIFIER), str(contract_path), "--project", str(project)]
    if asset is not None:
        command += ["--asset", asset]
    record_tool("unity.saved_contract")
    result = subprocess.run(command, text=True, capture_output=True, timeout=remaining_time(48))
    if result.returncode not in {0, 1, 2}:
        raise ValueError("The saved-state verifier exited unexpectedly.")
    return json.loads(result.stdout)


def assemble_contract(project, source, target):
    result = {"route": "module_assembly", "source": source, "target": target,
              "executed": False, "verified": False}
    for asset in (source, target):
        path = Path(asset)
        if (".." in path.parts or not (project / asset).resolve().is_relative_to(project / "Assets")
                or path.suffix.lower() != ".unity"):
            raise ValueError("Use scene paths inside the project's Assets folder.")
    if source == target or (project / target).exists() or (project / (target + ".meta")).exists():
        raise ValueError("Use a new disposable scene path.")
    if not (project / target).parent.is_dir():
        raise ValueError("The destination folder must already exist.")
    contract_path = project / Path(source).with_suffix(".moduforge.json")
    if not contract_path.is_file() or not contract_path.resolve().is_relative_to(project / "Assets"):
        return {**result, "reason": "No colocated module contract was found."}
    result["contract"] = contract_path.relative_to(project).as_posix()
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    if (contract.get("schemaVersion") != 1 or contract.get("asset") != source
            or not contract.get("objects")):
        return {**result, "reason": "The colocated contract does not describe the source scene."}
    preflight = verify_contract(project, contract_path)
    result["preflight"] = {key: value for key, value in preflight.items() if key != "observed"}
    if not preflight["passed"]:
        checks = preflight.get("checks", {})
        failed = {name for name, passed in checks.items() if not passed}
        observed = {(item["path"], component["type"]): component.get("fields", {})
                    for item in preflight.get("observed", {}).get("objects", [])
                    for component in item["components"]}
        result["failedBindings"] = [
            {"check": f"{item['path']}:{component['type']}:{field}",
             "expected": expected, "actual": observed.get((item["path"], component["type"]), {}).get(field)}
            for item in contract["objects"] for component in item.get("components", [])
            for field, expected in component.get("fields", {}).items()
            if f"{item['path']}:{component['type']}:{field}" in failed
            and checks.get(f"{item['path']}:unique") and checks.get(f"{item['path']}:{component['type']}:count")
        ]
        return {**result, "reason": "Source module preflight failed before assembly."}
    code = f"var source = {json.dumps(source)};\nvar destination = {json.dumps(target)};\n"
    code += r"""
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Stop Play Mode before assembling a disposable scene.");
var loaded = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(source);
if (loaded.IsValid() && loaded.isDirty)
    throw new System.InvalidOperationException("The source scene has unsaved edits.");
if (UnityEditor.AssetDatabase.LoadMainAssetAtPath(destination) != null ||
    System.IO.File.Exists(destination) || System.IO.File.Exists(destination + ".meta"))
    throw new System.InvalidOperationException("The target path already exists.");
if (!UnityEditor.AssetDatabase.CopyAsset(source, destination))
    throw new System.InvalidOperationException("Unity could not create the disposable scene.");
return new { copied = true };
"""
    result["executed"] = run_editor_eval(project, code, timeout=45).get("copied") is True
    saved = verify_contract(project, contract_path, target)
    result["saved"] = {key: value for key, value in saved.items() if key != "observed"}
    result["verified"] = result["executed"] and saved["passed"]
    return result
