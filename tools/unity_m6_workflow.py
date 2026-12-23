"""Bounded, receipt-driven coordination of a prototype, program and Editor assembly."""

import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.request import urlopen

from unity_command_error import run_editor_eval
from unity_object_prototype import run_object_prototype
from unity_prototype_visual import ollama
from unity_request_route import object_schema, structured_reply
from unity_scene_tools import new_scene_arguments, scene_code, vector
from unity_slice_workflow import play_probe

# The initial integrated workflow supports one newly authored object that follows
# a scene target. New capabilities can use the same stage/evidence contract.
REQUEST = re.compile(r"\b(?:workflow|multi[- ]agent|end[- ]to[- ]end)\b", re.I)
FOLLOW = re.compile(r"\b(?:follow(?:s|ing)?|chas(?:e|es|ing)|mov(?:e|es|ement|ing)\b[^.!?\n]{0,60}\btowards?)\b", re.I)
PATH = re.compile(r"Assets/[\w ./-]+?\.(?:unity|cs)\b", re.I)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,79}")
VECTOR = {"type": "array", "minItems": 3, "maxItems": 3, "items": {"type": "number"}}
PLAN = object_schema({
    "scene": {"type": "string"},
    "prototype": {"type": "string"},
    "description": {"type": "string"},
    "position": VECTOR,
    "target": {"type": "string"},
    "target_position": VECTOR,
    "target_shape": {"type": "string", "enum": ["Cube", "Sphere", "Cylinder", "Capsule"]},
    "script": {"type": "string"},
    "reference_field": {"type": "string"},
    "speed": {"type": "number"},
    "stop_distance": {"type": "number"},
})


def supports(brief):
    return bool(REQUEST.search(brief) and FOLLOW.search(brief) and
                re.search(r"\b(?:prototype|graybox)\b", brief, re.I) and
                re.search(r"\b(?:script|C#)\b", brief, re.I) and
                re.search(r"\b(?:create|build|assemble|replay)\b", brief, re.I))


def plan_workflow(brief, context, project, replay=False):
    plan = structured_reply(
        "You are the local Unity workflow coordinator. Extract the requested new scene, named colored "
        "3D prototype, its position and description, stationary target primitive and position, new "
        "MonoBehaviour C# path, serialized GameObject reference field, movement speed in meters per "
        "second and stopping distance in meters. Preserve all explicit names, asset paths, coordinates "
        "and values. Do not invent additional tasks. Return only the typed fields. The workflow "
        "will discover/reuse or prototype the object, then generate the script and wire the reference. "
        "The script drives automatic movement toward a GameObject during Play Mode.",
        brief, context, PLAN, 900)
    if set(plan) != set(PLAN["required"]):
        raise ValueError("The workflow plan does not match the required contract.")
    paths = set(PATH.findall(brief))
    if plan["scene"] not in paths or plan["script"] not in paths:
        raise ValueError("Choose explicit unused scene and C# asset paths in the brief.")
    if replay:
        scene = Path(plan["scene"])
        if (scene.suffix != ".unity" or not scene.is_relative_to("Assets") or ".." in scene.parts
                or not (project / scene).is_file() or not (project / scene).resolve().is_relative_to(project / "Assets")):
            raise ValueError("Replay requires an existing scene under Assets.")
    else:
        new_scene_arguments(project, {"scene": plan["scene"], "template": "default"})
    script = Path(plan["script"])
    if (script.suffix != ".cs" or not script.is_relative_to("Assets") or ".." in script.parts
            or not re.fullmatch(r"[A-Za-z_]\w*", script.stem, re.ASCII)
            or not (project / script).resolve().is_relative_to(project / "Assets")
            or (not replay and ((project / script).exists() or (project / (str(script) + ".meta")).exists()))
            or (replay and not (project / script).is_file())):
        raise ValueError("Choose a new C# script under Assets with a valid class name.")
    if (not NAME.fullmatch(plan["prototype"]) or not NAME.fullmatch(plan["target"])
            or plan["prototype"] == plan["target"] or plan["target_shape"] not in PLAN["properties"]["target_shape"]["enum"]
            or not re.fullmatch(r"[A-Za-z_]\w*", plan["reference_field"], re.ASCII)
            or not plan["description"].strip()):
        raise ValueError("Invalid prototype, target or reference field in the plan.")
    for key in ("position", "target_position"):
        vector(plan[key])
        if any(abs(axis) > 100 for axis in plan[key]):
            raise ValueError("Prototype demonstration positions must be within 100 meters.")
    distance = math.dist(plan["position"], plan["target_position"])
    speed, stop = plan["speed"], plan["stop_distance"]
    if not 0.1 <= speed <= 10 or not 0.1 <= stop < distance or (distance - stop) / speed > 12:
        raise ValueError("Choose a reachable target and bounded speed/stopping distance.")
    return plan


