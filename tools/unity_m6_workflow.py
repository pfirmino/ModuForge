"""Bounded, receipt-driven coordination of a prototype, program and Editor assembly."""

import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.request import Request, urlopen

from unity_command_error import run_editor_eval
from unity_object_prototype import run_object_prototype
from unity_prototype_visual import ollama
from unity_request_route import object_schema, structured_reply
from unity_scene_tools import new_scene_arguments, scene_code, vector
from unity_slice_workflow import play_probe
from unity_m6_mixed import plan_specialists, execute_specialist, REQUIRED
from unity_workflow_state import (asset_fingerprints, atomic_json, existing_evidence, new_evidence,
                                  usage_total, verify_fingerprints, workflow_lock, tool_total, record_tool, remaining_time)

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
                re.search(r"\b(?:create|build|assemble|replay|repair)\b", brief, re.I))


def plan_workflow(brief, context, project, replay=False):
    paths = set(PATH.findall(brief))
    scenes = sorted(path for path in paths if path.lower().endswith(".unity"))
    scripts = sorted(path for path in paths if path.lower().endswith(".cs"))
    if len(scenes) != 1 or len(scripts) != 1:
        raise ValueError("Specify exactly one scene and one C# asset path.")
    schema = object_schema({**PLAN["properties"], "scene": {"type": "string", "enum": scenes},
                            "script": {"type": "string", "enum": scripts}})
    plan = structured_reply(
        "You are the local Unity workflow coordinator. Extract the requested new scene, named colored "
        "3D prototype, its position and description, stationary target primitive and position, new "
        "MonoBehaviour C# path, serialized GameObject reference field, movement speed in meters per "
        "second and stopping distance in meters. Preserve all explicit names, asset paths, coordinates "
        "and values. Do not invent additional tasks. Return only the typed fields. The workflow "
        "will discover/reuse or prototype the object, then generate the script and wire the reference. "
        "The script drives automatic movement toward a GameObject during Play Mode. Extract only the follower and its stationary target; ignore other props, effects, audio, animation and UI because they are planned separately. Names are plain GameObject names and the reference field is a single C# identifier. Return a nonempty visual description.",
        brief, context, schema, 900)
    if set(plan) != set(PLAN["required"]):
        raise ValueError("The workflow plan does not match the required contract.")
    # Explicit user paths are authoritative, independent of model spelling.
    plan["scene"], plan["script"] = scenes[0], scripts[0]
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
        raise ValueError("Invalid prototype, target or reference field in the plan: " + json.dumps({key: plan[key] for key in ("prototype", "target", "target_shape", "reference_field", "description")}))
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
    record_tool("ollama.residency")
    with urlopen("http://127.0.0.1:11434/api/ps", timeout=remaining_time(10)) as response:
        models = json.load(response)["models"]
    return [{"name": row["name"], "vram_bytes": row.get("size_vram")} for row in models]


def switch_model(model):
    """Unload any different resident model; retain a warm model for same-model stages."""
    for row in residency():
        if row["name"] != model:
            ollama("generate", {"model": row["name"], "keep_alive": 0})
    deadline = time.monotonic() + min(20, remaining_time(20))
    while True:
        remaining = residency()
        if len(remaining) <= 1 and all(row["name"] == model for row in remaining):
            return remaining
        if time.monotonic() >= deadline:
            raise ValueError("Could not establish serial local model residency.")
        time.sleep(1)


def warm_model(model, timeout=360):
    """Establish single residency and measure cold-load time before inference deadlines."""
    started = time.monotonic()
    before = switch_model(model)
    response = None
    if not before:
        record_tool("ollama.model_load")
        request = Request("http://127.0.0.1:11434/api/generate", data=json.dumps({
            "model": model, "prompt": "", "stream": False, "keep_alive": "5m"}).encode(),
            headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=remaining_time(timeout)) as reply:
            response = json.load(reply)
    after = residency()
    if len(after) != 1 or after[0]["name"] != model:
        raise ValueError("Local model did not become the sole resident model.")
    return {"model": model, "cold_load": not bool(before), "seconds": round(time.monotonic() - started, 3),
            "before": before, "after": after, "load_duration_ns": (response or {}).get("load_duration")}


