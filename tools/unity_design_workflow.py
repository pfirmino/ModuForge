"""Approved design -> typed reusable gameplay recipe -> saved and runtime evidence."""
import json
import hashlib
import os
from pathlib import Path
import re
import subprocess
import time

from unity_command_error import run_editor_eval
from unity_game_design import action_map, check_design, missing_design
from unity_m4_workflow import recipe_preflight, saved_spec
from unity_module_contract import verify_contract
from unity_request_route import object_schema, structured_reply
from unity_slice_workflow import play_probe
from unity_workflow_state import atomic_json, new_evidence, state_root, usage_total, tool_total, enter_child_budget, child_budget_usage

TOOLS = Path(__file__).resolve().parent
ACTIONS = ("move", "jump", "collect", "activate", "exit", "restart")
CAPABILITY_SCHEMA = object_schema({
    "recipe": {"type": "string", "enum": ["2d side-view"]},
    "pickup_goal": {"type": "integer", "enum": [1]},
    "activation_goal": {"type": "integer", "enum": [1]},
    "terminal_x": {"type": "number", "enum": [3.4, 3.6, 3.8]},
    "boost_x": {"type": "number", "enum": [-3.5, -3.0, -2.5]},
    "boost_multiplier": {"type": "number", "enum": [1.25, 1.5, 1.75, 2.0]},
    "boost_duration": {"type": "number", "minimum": 1, "maximum": 10},
    "slow_x": {"type": "number", "enum": [0.2, 0.4, 0.6]},
    "slow_multiplier": {"type": "number", "enum": [0.4, 0.5, 0.6, 0.75]},
    "action_bindings": {"type": "array", "minItems": 6, "maxItems": 6, "items": object_schema({
        "action": {"type": "string"}, "kind": {"type": "string", "enum": list(ACTIONS)}
    })},
})


def approved_answers(approval):
    identifier = approval.get("receipt")
    if not isinstance(identifier, str) or not re.fullmatch(r"[0-9a-f]{64}", identifier):
        raise ValueError("A verified kickoff receipt is required.")
    path = state_root().parent / (identifier + ".json")
    if not path.is_file():
        raise ValueError("The approved kickoff receipt is unavailable.")
    receipt = json.loads(path.read_text())
    answers = receipt.get("answers", {})
    if (receipt.get("route") != "kickoff" or receipt.get("ready") is not True
            or answers != approval.get("answers") or missing_design(answers)):
        raise ValueError("The approved kickoff receipt does not cover the required foundations.")
    return answers


def require_supported_design(answers):
    if (answers.get("dimension", "").casefold() != "2d" or
            not re.search(r"side[ -]?(?:view|scroller|scrolling)", answers.get("perspective", ""), re.I)):
        raise ValueError("The currently validated game-design recipe is a 2D side-view prototype.")
    if not (re.search(r"collect", answers["objectives"], re.I)
            and re.search(r"activat", answers["objectives"], re.I)
            and re.search(r"exit", answers["objectives"], re.I)
            and re.search(r"speed", answers["buffs"], re.I)
            and re.search(r"slow|speed", answers["debuffs"], re.I)):
        raise ValueError("The validated capability requires collectible and activation gating, an exit, timed speed boost and occupancy slow modifier.")


def plan_capabilities(brief, answers):
    duration = re.search(r"(\d+(?:\.\d+)?|three|five|two|one)\s+seconds?\b", answers["buffs"], re.I)
    expected = None
    if duration:
        raw = duration[1].lower()
        expected = {"three": 3, "five": 5, "two": 2, "one": 1}.get(raw)
        if expected is None:
            expected = float(raw)
    schema = object_schema({**CAPABILITY_SCHEMA["properties"], "boost_duration": {"type": "number", "enum": [expected] if expected is not None else [2, 3, 5]}})
    plan = structured_reply(
        "You are the local Unity game-design orchestrator. Choose and parameterize the existing supported "
        "2D side-view reusable recipe plus activation objectives, manual interaction, timed positive "
        "movement effect, occupancy-based negative movement effect, feedback and HUD. The base recipe "
        "has spawn X=-5, obstacle X=-1, pickup X=2, exit X=5, hazard below ground Y=-3. "
        "Place the activation target after the pickup and before exit. Choose a boost before the obstacle "
        "and a slow zone in the clear space between obstacle and pickup. Respect the explicitly requested "
        "duration and action names, map exactly the six defined actions to their supported semantic kinds. "
        "Choose reasonable multipliers if unspecified. Do not create a script or invent additional tasks.",
        brief, json.dumps(answers), schema, 1200)
    actions = action_map(answers["interactions"])
    bindings = plan["action_bindings"]
    if (len(bindings) != len(ACTIONS) or {row["kind"] for row in bindings} != set(ACTIONS)
            or {row["action"].casefold() for row in bindings} != set(actions)):
        raise ValueError("The local plan did not map every approved action exactly once.")
    if plan["recipe"] != "2d side-view" or plan["pickup_goal"] != 1 or plan["activation_goal"] != 1:
        raise ValueError("This recipe supports one collectible and one activation in a side-view prototype.")
    if not (3.2 <= plan["terminal_x"] <= 4.0 and -3.8 <= plan["boost_x"] <= -2.0
            and 0.1 <= plan["slow_x"] <= 1.0 and 1.2 <= plan["boost_multiplier"] <= 2.5
            and 0.2 <= plan["slow_multiplier"] <= 0.8 and 1 <= plan["boost_duration"] <= 10):
        raise ValueError("The local model selected unsupported layout or modifier values: " + json.dumps(plan))
    if expected is not None and abs(plan["boost_duration"] - expected) > 0.001:
        raise ValueError("The planned boost duration differs from the approved design.")
    return plan


