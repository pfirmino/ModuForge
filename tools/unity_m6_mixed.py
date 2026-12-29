"""Typed, bounded additional specialist operations for integrated scenes."""
import json
from pathlib import Path
import re

from unity_audio_scene import discover, MIXER_ASSET
from unity_command_error import run_editor_eval
from unity_m5_scene_specialist import run_m5_scene_specialist
from unity_request_route import object_schema, structured_reply
from unity_scene_tools import scene_code, vector
from unity_slice_workflow import play_probe

KINDS = ("primitive", "sound", "particles", "material", "shader", "animation", "hud")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,59}")
VECTOR = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
REQUIRED = {
    "sound": r"\b(?:sound|audio|SFX|music|mixer)\b",
    "particles": r"\b(?:particles|particle burst|VFX)\b",
    "material": r"\bmaterial\b",
    "shader": r"\bshader\b",
    "animation": r"\b(?:animation|animate|animated)\b",
    "hud": r"\b(?:HUD|UI|user interface)\b",
}


def plan_specialists(project, brief, plan, *, required=None, all_materials=False):
    required = {kind for kind, pattern in REQUIRED.items() if re.search(pattern, brief, re.I)} if required is None else set(required)
    if not required:
        raise ValueError("Specify at least one supported additional specialist operation.")
    clips = []
    if "sound" in required:
        folders = discover(project)
        # Prefer explicitly named source folders or clips; keep the context bounded.
        selected = [paths for folder, paths in folders.items() if
                    len(Path(folder).parts) > 1 and (folder.casefold() in brief.casefold() or Path(folder).parts[1].casefold() in brief.casefold())]
        if not selected:
            selected = [paths for paths in folders.values() if len(paths) <= 100]
        clips = sorted({path for values in selected for path in values})
        if not clips or len(clips) > 300:
            raise ValueError("Specify an existing audio source folder to bound mixed-workflow discovery.")
    # The small local model resolves each type independently. The controller composes the graph.
    primitive_schema = object_schema({"primitives": {"type": "array", "maxItems": 6, "items": object_schema({
        "target": {"type": "string"}, "shape": {"type": "string", "enum": ["Cube", "Sphere", "Capsule", "Cylinder"]},
        "position": VECTOR})}})
    primitives = structured_reply(
        "Extract only explicitly requested extra primitive scene roots with their exact names, shapes and positions. "
        "Exclude the existing follower, stationary target and HUD; return an empty array if there are none.",
        brief, json.dumps({"existing": [plan["prototype"], plan["target"]]}), primitive_schema, 700)["primitives"]
    steps = [{"kind": "primitive", **item} for item in primitives
             if item["target"] not in {plan["prototype"], plan["target"]}]
    targets = [plan["prototype"], plan["target"], *(item["target"] for item in steps)]
    definitions = {
        "material": ("plain material color assignment", {"color": {"type": "string"}}),
        "shader": ("pulsing shader color", {"color": {"type": "string"}}),
        "particles": ("particle burst count and color", {"amount": {"type": "integer", "minimum": 1, "maximum": 200}, "color": {"type": "string"}}),
        "animation": ("vertical animation height, duration and loop", {"amount": {"type": "number"}, "duration": {"type": "number"}, "loop": {"type": "boolean"}}),
        "sound": ("existing audio clip, volume, loop and mixer group", {"clip": {"type": "string", "enum": clips},
                   "amount": {"type": "number", "minimum": 0, "maximum": 1},
                   "loop": {"type": "boolean"}, "group": {"type": "string", "enum": ["Music", "SFX"]}}),
        "hud": ("packaged run HUD root and required pickup count", {"amount": {"type": "integer", "minimum": 1, "maximum": 99}}),
    }
    for kind, (description, properties) in definitions.items():
        if kind not in required:
            continue
        if kind == "material" and all_materials:
            # A mixed game may request colors on several separate scene roots.
            # The authored geometry already owns its internal surface palette.
            material_targets = [target for target in targets if target != plan["prototype"]]
            schema = object_schema({"materials": {"type": "array", "minItems": 1, "maxItems": len(material_targets),
                "items": object_schema({"target": {"type": "string", "enum": material_targets},
                                        "color": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"}})}})
            tasks = structured_reply(
                "Extract every explicitly colored scene primitive, including plain-language color adjectives "
                "and explicit hex colors. A yellow sphere named Beacon needs #FFFF00 on Beacon. "
                "Exclude particle colors, lighting colors, the Sculta asset's internal palette, and gameplay design colors. "
                "Return each requested scene root once with its RGB color. Preserve exact hex values.",
                brief, json.dumps({"known_targets": material_targets}), schema, 800)["materials"]
            # Check explicit color-adjective + shape + name declarations independently.
            named_colors = {"yellow": "#FFFF00", "red": "#FF0000", "green": "#00FF00",
                            "blue": "#0000FF", "cyan": "#00FFFF", "magenta": "#FF00FF",
                            "white": "#FFFFFF", "black": "#000000", "orange": "#FFA500"}
            actual = {task["target"]: task["color"].upper() for task in tasks}
            if len(actual) != len(tasks):
                raise ValueError("Duplicate requested material target.")
            for target in material_targets:
                for color, rgb in named_colors.items():
                    if re.search(r"\b" + color + r"\s+(?:sphere|cube|capsule|cylinder)\s+(?:named\s+)?"
                                 + re.escape(target) + r"\b", brief, re.I) and actual.get(target) != rgb:
                        raise ValueError("Missing explicit primitive color: " + target + " " + rgb)
            explicit_hex = set(re.findall(r"#[0-9A-Fa-f]{6}\b", " ".join(sentence for sentence in
                re.split(r"(?<=[.!?])\s+", brief) if re.search(REQUIRED["material"], sentence, re.I))))
            if not {color.upper() for color in explicit_hex} <= set(actual.values()):
                raise ValueError("Missing requested explicit material colors.")
            steps.extend({"kind": kind, **task} for task in tasks)
            continue
        sentences = re.split(r"(?<=[.!?])\s+", brief)
        specialist_brief = " ".join(sentence for sentence in sentences if re.search(REQUIRED[kind], sentence, re.I))
        named = [target for target in targets if target.casefold() in specialist_brief.casefold()]
        target_schema = {"type": "string"} if kind == "hud" else {"type": "string", "enum": named or targets}
        properties = dict(properties)
        if "color" in properties:
            colors = sorted(set(re.findall(r"#[0-9A-Fa-f]{6}\b", specialist_brief)))
            properties["color"] = {"type": "string", "enum": colors} if colors else {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"}
        schema = object_schema({"target": target_schema, **properties})
        context = {"known_targets": targets}
        if kind == "sound":
            context["available_clips"] = clips
        task = structured_reply(
            f"You are the {kind} specialist. Extract exactly the requested {description} task. "
            "Choose the exact named target and preserve all explicit values. Do not add unrelated tasks.",
            specialist_brief, json.dumps(context), schema, 500)
        steps.append({"kind": kind, **task})
    roots = {plan["prototype"]: "assembly", plan["target"]: "assembly"}
    for index, step in enumerate(steps):
        step["id"] = f"{index + 1}-{step['kind']}"
        step["depends_on"] = [roots.get(step["target"], "assembly")]
        roots[step["target"]] = step["id"]
    validate_steps(steps, required, plan, brief, clips)
    return steps


def validate_steps(steps, required, plan, brief, clips):
    if not 1 <= len(steps) <= 12:
        raise ValueError("Expected one to twelve additional specialist stages: " + json.dumps(steps))
    known = {"assembly"}
    roots = {plan["prototype"]: "assembly", plan["target"]: "assembly"}
    completed = set()
    for step in steps:
        identifier, kind, target = step["id"], step["kind"], step["target"]
        deps = step["depends_on"]
        if (not NAME.fullmatch(identifier) or identifier in known or not NAME.fullmatch(target)
                or target.casefold() not in brief.casefold() or kind not in KINDS
                or len(deps) != len(set(deps)) or not set(deps) <= known):
            raise ValueError("Invalid or unauthorized mixed-workflow node or dependency: " + json.dumps(step))
        if kind == "primitive" or kind == "hud":
            if target in roots or target in {"Main Camera", "Directional Light"}:
                raise ValueError("New specialist root name is already in use: " + json.dumps({"step": step, "known_roots": roots}))
            roots[target] = identifier
            if kind == "primitive":
                vector(step["position"])
                if any(abs(axis) > 30 for axis in step["position"]):
                    raise ValueError("Extra primitive is outside the bounded scene.")
            elif not 1 <= step["amount"] <= 99 or int(step["amount"]) != step["amount"]:
                raise ValueError("HUD requires a positive integer pickup goal.")
        else:
            if target not in roots or roots[target] not in deps:
                raise ValueError("Specialist stage must depend on the stage that created or last changed its target: " + json.dumps(step))
            if kind in {"material", "shader", "particles"} and not re.fullmatch(r"#[0-9a-fA-F]{6}", step["color"]):
                raise ValueError("Expected an explicit RGB specialist color: " + json.dumps(step))
            if kind == "sound" and (step["clip"] not in clips or not 0 <= step["amount"] <= 1
                                   or step["group"] not in {"Music", "SFX"}):
                raise ValueError("Expected discovered sound asset, volume and mixer group: " + json.dumps(step))
            if kind == "particles" and (not 1 <= step["amount"] <= 200 or int(step["amount"]) != step["amount"]):
                raise ValueError("Invalid particle count.")
            if kind == "animation" and (target in {plan["prototype"], plan["target"]}
                                         or not 0.1 <= step["amount"] <= 10
                                         or not 0.4 <= step["duration"] <= 5):
                raise ValueError("Animation conflicts with movement or exceeds bounds.")
            roots[target] = identifier
            if (kind, target) in completed:
                raise ValueError("Duplicate specialist operation on target.")
        completed.add((kind, target))
        known.add(identifier)
    actual = {step["kind"] for step in steps} - {"primitive"}
    if actual != required:
        raise ValueError(f"Mixed workflow coverage mismatch: expected {sorted(required)}, got {sorted(actual)}.")


def execute_specialist(project, scene, step, asset_path, evidence):
    kind, target = step["kind"], step["target"]
    if kind == "primitive":
        return run_editor_eval(project, scene_code("create_primitive", {
            "scene": scene, "name": target, "shape": step["shape"],
            "position": step["position"], "scale": [1, 1, 1]}, project, asset_path), timeout=30)
    if kind == "hud":
        return configure_hud(project, scene, target, int(step["amount"]), evidence)
    prefix = f"in {scene} on {target}"
    mode = "looping" if step.get("loop", False) else "once"
    number = lambda value: format(value, "f")
    if kind == "sound":
        brief = f"configure prototype sound {prefix} using {step['clip']} at volume {number(step['amount'])} {mode} through {MIXER_ASSET} group {step['group']}"
    elif kind == "particles":
        brief = f"configure prototype particles {prefix} with {int(step['amount'])} particles colored {step['color']}"
    elif kind in {"material", "shader"}:
        operation = "shader pulse" if kind == "shader" else "material"
        brief = f"configure prototype {operation} {prefix} colored {step['color']}"
    else:
        brief = f"configure prototype vertical animation {prefix} by {number(step['amount'])} meters in {number(step['duration'])} seconds {mode}"
    result = run_m5_scene_specialist(project, brief, asset_path)
    if not result:
        raise ValueError("Typed specialist stage did not map to a verified capability.")
    return result


def configure_hud(project, scene, target, required, evidence):
    directory = evidence / "hud"
    directory.mkdir()
    panel = f"Assets/{Path(scene).stem}-{target}-Panel.asset"
    variables = f"var targetName = {json.dumps(target)};\nvar panelPath = {json.dumps(panel)};\nvar required = {required};\n"
    source = Path(__file__).with_name("unity_m6_hud.cs")
    saved = run_editor_eval(project, f"var destination = {json.dumps(scene)};\n" + variables + source.read_text(), timeout=30)
    if saved.get("verified") is not True:
        return saved
    runtime = play_probe(project, scene, evidence.name + "-hud", directory, probe="unity_m6_hud_probe.cs", variables=variables)
    return {"verified": runtime.get("passed") is True, "saved": saved, "runtime": runtime}