def residency():
    with urlopen("http://127.0.0.1:11434/api/ps", timeout=10) as response:
        models = json.load(response)["models"]
    return [{"name": row["name"], "vram_bytes": row.get("size_vram")} for row in models]


def switch_model(model):
    """Unload any different resident model; retain a warm model for same-model stages."""
    for row in residency():
        if row["name"] != model:
            ollama("generate", {"model": row["name"], "keep_alive": 0})
    remaining = residency()
    if len(remaining) > 1 or any(row["name"] != model for row in remaining):
        raise ValueError("Could not establish serial local model residency.")
    return remaining


def run_m6_workflow(project, brief, context, *, asset_path, create_scene, require_ready, program):
    if not supports(brief):
        return None
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-m6-"))
    usage_path = evidence / "usage.jsonl"
    previous_usage = os.environ.get("MODUFORGE_USAGE_JSONL")
    os.environ["MODUFORGE_USAGE_JSONL"] = str(usage_path)
    started = time.monotonic()
    replay = bool(re.match(r"^\s*[\"']?replay\b", brief, re.I))
    result = {"route": "m6_workflow", "verified": False, "stage": "planning",
              "evidence": str(evidence), "project": str(project), "replay": replay, "stages": [], "budget": {"seconds": 1800, "tokens": 100000, "max_stages": 8}}

    def checkpoint():
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        rows = [json.loads(line) for line in usage_path.read_text().splitlines() if line] if usage_path.exists() else []
        result["observed_tokens"] = sum((row.get("input") or 0) + (row.get("output") or 0) for row in rows)
        result["usage_records"] = len(rows)
        temporary = evidence / "result.pending.json"
        temporary.write_text(json.dumps(result, indent=2) + "\n")
        temporary.replace(evidence / "result.json")

    def stage(name, role, action, model=None, resident_target=None):
        result["stage"] = name
        checkpoint()
        if (result["elapsed_seconds"] >= result["budget"]["seconds"] or
                result["observed_tokens"] >= result["budget"]["tokens"] or len(result["stages"]) >= result["budget"]["max_stages"]):
            raise ValueError("Workflow cumulative budget reached before next stage.")
        stage_started = time.monotonic()
        row = {"stage": name, "role": role, "status": "running", "model": model}
        result["stages"].append(row)
        checkpoint()
        try:
            if model or resident_target:
                row["resident_target"] = model or resident_target
                row["resident_before"] = switch_model(model or resident_target)
            receipt = action()
            row["receipt"] = receipt
            row["resident_after"] = residency()
            if len(row["resident_after"]) > 1:
                raise ValueError("More than one model was resident at a stage boundary.")
            if receipt.get("verified") is not True:
                raise ValueError(receipt.get("reason") or f"{name} did not return verified evidence.")
            row["status"] = "passed"
            row["elapsed_seconds"] = round(time.monotonic() - stage_started, 3)
            checkpoint()
            if (result["elapsed_seconds"] >= result["budget"]["seconds"] or
                    result["observed_tokens"] >= result["budget"]["tokens"]):
                raise ValueError("Workflow cumulative budget reached at a completed stage boundary.")
            return receipt
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
            row.update(status="failed", reason=str(error), elapsed_seconds=round(time.monotonic() - stage_started, 3))
            checkpoint()
            raise

    try:
        require_ready(project)
        plan = stage("planning", "orchestrator", lambda: {"verified": True, "plan": plan_workflow(brief, context, project, replay)}, "qwen3:latest")["plan"]
        result["plan"] = plan
        scene = plan["scene"]
        if replay:
            def saved_validation():
                header = f"var planJson = {json.dumps(json.dumps(plan))};\n"
                return run_editor_eval(project, header + Path(__file__).with_name("unity_m6_saved_probe.cs").read_text(), timeout=30)
            stage("saved_validation", "deterministic saved-reference verifier", saved_validation)
        else:
            stage("scene", "assembly", lambda: create_scene(project, {"scene": scene, "template": "default"}))
            coordinates = ", ".join(format(axis, "f") for axis in plan["position"])
            object_brief = f'Place a prototype named {plan["prototype"]} in {scene} at ({coordinates}). {plan["description"]}'
            prototype = stage("prototype", "discovery, object prototyping and Qwen-VL", lambda: run_object_prototype(project, object_brief, asset_path), "qwen3:latest")
            def author():
                # Reserve time for live compilation, wiring and Play Mode; cold starts count.
                remaining = result["budget"]["seconds"] - (time.monotonic() - started)
                timeout = min(900, int(remaining - 180))
                if timeout <= 0:
                    raise ValueError("Insufficient workflow budget for programming and subsequent validation.")
                return program(project, plan, evidence, timeout)
            script = stage("programming", "programmer", author, "qwen3-coder:latest")
            if script["published_script"] != plan["script"]:
                raise ValueError("The programmer did not publish the planned script.")
            def assemble():
                target = run_editor_eval(project, scene_code("create_primitive", {
                    "scene": scene, "name": plan["target"], "shape": plan["target_shape"],
                    "position": plan["target_position"], "scale": [1, 1, 1]}, project, asset_path), timeout=30)
                if target.get("verified") is not True:
                    return target
                wiring = run_editor_eval(project, scene_code("attach_and_wire", {
                    "scene": scene, "owner": "/" + plan["prototype"], "reference": "/" + plan["target"],
                    "script": script["published_script"], "field": plan["reference_field"], "reference_type": "GameObject"}, project, asset_path), timeout=30)
                return {"verified": wiring.get("verified") is True, "target": target, "wiring": wiring,
                        "prefab": prototype["prefab"]}
            stage("assembly", "assembly", assemble, resident_target="qwen3:latest")
        def verify(attempt="initial"):
            header = f"var planJson = {json.dumps(json.dumps(plan))};\n"
            attempt_evidence = evidence / attempt
            attempt_evidence.mkdir()
            saved = run_editor_eval(project, header + Path(__file__).with_name("unity_m6_saved_probe.cs").read_text(), timeout=30)
            if saved.get("verified") is not True:
                return {"verified": False, "saved": saved, "reason": "Saved-reference verification failed."}
            receipt = play_probe(project, scene, evidence.name + "-" + attempt, attempt_evidence,
                                 probe="unity_m6_follow_probe.cs", variables=header, receipt_timeout=25)
            return {"verified": receipt.get("passed") is True, "runtime": receipt, "saved": saved}
        try:
            stage("play_mode", "deterministic verifier", verify, resident_target="qwen3:latest")
        except ValueError:
            runtime = result["stages"][-1].get("receipt", {}).get("runtime", {})
            if (replay or result["stages"][-1]["stage"] != "play_mode" or
                    runtime.get("passed") is not False or runtime.get("linked") is not True or
                    runtime.get("stationaryTarget") is not True or runtime.get("errors") != [] or
                    not any(runtime.get(key) is False for key in ("moved", "stopped", "speedVerified"))):
                raise
            def repair():
                timeout = min(900, int(result["budget"]["seconds"] - (time.monotonic() - started) - 180))
                if timeout <= 0:
                    raise ValueError("Insufficient budget for recovery and runtime verification.")
                return program(project, plan, evidence, timeout, failure=runtime)
            stage("programming_repair", "programmer", repair, "qwen3-coder:latest")
            stage("play_mode_retest", "deterministic verifier", lambda: verify("repair"), resident_target="qwen3:latest")
        result.update(stage="complete", verified=True, scene=scene)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    finally:
        checkpoint()
        if previous_usage is None:
            os.environ.pop("MODUFORGE_USAGE_JSONL", None)
        else:
            os.environ["MODUFORGE_USAGE_JSONL"] = previous_usage
    return result