def design_contract(scene, answers, plan):
    requirements = []
    checks = {
        "player": ["movement", "jump"], "goal": ["victory", "exitLocked"],
        "objectives": ["collected", "activated", "exitLocked"],
        "rules": ["activationLocked", "exitLocked", "victory"],
        "outcomes": ["victory", "failure", "restartVictory", "restartFailure"],
        "progression": ["pickupHud", "activationHud", "resetHud"],
        "buffs": ["boostApplied", "boostSpeed", "boostExpired", "boostConsumed"],
        "debuffs": ["slowApplied", "slowSpeed", "slowExited"],
        "juice": ["pickupEffect", "landingCue", "activationVisual", "victory", "failure"],
        "accessibility": ["keyboard", "statusText", "pickupHud", "activationHud", "lockedFeedback", "shapeCues"],
    }
    per_action = {
        "move": (["movement"], ["movement"]),
        "jump": (["jump"], ["jump", "landingCue"]),
        "collect": (["collected"], ["pickupHud", "pickupEffect"]),
        "activate": (["activated", "activationLocked"], ["activationHud", "activationVisual", "lockedFeedback"]),
        "exit": (["victory", "exitLocked"], ["victory", "exitLocked", "lockedFeedback"]),
        "restart": (["restartVictory", "restartFailure"], ["resetHud"]),
    }

    def requirement(category, criterion, keys, action=None):
        identifier = category + ("-" + action.casefold().replace(" ", "-") if action else "")
        row = {"id": identifier, "category": category, "criterion": criterion, "method": "runtime",
               "checks": [{"pointer": "/" + key, "equals": True} for key in keys]}
        if action:
            row["action"] = action
        requirements.append(row)

    for category, keys in checks.items():
        requirement(category, answers[category], keys)
    for entry in plan["action_bindings"]:
        action, kind = entry["action"], entry["kind"]
        requirement("interactions", action_map(answers["interactions"])[action.casefold()],
                    per_action[kind][0], action)
        requirement("feedback", action_map(answers["feedback"])[action.casefold()],
                    per_action[kind][1], action)
    return {"scene": scene, "answers": answers, "requirements": requirements}


