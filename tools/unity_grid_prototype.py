"""Generate two Unity representations from a shared, constrained object grid."""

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
    r'^\s*["\x27]?create a shared (biped|quadruped|vehicle|building|vegetation|furniture|prop|avian|serpentine) grid prototype named ([\w -]+?) in '
    r'(Assets/[\w ./-]+?\.unity) and (Assets/[\w ./-]+?\.unity)\.\s+(.+?)["\x27]?\s*$',
    re.I | re.S,
)
SHAPES = ("Sphere", "Cube", "Capsule", "Cylinder")
PROFILES = {"slender": 0.85, "medium": 1.0, "stocky": 1.15}
LEG_PROFILES = {"short": 0.85, "medium": 1.0, "long": 1.15}
HEAD_PROFILES = {"small": 0.90, "medium": 1.0, "large": 1.12}


def load_grid(body_plan, description=""):
    grid = json.loads((ROOT / "packages/com.moduforge.prototyping/PrototypeGrids" / f"{body_plan}.json").read_text())
    grid["regions"] = [region for region in grid["regions"]
                       if "when" not in region or re.search(region["when"], description, re.I)]
    return grid


def resolve_grid(grid, design):
    profile = PROFILES[design["body"]]
    creature = grid["bodyPlan"] in {"biped", "quadruped"}
    legs = LEG_PROFILES[design["legs"]] if creature else 1
    head = HEAD_PROFILES[design["head"]] if creature else 1
    palette = design["palette"]
    if len({palette[role].lower() for role in ("body", "accent", "detail")}) != 3 or any(
        not re.fullmatch(r"#[0-9a-fA-F]{6}", color) for color in palette.values()
    ):
        raise ValueError("Supply three distinct RGB palette colors.")
    result = []
    unit = grid["cellMeters"]
    for region in grid["regions"]:
        name = region["name"]
        shape = design["shapes"][name]
        if shape not in region.get("shapes", SHAPES):
            raise ValueError(f"Unsupported primitive for {name}.")
        x, y, z = region["center"]
        sx, sy, sz = region["size"]
        x *= profile
        sx *= profile
        is_leg = "legs" in name.casefold()
        leg_height = 8 if grid["bodyPlan"] == "biped" else 7
        if creature:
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
        rotation = [0, 0, 0]
        sprite_shape = shape
        if region.get("axis") == "x" and shape == "Cylinder":
            # Wheel axis is lateral. Convert full world bounds to the cylinder's local dimensions.
            rotation = [0, 0, 90]
            scale = [sy * unit, sx * unit / 2, sz * unit]
            sprite_shape = "Sphere"
        for suffix, sign in ((" Right", 1), (" Left", -1)) if region.get("mirror") else (("", 1),):
            result.append({"name": name + suffix, "shape": shape, "position": [sign * x * unit, y * unit,
                                        (z + sign * region.get("mirrorDepth", 0)) * unit],
                           "scale": scale, "rotation": rotation, "spriteShape": sprite_shape, "color": palette[region["role"]],
                           "size": [sx * unit, sy * unit, sz * unit]})
    return result


def side_projection(parts):
    floor = min(part["position"][1] - part["size"][1] / 2 for part in parts)
    # Positive X is the near side. Keep far limbs behind the torso and near limbs in front.
    ranked = sorted(parts, key=lambda part: part["position"][0])
    projected = []
    for index, part in enumerate(ranked):
        color = part["color"]
        if re.match(r"^(?:arms?|legs?) (?:Right|Left)$", part["name"], re.I):
            # Depth tint distinguishes overlapping limbs while retaining the coat hue.
            factor = 1.18 if part["position"][0] > 0 else 0.76
            color = "#" + "".join(f"{min(255, round(int(color[i:i+2], 16) * factor)):02X}"
                                  for i in (1, 3, 5))
        projected.append({"name": part["name"], "shape": part.get("spriteShape", part["shape"]), "color": color,
                          "baseColor": part["color"], "x": part["position"][2],
                          "y": part["position"][1] - floor, "width": part["size"][2],
                          "height": part["size"][1], "sort": index})
    return projected



