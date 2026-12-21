"""Generate two Unity representations from a shared, constrained creature grid."""

import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from unity_command_error import run_editor_eval
from unity_prototype_visual import ollama, MODEL
from unity_request_route import object_schema, structured_reply, record_usage
from unity_scene_tools import scene_code

ROOT = Path(__file__).resolve().parent.parent
REQUEST = re.compile(
    r'^\s*["\x27]?create a shared (biped|quadruped) grid prototype named ([\w -]+?) in '
    r'(Assets/[\w ./-]+?\.unity) and (Assets/[\w ./-]+?\.unity)\.\s+(.+?)["\x27]?\s*$',
    re.I | re.S,
)
SHAPES = ("Sphere", "Cube", "Capsule", "Cylinder")
PROFILES = {"slender": 0.85, "medium": 1.0, "stocky": 1.15}
LEG_PROFILES = {"short": 0.85, "medium": 1.0, "long": 1.15}
HEAD_PROFILES = {"small": 0.90, "medium": 1.0, "large": 1.12}


def load_grid(body_plan):
    return json.loads((ROOT / "prototype-grids" / f"{body_plan}.json").read_text())


def resolve_grid(grid, design):
    profile = PROFILES[design["body"]]
    legs = LEG_PROFILES[design["legs"]]
    head = HEAD_PROFILES[design["head"]]
    palette = design["palette"]
    if len(set(color.lower() for color in palette.values())) != 3 or any(
        not re.fullmatch(r"#[0-9a-fA-F]{6}", color) for color in palette.values()
    ):
        raise ValueError("Supply three distinct RGB palette colors.")
    result = []
    unit = grid["cellMeters"]
    for region in grid["regions"]:
        name = region["name"]
        shape = design["shapes"][name]
        if shape not in SHAPES:
            raise ValueError(f"Unsupported primitive for {name}.")
        x, y, z = region["center"]
        sx, sy, sz = region["size"]
        x *= profile
        sx *= profile
        is_leg = "legs" in name.casefold()
        leg_height = 8 if grid["bodyPlan"] == "biped" else 7
        if is_leg:
            y *= legs
            sy *= legs
        else:
            y += leg_height * (legs - 1)
        if name == "Head":
            sx *= head
            sy *= head
            sz *= head
        # Full region size maps to primitive scale; cylinders and capsules are twice as high as wide.
        scale = [sx * unit, sy * unit / (2 if shape in ("Capsule", "Cylinder") else 1), sz * unit]
        for suffix, sign in ((" Right", 1), (" Left", -1)) if region.get("mirror") else (("", 1),):
            result.append({"name": name + suffix, "shape": shape, "position": [sign * x * unit, y * unit, z * unit],
                           "scale": scale, "rotation": [0, 0, 0], "color": palette[region["role"]],
                           "size": [sx * unit, sy * unit, sz * unit]})
    return result


def side_projection(parts):
    floor = min(part["position"][1] - part["size"][1] / 2 for part in parts)
    # Positive X is the near side. Keep far limbs behind the torso and near limbs in front.
    ranked = sorted(parts, key=lambda part: part["position"][0])
    return [{"name": part["name"], "shape": part["shape"], "color": part["color"],
             "x": part["position"][2], "y": part["position"][1] - floor,
             "width": part["size"][2], "height": part["size"][1], "sort": index}
            for index, part in enumerate(ranked)]


def choose_design(grid, description):
    color = {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}
    schema = object_schema({
        "body": {"type": "string", "enum": list(PROFILES)},
        "legs": {"type": "string", "enum": list(LEG_PROFILES)},
        "head": {"type": "string", "enum": list(HEAD_PROFILES)},
        "palette": object_schema({role: color for role in ("body", "accent", "detail")}),
        "shapes": object_schema({region["name"]: {"type": "string", "enum": list(SHAPES)}
                                 for region in grid["regions"]}),
    })
    return structured_reply(
        "You are the local object prototyping specialist. Select an appropriate shape for each named grid "
        "region and a natural three-color palette. Choose body, leg and head profiles that suit the subject. "
        "The grid fixes joint positions and ground clearance. Use black or another dark detail color for eyes and nose. "
        "Use the same design for both dimensions. Return only the structured design.", description,
        json.dumps(grid), schema, 1200,
    )


def build_prefab(project, path, name, parts, script):
    arguments = {"objectName": name, "prefabPath": path, "partsJson": json.dumps(parts)}
    header = "".join(f"var {key} = {json.dumps(value)};\n" for key, value in arguments.items())
    code = (ROOT / "tools" / script).read_text()
    run_editor_eval(project, header + "var build = true;\n" + code, timeout=45)
    verification = run_editor_eval(project, header + "var build = false;\n" + code, timeout=30)
    if verification["partCount"] != len(parts):
        raise ValueError("Saved part count differs from the grid.")
    return verification


def render(project, prefab, paths):
    header = f"var prefabPath = {json.dumps(prefab)};\n"
    header += "var renderPaths = new string[] { " + ", ".join(json.dumps(str(path)) for path in paths) + " };\n"
    return run_editor_eval(project, header + (ROOT / "tools/unity_prototype_render.cs").read_text(), timeout=45)