def run_design_workflow(project, brief, approval, *, inline_answers=None):
    evidence = new_evidence()
    started = time.monotonic()
    variables = {"MODUFORGE_USAGE_JSONL": str(evidence / "usage.jsonl"),
                 "MODUFORGE_TOOL_LEDGER": str(evidence / "tools.jsonl"),
                 "MODUFORGE_WORKFLOW_TOOLS": "350", "MODUFORGE_WORKFLOW_TOKENS": "60000",
                 "MODUFORGE_WORKFLOW_DEADLINE": str(started + 1200)}
    previous, initial_tokens, initial_tools = enter_child_budget(variables)
    result = {"route": "game_design_workflow", "verified": False, "stage": "preflight",
              "evidence": str(evidence), "stages": [], "project": str(project)}

    def save(name, data):
        atomic_json(evidence / (name + ".json"), data)

    def checkpoint(name):
        result["stage"] = name
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        result["observed_tokens"], result["observed_tool_calls"] = child_budget_usage(initial_tokens, initial_tools)
        save("result", result)

    try:
        answers = approved_answers(approval) if inline_answers is None else inline_answers
        if missing_design(answers):
            raise ValueError("Approved design is incomplete.")
        require_supported_design(answers)
        scenes = set(re.findall(r"Assets/[\w ./-]+?\.unity\b", brief))
        if len(scenes) != 1:
            raise ValueError("Specify exactly one unused game scene.")
        scene = scenes.pop()
        output = project / scene
        panel = output.with_name(output.stem + "-Panel.asset")
        if (not output.resolve().is_relative_to(project / "Assets") or not output.parent.is_dir()
                or any(path.exists() for path in (output, panel, Path(str(output) + ".meta"), Path(str(panel) + ".meta")))):
            raise ValueError("Choose an unused scene and panel asset destination.")
        result["scene"] = scene
        checkpoint("planning")
        plan = plan_capabilities(brief, answers)
        contract = design_contract(scene, answers, plan)
        validated = check_design(project, contract)
        if not validated["design_complete"]:
            raise ValueError("Design contract validation failed: " + json.dumps(validated))
        save("plan", plan)
        save("contract", contract)
        result["stages"].append("approved design and typed specialist plan")
        checkpoint("dependency_preflight")
        recipe = recipe_preflight(project, plan["recipe"])
        recipe["run"]["requiredPickups"] = plan["pickup_goal"]
        header = (f"var destination = {json.dumps(scene)};\n"
                  f"var panelPath = {json.dumps(panel.relative_to(project).as_posix())};\n"
                  f"var recipe = Newtonsoft.Json.Linq.JObject.Parse({json.dumps(json.dumps(recipe))});\n"
                  "var twoD = true;\n")
        checkpoint("base_assembly")
        saved = run_editor_eval(project, header + (TOOLS / "unity_m4_assembly.cs").read_text(), timeout=65)
        if saved.get("saved") is not True:
            raise ValueError("Base scene assembly failed.")
        result["stages"].append("reusable side-view assembly")
        checkpoint("specialist_assembly")
        variables_header = f"var designPlan = Newtonsoft.Json.Linq.JObject.Parse({json.dumps(json.dumps(plan))});\n"
        extended = run_editor_eval(project, f"var destination = {json.dumps(scene)};\n" + variables_header
                                   + (TOOLS / "unity_design_assembly.cs").read_text(), timeout=45)
        save("assembly", extended)
        if extended.get("verified") is not True:
            raise ValueError("Objective and status capability assembly did not pass.")
        result["stages"].append("objective, input, status and feedback assembly")
        checkpoint("saved_verification")
        spec = saved_spec(scene, recipe)
        spec["roots"].extend(["Activation", "Timed Modifier", "Zone Modifier"])
        player = next(item for item in spec["objects"] if item["path"] == "/Player")
        player["components"].extend([
            {"type": "ModuForge.Gameplay.Character.PrototypeActionInput2D"},
            {"type": "ModuForge.Gameplay.Character.PrototypeSpeedStatus2D"}])
        spec["objects"].append({"path": "/Activation", "hasTriggerCollider2D": True, "components": [
            {"type": "ModuForge.Gameplay.Prototype.PrototypeObjective", "fields": {"run": {"path": "/Run", "type": "ModuForge.Gameplay.Prototype.PrototypeRun"}}},
            {"type": "ModuForge.Gameplay.Character.PrototypeActivationVisual2D"}]})
        for name in ("Timed Modifier", "Zone Modifier"):
            spec["objects"].append({"path": "/" + name, "hasTriggerCollider2D": True, "components": [
                {"type": "ModuForge.Gameplay.Character.PrototypeSpeedZone2D", "fields": {
                    "run": {"path": "/Run", "type": "ModuForge.Gameplay.Prototype.PrototypeRun"}}}]})
        save("expected", spec)
        verified = verify_contract(project, evidence / "expected.json")
        save("saved", verified)
        if not verified.get("passed"):
            raise ValueError("Saved base-scene verification failed.")
        result["stages"].append("saved-scene checks")
        checkpoint("play_mode")
        hashes = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in (output, panel)}
        runtime = play_probe(project, scene, evidence.name, evidence, probe="unity_design_play_probe.cs",
                             variables=variables_header, receipt_timeout=45)
        if any(hashlib.sha256(path.read_bytes()).hexdigest() != digest for path, digest in hashes.items()):
            raise ValueError("Play Mode unexpectedly changed saved output assets.")
        runtime["scene"] = scene
        save("runtime", runtime)
        coverage = check_design(project, contract, {row["id"]: str(evidence / "runtime.json") for row in contract["requirements"]},
                                evidence_roots=[evidence])
        save("coverage", coverage)
        result["requirements_passed"] = sum(row["status"] == "passed" for row in coverage["requirements"])
        result["requirements_total"] = len(contract["requirements"])
        if not runtime.get("passed") or not coverage["implementation_verified"]:
            raise ValueError("Runtime acceptance failed: " + json.dumps(runtime))
        result["stages"].append("runtime design coverage")
        result["verified"] = True
        checkpoint("complete")
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
        checkpoint(result["stage"])
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return result