def choose_design(grid, description):
    color = {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}
    creature = grid["bodyPlan"] in {"biped", "quadruped"}
    properties = {
        "body": {"type": "string", "enum": list(PROFILES)},
        "palette": object_schema({role: color for role in dict.fromkeys(
            ("body", "accent", "detail", *(region["role"] for region in grid["regions"])))}),
        "shapes": object_schema({region["name"]: {"type": "string", "enum": list(region.get("shapes", SHAPES))}
                                 for region in grid["regions"]}),
    }
    if creature:
        properties.update(legs={"type": "string", "enum": list(LEG_PROFILES)},
                          head={"type": "string", "enum": list(HEAD_PROFILES)})
    guidance = (
        "Use dark detail colors for eyes and nose. Choose leg and head profiles appropriate to the subject."
        if creature else
        "Choose colors appropriate to all roles in the requested object. The template reserves support and functional regions."
    )
    return structured_reply(
        "You are the local object prototyping specialist. Select an appropriate shape for each named grid "
        "region and a three-color palette. Choose a width profile that suits the subject. "
        + guidance + " Use the same design for both dimensions. Return only the structured design.",
        description, json.dumps(grid), object_schema(properties), 1200,
    )



def check_explicit_colors(grid, design, description):
    if grid["bodyPlan"] == "avian" and re.search(r"\byellow beak\b", description, re.I):
        color = design["palette"]["beak"]
        red, green, blue = (int(color[i:i+2], 16) for i in (1, 3, 5))
        if red < 160 or green < 115 or min(red, green) - blue < 50 or red - green > 100:
            raise ValueError("The brief requires a visibly yellow beak. Select a yellow beak palette color.")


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


