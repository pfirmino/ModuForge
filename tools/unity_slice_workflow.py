"""Assemble and exercise a reviewed blank-scene recipe through Unity Pipeline."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from unity_command_error import run_editor_eval, unity_command_error
from unity_module_contract import verify_contract
from unity_slice_preflight import preflight, playable_build_request
from unity_workflow_state import record_tool, restore_scope, WorkflowBudgetExceeded, remaining_time


TOOLS = Path(__file__).resolve().parent


def pipeline(project, *arguments):
    record_tool("unity." + ".".join(arguments[:2]))
    timeout = max(1, int(remaining_time(25)))
    result = subprocess.run(
        ["unity", "command", "--project-path", str(project), "--timeout", str(timeout), *arguments],
        text=True, capture_output=True, timeout=remaining_time(35),
    )
    if result.returncode:
        raise unity_command_error(result, "Unity Pipeline")


def wait_state(project, expression, timeout=45):
    deadline = time.monotonic() + timeout
    error = "Unity did not reach the requested state."
    while time.monotonic() < deadline:
        try:
            result = run_editor_eval(project, expression, timeout=4)
            if result:
                return result
        except WorkflowBudgetExceeded:
            raise
        except (ValueError, OSError, subprocess.SubprocessError) as failure:
            error = str(failure)
        time.sleep(0.5)
    raise ValueError(error)


def play_probe(project, target, key, evidence, *, probe="unity_slice_play_probe.cs", variables="", receipt_timeout=25):
    literal = json.dumps(target)
    start_scene = "UnityEditor.SceneManagement.EditorSceneManager.playModeStartScene"
    previous = run_editor_eval(project, f"return UnityEditor.AssetDatabase.GetAssetPath({start_scene});", timeout=12)
    pipeline(project, "editor", "set_auto_tick", "--enabled", "true")
    active_scene = "UnityEngine.SceneManagement.SceneManager.GetActiveScene().path"
    playing = "UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode"
    stopped = f"return !{playing};"
    if not run_editor_eval(project, stopped, timeout=8):
        raise ValueError("The Editor is already entering or running Play Mode.")
    watch = os.environ.get("MODUFORGE_WATCH_PLAY_MODE") == "1"
    try:
        if watch:
            pipeline(project, "editor", "focus")
        run_editor_eval(project, f'''
{start_scene} = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>({literal});
return true;
''', timeout=12)
        pipeline(project, "editor.playmode", "start")
        wait_state(project, f"return UnityEngine.Application.isPlaying && {active_scene} == {literal};")
        header = (f"var destination = {literal};\nvar key = {json.dumps(key)};\n"
                  f"var watchSeconds = {4 if watch else 0};\n")
        run_editor_eval(project, header + variables + (TOOLS / probe).read_text(), timeout=20)
        receipt = wait_state(project, f"return UnityEditor.SessionState.GetString({json.dumps(key)}, \"\");", timeout=receipt_timeout)
        if watch:
            time.sleep(5)
        return json.loads(receipt)
    finally:
        with restore_scope():
            try:
                # Only stop the disposable scene started by this workflow.
                if run_editor_eval(project, f"return {playing} && {active_scene} == {literal};", timeout=8):
                    pipeline(project, "editor.playmode", "stop")
                wait_state(project, stopped)
                restored = run_editor_eval(project, f'''
    {start_scene} = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.SceneAsset>({json.dumps(previous or "")});
    UnityEditor.SessionState.EraseString({json.dumps(key)});
    return new {{ restored = UnityEditor.AssetDatabase.GetAssetPath({start_scene}) == {json.dumps(previous or "")},
        activeScene = {active_scene} }};
    ''', timeout=12)
                (evidence / "restore.json").write_text(json.dumps(restored, indent=2))
                if not restored["restored"]:
                    raise ValueError("Unity did not restore the previous Play Mode start scene.")
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                raise ValueError(f"Editor restore failed: {error}") from error

def saved_spec(target, player, platform):
    box_visual = {
        "visibleBox2D": True,
        "spriteAsset": "Packages/com.unity.2d.sprite/Editor/ObjectMenuCreation/DefaultAssets/Textures/v2/Square.png",
        "spriteMaterial": "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Unlit-Default.mat",
    }
    return {"asset": target, "roots": ["Player", "Ground", "Obstacle", "Main Camera", "Run Session", "Exit"],
            "objects": [
        {"path": "/Player", "prefab": player, "tag": "Player",
         "components": [{"type": "Character"}, {"type": "PlayerController",
             "fields": {"inputCamera": {"path": "/Main Camera", "type": "UnityEngine.Camera"}}}]},
        {"path": "/Ground", "prefab": platform, **box_visual, "components": [{"type": "UnityEngine.BoxCollider2D"}]},
        {"path": "/Obstacle", "prefab": platform, **box_visual, "components": [{"type": "UnityEngine.BoxCollider2D"}]},
        {"path": "/Main Camera", "components": [{"type": "CameraController",
            "fields": {"target": {"path": "/Player", "type": "UnityEngine.Transform"}}}]},
        {"path": "/Run Session", "components": [{"type": "LevelRunSession",
            "fields": {"player": {"path": "/Player", "type": "Character"}}}]},
        {"path": "/Exit", "hasTriggerCollider2D": True, "components": [{"type": "LevelExit",
            "fields": {"session": {"path": "/Run Session", "type": "LevelRunSession"}}}]},
    ]}


def run_slice(project, brief):
    result = playable_build_request(brief)
    if result is None:
        return None
    result.update(reason="", errorCode=None)
    target = result["target"]
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-m3-workflow-"))
    result["evidence"] = str(evidence)
    def save(name, data):
        (evidence / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")
    try:
        if not target:
            raise ValueError("Specify exactly one new scene destination.")
        full = project / target
        if (not full.resolve().is_relative_to(project / "Assets") or ".." in Path(target).parts
                or not full.parent.is_dir() or full.exists() or full.with_suffix(".unity.meta").exists()):
            raise ValueError("Choose an unused Unity scene in an existing Assets folder.")
        paths = sorted(full.parent.glob("*.m3.json"))
        if len(paths) != 1:
            raise ValueError("Expected one reviewed .m3.json recipe contract beside the requested output.")
        recipe = json.loads(paths[0].read_text())
        if recipe.get("recipe") != "tubbyninja-2d-v1":
            raise ValueError("The selected playable-slice recipe is unsupported.")
        for name in ("player", "platform"):
            if recipe[name] not in [row["path"] for row in recipe["assets"] if row["path"].endswith(".prefab")]:
                raise ValueError(f"The recipe's {name} prefab must be part of preflight.")
        result["contract"] = paths[0].relative_to(project).as_posix()
        result["preflight"] = preflight(project, result["contract"])
        save("preflight", result["preflight"])
        if not result["preflight"]["passed"]:
            raise ValueError("Asset preflight failed. " + " ".join(result["preflight"]["failures"]))
        result["stage"] = "assembly"
        variables = {"destination": target, "playerAsset": recipe["player"], "platformAsset": recipe["platform"]}
        header = "".join(f"var {name} = {json.dumps(value)};\n" for name, value in variables.items())
        assembly = run_editor_eval(project, header + (TOOLS / "unity_slice_assembly.cs").read_text(), timeout=75)
        result["executed"] = assembly["saved"] is True
        if not result["executed"]:
            raise ValueError("Unity did not confirm scene assembly.")
        result["stage"] = "saved_verification"
        spec = saved_spec(target, recipe["player"], recipe["platform"])
        save("expected", spec)
        verification = verify_contract(project, evidence / "expected.json")
        save("saved", verification)
        if not verification["passed"]:
            failed = [name for name, passed in verification.get("checks", {}).items() if not passed]
            raise ValueError("Saved-state verification failed: " + (", ".join(failed) or verification["unavailable"]))
        result["savedChecks"] = len(verification["checks"])
        result["stage"] = "play_mode"
        saved_hash = hashlib.sha256(full.read_bytes()).hexdigest()
        result["runtime"] = play_probe(project, target, evidence.name, evidence)
        result["editorRestore"] = json.loads((evidence / "restore.json").read_text())
        if hashlib.sha256(full.read_bytes()).hexdigest() != saved_hash:
            raise ValueError("The saved disposable scene changed during the Play Mode probe.")
        save("runtime", result["runtime"])
        if not result["runtime"]["passed"]:
            raise ValueError("The Play Mode interaction did not satisfy acceptance.")
        result.update(verified=True, stage="complete")
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
        result["errorCode"] = "M3_" + result["stage"].upper()
        if target:
            result["outputPresent"] = (project / target).is_file()
    save("result", result)
    return result