RESUME = re.compile(r'^\s*["\']?resume integrated workflow (m6-[a-z0-9_]{8})[.!]?["\']?\s*$', re.I)
READ_ONLY_STAGES = {"planning", "saved_validation", "play_mode", "play_mode_retest"}
PAUSE = re.compile(r"\bpause after (planning|saved validation|assembly)\b", re.I)


class WorkflowPaused(ValueError):
    """Explicit user-requested stop at a verified boundary."""


def run_m6_workflow(project, brief, context, *, asset_path, create_scene, require_ready, program):
    resume = RESUME.fullmatch(brief)
    if not resume and not supports(brief):
        return None
    try:
        with workflow_lock():
            return execute_workflow(project, brief, context, asset_path=asset_path, create_scene=create_scene,
                                    require_ready=require_ready, program=program, resume=resume)
    except (ValueError, OSError) as error:
        return {"route": "m6_workflow", "verified": False, "stage": "preflight",
                "reason": str(error), "stages": [], "evidence": None}


def execute_workflow(project, brief, context, *, asset_path, create_scene, require_ready, program, resume):
    evidence = existing_evidence(resume[1]) if resume else new_evidence()
    previous = json.loads((evidence / "result.json").read_text()) if resume else None
    if previous:
        if previous["project"] != str(project):
            raise ValueError("The checkpoint belongs to another Unity project.")
        if previous.get("verified"):
            return previous
        if previous.get("resume_count", 0) >= 1:
            raise ValueError("This workflow has already used its bounded resume.")
        current = next((row for row in previous["stages"] if row["stage"] == previous.get("stage")), None)
        if previous.get("stage") not in READ_ONLY_STAGES and current and current["status"] != "passed":
            raise ValueError("Interrupted or failed mutation requires inspection before a new brief.")
        verify_fingerprints(project, previous.get("asset_fingerprints", {}))
        brief, context = previous["brief"], previous["context"]
    usage_path = evidence / "usage.jsonl"
    previous_usage = os.environ.get("MODUFORGE_USAGE_JSONL")
    os.environ["MODUFORGE_USAGE_JSONL"] = str(usage_path)
    elapsed = previous.get("elapsed_seconds", 0) if previous else 0
    if previous and any(row["status"] == "running" for row in previous["stages"]):
        elapsed += max(0, time.time() - previous.get("updated_epoch", time.time()))
    started = time.monotonic() - elapsed
    repair_existing = bool(re.match(r"^\s*[\"']?repair the integrated follow workflow\b", brief, re.I))
    replay = repair_existing or bool(re.match(r"^\s*[\"']?replay\b", brief, re.I))
    mixed = not replay and bool(re.search(r"\bmixed[- ]specialist\b", brief, re.I))
    result = {"route": "m6_workflow", "verified": False, "stage": "planning",
              "evidence": str(evidence), "checkpoint": evidence.name, "brief": brief, "context": context, "project": str(project), "replay": replay and not repair_existing, "repair_existing": repair_existing, "stages": [], "budget": {"seconds": 1800, "tokens": 100000, "max_stages": 20 if mixed else 8, "tool_calls": 500 if mixed else 200}}

    if previous:
        result = previous
        result.pop("reason", None)
        result.pop("paused", None)
        result["resume_count"] = result.get("resume_count", 0) + 1
    previous_limits = {name: os.environ.get(name) for name in ("MODUFORGE_WORKFLOW_DEADLINE", "MODUFORGE_WORKFLOW_TOKENS", "MODUFORGE_TOOL_LEDGER", "MODUFORGE_WORKFLOW_TOOLS")}
    os.environ["MODUFORGE_WORKFLOW_DEADLINE"] = str(started + result["budget"]["seconds"])
    os.environ["MODUFORGE_WORKFLOW_TOKENS"] = str(result["budget"]["tokens"])
    result["budget"].setdefault("tool_calls", 500 if mixed else 200)
    os.environ["MODUFORGE_WORKFLOW_TOOLS"] = str(result["budget"]["tool_calls"])
    os.environ["MODUFORGE_TOOL_LEDGER"] = str(evidence / "tools.jsonl")

    def checkpoint():
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        result["updated_epoch"] = time.time()
        result["observed_tokens"], result["usage_records"] = usage_total(usage_path)
        result["observed_tool_calls"] = tool_total()
        atomic_json(evidence / "result.json", result)

    def record_assets():
        plan = result.get("plan", {})
        paths = [plan.get("scene"), plan.get("script")]
        paths.extend(row.get("receipt", {}).get("prefab") for row in result["stages"])
        paths.extend(row.get("receipt", {}).get("saved", {}).get("asset") for row in result["stages"])
        paths.extend(row.get("receipt", {}).get("saved", {}).get("prefab") for row in result["stages"])
        result["asset_fingerprints"] = asset_fingerprints(project, paths)

    def stage(name, role, action, model=None, resident_target=None):
        if previous:
            existing = next((row for row in result["stages"] if row["stage"] == name), None)
            if existing and existing["status"] == "passed":
                return existing["receipt"]
            if existing and existing["status"] == "failed" and name == "play_mode" and any(
                    row["stage"] == "programming_repair" and row["status"] == "passed" for row in result["stages"]):
                raise ValueError(existing["reason"])
            if existing:
                if name not in READ_ONLY_STAGES:
                    raise ValueError("Cannot repeat an uncertain mutation.")
                result.setdefault("history", []).append(existing)
                result["stages"].remove(existing)
        result["stage"] = name
        checkpoint()
        if (result["elapsed_seconds"] >= result["budget"]["seconds"] or
                result["observed_tokens"] >= result["budget"]["tokens"] or result["observed_tool_calls"] >= result["budget"]["tool_calls"] or len(result["stages"]) >= result["budget"]["max_stages"]):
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
            record_assets()
            row["elapsed_seconds"] = round(time.monotonic() - stage_started, 3)
            checkpoint()
            if (result["elapsed_seconds"] >= result["budget"]["seconds"] or
                    result["observed_tokens"] >= result["budget"]["tokens"] or result["observed_tool_calls"] >= result["budget"]["tool_calls"]):
                raise ValueError("Workflow cumulative budget reached at a completed stage boundary.")
            pause = PAUSE.search(brief)
            if not previous and pause and name == pause[1].lower().replace(" ", "_"):
                result["paused"] = True
                checkpoint()
                raise WorkflowPaused(f"Paused at verified {name} boundary. Resume integrated workflow {evidence.name}.")
            return receipt
        except WorkflowPaused:
            raise
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
            row.update(status="failed", reason=str(error), elapsed_seconds=round(time.monotonic() - stage_started, 3))
            checkpoint()
            raise

    try:
        require_ready(project)
        def planning():
            plan = plan_workflow(brief, context, project, replay)
            if mixed:
                plan["specialists"] = plan_specialists(project, brief, plan)
            elif not replay and any(re.search(pattern, brief, re.I) for pattern in REQUIRED.values()):
                raise ValueError("Use a mixed-specialist integrated workflow for additional specialist tasks.")
            return {"verified": True, "plan": plan}
        plan = stage("planning", "orchestrator", planning, "qwen3:latest")["plan"]
        result["plan"] = plan
        record_assets()
        checkpoint()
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
            for step in plan.get("specialists", []):
                role = {"primitive": "assembly", "sound": "sound designer and mixing",
                        "particles": "VFX", "material": "material", "shader": "shader",
                        "animation": "animation", "hud": "UI"}[step["kind"]]
                stage("specialist:" + step["id"], role,
                      lambda step=step: execute_specialist(project, scene, step, asset_path, evidence),
                      resident_target="qwen3:latest")
        def verify(attempt="initial"):
            header = f"var planJson = {json.dumps(json.dumps(plan))};\n"
            attempt_evidence = evidence / (attempt + ("-resumed" if previous else ""))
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
            failed = next((row for row in result["stages"] if row["stage"] == "play_mode"), {})
            runtime = failed.get("receipt", {}).get("runtime", {})
            if ((replay and not repair_existing) or failed.get("status") != "failed" or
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
        for name, value in previous_limits.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        if previous_usage is None:
            os.environ.pop("MODUFORGE_USAGE_JSONL", None)
        else:
            os.environ["MODUFORGE_USAGE_JSONL"] = previous_usage
    return result