def review(paths, brief, dimension, body_plan):
    schema = object_schema({"recognizable": {"type": "boolean"}, "proportions": {"type": "boolean"},
                            "palette": {"type": "boolean"}, "observations": {"type": "string"}})
    images = [base64.b64encode(path.read_bytes()).decode() for path in paths]
    criteria = {
        "biped": "Check a balanced upright torso, one head, separate arms and two grounded legs.",
        "quadruped": "Check head-to-body balance, front and rear leg pairs, leg height and belly clearance.",
        "vehicle": "Check a coherent car or vehicle silhouette, connected chassis and cabin, round grounded wheel pairs, "
                   "and relative wheel and cabin proportions.",
        "building": "Check a stable building footprint, connected roof and walls, and appropriately sized openings.",
        "vegetation": "Check a rooted trunk and connected leaf canopy, with recognizable tree proportions.",
        "furniture": "Check a stable chair seat and backrest with grounded connected leg pairs.",
        "prop": "Check a recognizable barrel silhouette with a cylindrical container, contrasting bands and lid.",
        "avian": "Check a recognizable bird with one head, beak, wings, two grounded feet and tail.",
        "serpentine": "Check a continuous, tapered limbless snake body, distinct head and long tail.",
    }
    proportion_criteria = criteria[body_plan]
    envelope = ollama("chat", {
        "model": MODEL, "stream": False, "keep_alive": 0, "think": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 12288, "num_predict": 450}, "format": schema,
        "messages": [{"role": "user", "images": images, "content":
            f"Evaluate a simple colored gameplay blockout in {dimension}. Brief: {brief}. "
            "Judge the rendered evidence. Accept simplified primitives. Check recognizable silhouette and palette. "
            + proportion_criteria + " In side view, near and far features may overlap. Reject disconnected or visibly disproportioned parts. "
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
        prefabs = [f"Assets/ModuForge/Prototypes/{label}/{label}.prefab" for label in names]
        legacy = [f"Assets/{label}-Prototype/{label}.prefab" for label in names]
        for index, old_path in enumerate(legacy):
            if (project / old_path).is_file():
                if (project / prefabs[index]).is_file():
                    raise ValueError("Both legacy and consolidated grid prefabs exist; choose the intended asset.")
                prefabs[index] = old_path
        existing = [(project / prefab).is_file() for prefab in prefabs]
        if any(existing) and not all(existing):
            raise ValueError("The named grid has only one saved dimensional variant.")
        reused = all(existing)
        if not reused and any((project / prefab).parent.exists() for prefab in prefabs):
            raise ValueError("Choose an unused grid prototype name.")
        result.update(scenes=[scene3, scene2], prefabs=prefabs, reused=reused)
        for scene in (scene3, scene2):
            code = f"""
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before constructing a grid.");
for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
    if (UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
        throw new System.InvalidOperationException("Save existing scene edits before opening the destination.");
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath({json.dumps(scene)});
if (!scene.isLoaded)
{{
    var active = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
    var mode = string.IsNullOrEmpty(active.path) ? UnityEditor.SceneManagement.OpenSceneMode.Single :
        UnityEditor.SceneManagement.OpenSceneMode.Additive;
    scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene({json.dumps(scene)}, mode);
}}
return scene.isLoaded;
"""
            run_editor_eval(project, code, timeout=15)
        original = {scene: hashlib.sha256((project / scene).read_bytes()).hexdigest() for scene in (scene3, scene2)}
        grid = load_grid(body_plan.lower(), description)
        if reused:
            result["stage"] = "reuse_verification"
            header = f"var prefab3 = {json.dumps(prefabs[0])};\nvar prefab2 = {json.dumps(prefabs[1])};\n"
            result["reuseVerification"] = run_editor_eval(project,
                header + (ROOT / "tools/unity_grid_reuse.cs").read_text(), timeout=30)
        else:
            result["stage"] = "design"
            request = description
            for attempt in range(2):
                design = choose_design(grid, request)
                try:
                    check_explicit_colors(grid, design, description)
                    parts = resolve_grid(grid, design)
                    break
                except ValueError as error:
                    (evidence / f"rejected-design-{attempt + 1}.json").write_text(json.dumps(design, indent=2))
                    if attempt == 1:
                        raise
                    request += " Correct this design rejection: " + str(error)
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
        reviews = [review(paths3, description, "3D", grid["bodyPlan"]),
                   review(paths2, description, "2D side view", grid["bodyPlan"])]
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


VISUAL_REVIEW_REQUEST = re.compile(
    r'^\s*["\x27]?review the (2d|3d) '
    r'(biped|quadruped|vehicle|building|vegetation|furniture|prop|avian|serpentine) grid prefab at '
    r'(Assets/[\w ./-]+?\.prefab)\.\s+(.+?)["\x27]?\s*$', re.I | re.S,
)


def run_grid_visual_review(project, brief, asset_path):
    """Recheck a saved dimensional variant under the currently active renderer."""
    match = VISUAL_REVIEW_REQUEST.fullmatch(brief)
    if not match:
        return None
    dimension, family, prefab, description = match.groups()
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-grid-review-"))
    result = {"route": "grid_visual_review", "stage": "preflight", "verified": False,
              "prefab": prefab, "evidence": str(evidence)}
    try:
        prefab = asset_path(project, prefab, ".prefab")
        before = hashlib.sha256((project / prefab).read_bytes()).hexdigest()
        result["pipeline"] = run_editor_eval(project, """
var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
return new { name = pipeline == null ? "Built-in" : pipeline.name,
    type = pipeline == null ? "Built-in" : pipeline.GetType().FullName,
    asset = UnityEditor.AssetDatabase.GetAssetPath(pipeline) };
""", timeout=15)
        result["stage"] = "render"
        paths = [evidence / name for name in (
            ("side-2d.png",) if dimension.lower() == "2d" else ("front.png", "three-quarter.png", "rear.png", "side.png"))]
        render(project, prefab, paths)
        result["stage"] = "visual_verification"
        ollama("generate", {"model": "qwen3:latest", "keep_alive": 0})
        result["review"] = review(paths, description, "2D side view" if dimension.lower() == "2d" else "3D", family.lower())
        result["prefab_unchanged"] = hashlib.sha256((project / prefab).read_bytes()).hexdigest() == before
        if not result["review"]["passed"] or not result["prefab_unchanged"]:
            raise ValueError("The visual review or unchanged-prefab check failed.")
        result.update(stage="complete", verified=True)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    (evidence / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