def review(paths, brief, dimension):
    schema = object_schema({"recognizable": {"type": "boolean"}, "proportions": {"type": "boolean"},
                            "palette": {"type": "boolean"}, "observations": {"type": "string"}})
    images = [base64.b64encode(path.read_bytes()).decode() for path in paths]
    envelope = ollama("chat", {
        "model": MODEL, "stream": False, "keep_alive": 0, "think": False,
        "options": {"temperature": 0, "seed": 42, "num_predict": 450}, "format": schema,
        "messages": [{"role": "user", "images": images, "content":
            f"Evaluate a simple colored gameplay blockout in {dimension}. Brief: {brief}. "
            "Judge the rendered evidence. Accept simplified primitives. Check recognizable silhouette, "
            "head-to-body size, sufficient leg length and belly clearance, and an appropriate contrasting palette. "
            "A side view can hide far limbs. Evaluate two visible pairs by their positions, not by requiring four "
            "separate silhouettes. Reject stubby limbs, an excessively oversized torso or disconnected parts. "
            "Explain the proportional verdict in one or two sentences."}],
    })
    record_usage("grid visual review", envelope)
    verdict = json.loads(envelope["message"]["content"])
    if set(verdict) != set(schema["properties"]) or any(
        type(verdict[key]) is not bool for key in ("recognizable", "proportions", "palette")
    ) or not isinstance(verdict["observations"], str) or not verdict["observations"].strip():
        raise ValueError("Invalid visual proportion verdict.")
    return {**verdict, "model": MODEL, "passed": all(verdict[key] for key in ("recognizable", "proportions", "palette"))}


def run_grid_prototype(project, brief, asset_path):
    match = REQUEST.fullmatch(brief)
    if not match:
        return None
    body_plan, name, scene3, scene2, description = match.groups()
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-grid-prototype-"))
    result = {"route": "grid_prototype", "stage": "preflight", "verified": False, "evidence": str(evidence)}
    try:
        scene3, scene2 = (asset_path(project, scene, ".unity") for scene in (scene3, scene2))
        if scene3 == scene2:
            raise ValueError("Choose separate saved 3D and 2D scenes.")
        names = [name + " 3D", name + " 2D"]
        prefabs = [f"Assets/{label}-Prototype/{label}.prefab" for label in names]
        for prefab in prefabs:
            if (project / prefab).parent.exists():
                raise ValueError("Choose a new grid prototype name.")
        result.update(scenes=[scene3, scene2], prefabs=prefabs)
        for scene in (scene3, scene2):
            code = f"""
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath({json.dumps(scene)});
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode || !scene.isLoaded || scene.isDirty)
    throw new System.InvalidOperationException("Open the saved destination in Edit Mode.");
return true;
"""
            run_editor_eval(project, code, timeout=15)
        original = {scene: hashlib.sha256((project / scene).read_bytes()).hexdigest() for scene in (scene3, scene2)}
        result["stage"] = "design"
        grid = load_grid(body_plan.lower())
        design = choose_design(grid, description)
        parts = resolve_grid(grid, design)
        projected = side_projection(parts)
        for filename, data in (("design", design), ("grid", grid), ("parts3d", parts), ("parts2d", projected)):
            (evidence / f"{filename}.json").write_text(json.dumps(data, indent=2) + "\n")
        result["stage"] = "prefab_verification"
        result["saved"] = [
            build_prefab(project, prefabs[0], names[0], parts, "unity_object_prototype.cs"),
            build_prefab(project, prefabs[1], names[1], projected, "unity_grid_sprite.cs"),
        ]
        paths3 = [evidence / f"{view}.png" for view in ("front", "three-quarter", "rear", "side")]
        paths2 = [evidence / "side-2d.png"]
        result["stage"] = "visual_verification"
        render(project, prefabs[0], paths3)
        render(project, prefabs[1], paths2)
        ollama("generate", {"model": "qwen3:latest", "keep_alive": 0})
        reviews = [review(paths3, description, "3D"), review(paths2, description, "2D side view")]
        result["reviews"] = reviews
        if not all(item["passed"] for item in reviews):
            if any(hashlib.sha256((project / scene).read_bytes()).hexdigest() != digest
                   for scene, digest in original.items()):
                raise ValueError("A rejected review unexpectedly changed the destination.")
            raise ValueError("Qwen3-VL rejected at least one proportional review. " + " ".join(
                item["observations"] for item in reviews if not item["passed"]))
        result["stage"] = "placement"
        result["placements"] = []
        for scene, prefab, label in zip((scene3, scene2), prefabs, names):
            code = scene_code("instantiate_prefab", {"scene": scene, "prefab": prefab, "name": label,
                                                       "position": [0, 0, 0]}, project, asset_path)
            receipt = run_editor_eval(project, code, timeout=45)
            if receipt.get("verified") is not True:
                raise ValueError("Unity did not verify saved grid prefab placement.")
            result["placements"].append(receipt)
        result.update(stage="complete", verified=True)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    (evidence / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
