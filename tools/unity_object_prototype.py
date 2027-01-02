"""Discover or compose a colored primitive prefab before scene placement."""

import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

from unity_command_error import run_editor_eval
from unity_request_route import object_schema, structured_reply
from unity_scene_tools import scene_code
from unity_prototype_visual import review_prototype

REQUEST = re.compile(
    r"""^\s*["']?place a prototype named ([\w -]+?) in (Assets/[\w ./-]+?\.unity) at """
    r"""\((-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)\)\.\s+(.+?)["']?\s*$""",
    re.I | re.S,
)
KINDS = ("Cube", "Sphere", "Capsule", "Cylinder")
VECTOR = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
PART = object_schema({"name": {"type": "string"}, "parent": {"type": "string"},
                      "anchor": {"type": "string", "enum": [
                          "center", "top", "bottom", "front", "back", "right", "left",
                          "front-right", "front-left", "bottom-right", "bottom-left",
                          "front-leg", "rear-leg",
                      ]}, "mirror": {"type": "boolean"}, "shape": {"type": "string", "enum": KINDS},
                      "offset": VECTOR, "size": VECTOR, "rotation": VECTOR,
                      "color": {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"}})
MAIN = object_schema({key: value for key, value in PART["properties"].items()
                      if key in {"name", "shape", "size", "color"}})
BODY_PLANS = ("biped", "quadruped", "bird", "serpentine", "other")
SCHEMA = object_schema({"body_plan": {"type": "string", "enum": BODY_PLANS}, "main": MAIN, "parts": {"type": "array", "minItems": 2, "maxItems": 23, "items": PART}})
SCRIPT = Path(__file__).with_suffix(".cs")
PONYTAIL = re.compile(r"\bpony[ -]*tails?\b", re.I)
BODY_TAIL = re.compile(r"\btail\b", re.I)
ANCHORS = {
    "center": (0, 0, 0), "top": (0, 1, 0), "bottom": (0, -1, 0),
    "front": (0, 0, -1), "back": (0, 0, 1), "right": (1, 0, 0), "left": (-1, 0, 0),
    "front-right": (0.55, 0, -0.84), "front-left": (-0.55, 0, -0.84),
    "bottom-right": (0.55, -0.84, 0), "bottom-left": (-0.55, -0.84, 0),
    "front-leg": (0.65, -0.7, -0.65), "rear-leg": (0.65, -0.7, 0.65),
}


def validate_plan(plan, *, expected_body_plan=None):
    body_plan = plan["body_plan"]
    if body_plan not in BODY_PLANS or (expected_body_plan and body_plan != expected_body_plan):
        raise ValueError(f"Select the requested body plan: {expected_body_plan or ', '.join(BODY_PLANS)}.")
    quadruped = body_plan == "quadruped"
    main = plan["main"]
    parts = [
        {**main, "parent": "root", "anchor": "center", "mirror": False,
         "offset": [0, 0, 0], "rotation": [0, 0, 0]},
        *(part for part in plan["parts"] if part["name"].strip().casefold() != "root"),
    ]
    if not isinstance(parts, list) or not 2 <= len(parts) <= 24:
        raise ValueError("Expected 2–24 design parts.")
    placed, colors, names = {}, set(), set()
    resolved = []
    central_features = set()
    for part in parts:
        name, parent, color, shape = (part[field] for field in ("name", "parent", "color", "shape"))
        if parent.strip().casefold() in {"root", "", "none"} and part is not parts[0]:
            parent = main["name"]
            if name.casefold() == "head":
                part = {**part, "anchor": "top"}
        if name.casefold() == "root":
            raise ValueError("Root is a reserved invisible parent, never a primitive. "
                             "Remove the Root entry, start with Torso whose parent is root, and attach Head to Torso.")
        if not re.fullmatch(r"[\w -]{1,40}", name) or not name.strip() or name.casefold() in names:
            raise ValueError("Each design part needs a unique name. Use mirror for pairs.")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color) or shape not in KINDS:
            raise ValueError(f"Provide a supported primitive and explicit RGB color for {name}.")
        anchor = part["anchor"]
        if anchor not in ANCHORS or type(part["mirror"]) is not bool:
            raise ValueError(f"Invalid anchor or mirror setting on {name}.")
        offset, size, rotation = (part[field] for field in ("offset", "size", "rotation"))
        for vector in (offset, size, rotation):
            if not isinstance(vector, list) or len(vector) != 3 or any(
                type(axis) not in (int, float) or abs(axis) > 360 or not math.isfinite(axis) for axis in vector
            ):
                raise ValueError(f"Invalid transform on {name}.")
        if min(size) < 0 or sum(axis >= 0.01 for axis in size) < 2 or max(size) > 20 or max(map(abs, offset)) > 20:
            raise ValueError(f"Part {name} has invalid dimensions or is outside the composition bounds.")
        # A flat surface detail still needs thickness to survive Unity's mesh scaling.
        size = [max(axis, 0.01) for axis in size]
        if part is parts[0] and body_plan == "biped" and size[1] < max(size[0], size[2]):
            raise ValueError("A biped needs an upright torso: make its height Y the largest dimension.")
        mirror = part["mirror"]
        low_name = name.casefold()
        words = re.sub(r"([a-z])([A-Z])", r"\1 \2", name).casefold()
        center_feature = re.search(r"\b(heads?|noses?|snouts?|muzzles?)\b", words)
        if center_feature:
            role = center_feature[1].rstrip("s")
            feature = "muzzle" if role == "snout" else role
            if feature in central_features:
                raise ValueError(f"Use only one {feature}. Remove the duplicate and keep it centered.")
            central_features.add(feature)
            if parent in placed and placed[parent][2]:
                raise ValueError(f"Attach {name} to one unmirrored parent.")
            mirror = False
            offset = [0, offset[1], offset[2]]
            if role == "head" and parent in placed:
                anchor = "front" if body_plan in {"quadruped", "serpentine"} else "top"
                offset = [0, offset[1], 0]
            elif role != "head":
                anchor = "front"
        if body_plan in {"biped", "bird"} and re.fullmatch(
            r"(?:fore|hind|front|rear|back) ?legs?", low_name
        ):
            raise ValueError("Use one mirrored leg pair, with separate arms or wings if requested.")
        if body_plan == "serpentine" and re.search(r"\b(?:arms?|legs?|wings?)\b", words):
            raise ValueError("The serpentine body plan needs a limbless body.")
        if quadruped and parent in placed:
            if re.fullmatch(r"fore ?legs?|front ?legs?", low_name):
                anchor, mirror = "front-leg", True
            elif re.fullmatch(r"hind ?legs?|rear ?legs?|back ?legs?", low_name):
                anchor, mirror = "rear-leg", True
        if parent.casefold() == "head" and low_name in {"ear", "ears"}:
            anchor, mirror = "right", True
            head_size = placed[parent][1]
            size = [max(size[0], head_size[0] * 0.28), max(size[1], head_size[1] * 0.32),
                    size[2]]
            offset = [0, offset[1], 0]
        is_arm_pair = low_name in {"arm", "arms"} and mirror and parent in placed
        if is_arm_pair:
            anchor = "right"
            _, parent_size, _ = placed[parent]
            size = [max(size[0], parent_size[0] * 0.20), max(size[1], parent_size[1] * 0.45), size[2]]
            offset = [size[0] * 0.08, offset[1], offset[2]]
        is_ponytail = PONYTAIL.search(name) is not None
        is_tail = not is_ponytail and BODY_TAIL.search(name) is not None
        if is_ponytail or is_tail:
            roots = ("head",) if is_ponytail else ("hips", "pelvis", "torso", "body")
            attachment = next((key for role in roots for key in placed if key.casefold() == role), None)
            if attachment is None:
                raise ValueError(f"{name} needs an earlier {'head' if is_ponytail else 'hips or torso'} part.")
            parent = attachment
            anchor, mirror = "back", False
            offset = [0, 0, 0]
            if is_tail and shape in {"Capsule", "Cylinder"}:
                rotation = [62, 0, 0]
        if parent == "root":
            if placed or mirror:
                raise ValueError("Start with one unmirrored main form attached to root.")
            # The organizational root has no bounds, so its anchors coincide.
            position = offset
        else:
            if parent not in placed:
                raise ValueError(f"{name} must refer to an earlier parent by name.")
            origin, dimensions, parent_mirrored = placed[parent]
            mirror = mirror or parent_mirrored
            position = []
            for center, extent, side, delta, child_extent in zip(
                origin, dimensions, ANCHORS[anchor], offset, size
            ):
                if side:
                    # Keep an attachment intersecting the anchor surface rather than floating beyond it.
                    outward = max(-child_extent * 0.5, min(delta * math.copysign(1, side), child_extent * 0.15))
                    position.append(center + extent * side / 2 + math.copysign(1, side) * outward)
                else:
                    tangent = extent * 0.2
                    position.append(center + max(-tangent, min(delta, tangent)))
        if is_tail:
            if parent.casefold() in {"torso", "body"}:
                position[1] -= dimensions[1] * 0.35
            if shape in {"Capsule", "Cylinder"}:
                # Offset the center along the stem so its base remains at hip height.
                pitch = math.radians(rotation[0])
                stem = size[1] * 0.45
                position[1] += stem * math.cos(pitch)
                position[2] += stem * math.sin(pitch)
        if re.search(r"\b(?:eyes?|muzzle|nose|mouth)\b", name, re.I) and anchor not in {
            "front", "front-right", "front-left",
        }:
            raise ValueError(f"{name} needs a front-facing anchor to remain visible.")
        names.add(name.casefold())
        colors.add(color.lower())
        scale = [size[0], size[1] / (2 if shape in {"Capsule", "Cylinder"} else 1), size[2]]
        if mirror:
            if abs(position[0]) < 0.01:
                # A pair on a centered anchor gets symmetric lateral spacing.
                position = [max(dimensions[0] * 0.23, size[0] * 0.51), *position[1:]]
            for side, sign in (("Right", 1), ("Left", -1)):
                resolved.append({"name": f"{name} {side}", "shape": shape, "scale": scale, "color": color,
                                 "position": [sign * position[0], *position[1:]],
                                 "rotation": [rotation[0], sign * rotation[1], sign * rotation[2]]})
        else:
            resolved.append({"name": name, "shape": shape, "scale": scale, "color": color,
                             "position": position, "rotation": rotation})
        placed[name] = (position, size, mirror)
    if len(colors) < 2:
        raise ValueError("Use distinct colors for the main and accent regions.")
    if len({part["name"].casefold() for part in resolved}) != len(resolved):
        raise ValueError("Mirrored part names conflict with another part.")
    return resolved


def validate_landmark_design(parts, description):
    requirements = ((r"\b(?:two|pair of)\b[^,.]{0,32}\beyes\b", r"^eyes?\b", 2, "eyes"),
                    (r"\b(?:two|pair of)\b[^,.]{0,32}\bears\b", r"^ears?\b", 2, "ears"),
                    (r"\btail\b", r"^(?:body |animal )?tail\b", 1, "tail"),
                    (PONYTAIL.pattern, PONYTAIL.pattern, 1, "hair ponytail"))
    for requested, part_name, count, label in requirements:
        text = PONYTAIL.sub("", description) if label == "tail" else description
        if re.search(requested, text, re.I):
            pattern = re.compile(part_name, re.I)
            found = sum(bool(pattern.search(part["name"])) for part in parts)
            if found < count:
                raise ValueError(f"The brief requires {count} visible {label}; add the missing geometry.")
    head = next((part for part in parts if part["name"].casefold() == "head"), None)
    if head and re.search(r"\bdark (?:contrasting )?eyes\b", description, re.I):
        def luminance(color):
            return sum(weight * int(color[index:index + 2], 16)
                       for weight, index in zip((0.2126, 0.7152, 0.0722), (1, 3, 5)))

        for part in parts:
            if re.search(r"^eyes?\b", part["name"], re.I) and luminance(part["color"]) > luminance(head["color"]) - 25:
                raise ValueError("Use a darker eye material with visible contrast against the head.")


def run_object_prototype(project, brief, asset_path):
    match = REQUEST.fullmatch(brief)
    if not match:
        return None
    name, scene, x, y, z, description = match.groups()
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-object-prototype-"))
    result = {"route": "object_prototype", "stage": "preflight", "verified": False,
              "evidence": str(evidence), "scene": scene}
    try:
        scene = asset_path(project, scene, ".unity")
        candidates = []
        for index, path in enumerate((project / "Assets").rglob("*.prefab")):
            if index >= 5000:
                raise ValueError("Prefab discovery exceeded the search budget.")
            if path.stem.casefold() == name.casefold():
                candidates.append(asset_path(project, path.relative_to(project).as_posix(), ".prefab"))
        if len(candidates) > 1:
            raise ValueError("Several matching prefabs exist. Specify one explicitly.")
        state = run_editor_eval(project, f"""
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before placement.");
var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath({json.dumps(scene)});
if (!scene.isLoaded || scene.isDirty)
    throw new System.InvalidOperationException("Open the saved destination scene in the Editor.");
return new {{ ready = true }};
""", timeout=15)
        if not state["ready"]:
            raise ValueError("The destination scene is unavailable.")
        prefab = candidates[0] if candidates else f"Assets/ModuForge/Prototypes/{name}/{name}.prefab"
        result.update(prefab=prefab, reused=bool(candidates))
        if candidates:
            result["stage"] = "material_compatibility"
            compatibility = run_editor_eval(project, f"var sourcePrefabPath = {json.dumps(prefab)};\n" +
                                           SCRIPT.with_name("unity_prototype_urp_variant.cs").read_text(), timeout=45)
            if compatibility.get("verified") is not True:
                raise ValueError("The existing prototype's surface compatibility could not be verified.")
            result["materialCompatibility"] = compatibility
            prefab = asset_path(project, compatibility["prefab"], ".prefab")
            result["prefab"] = prefab
        if not candidates:
            result["stage"] = "design"
            instructions = (
                "You are the Unity object prototyping specialist. Plan a recognizable colored 3D primitive prefab. "
                "First pick body_plan from the brief: upright biped, quadruped, bird, serpentine, or other. "
                "Plan torso, pose, head position and limb count for that anatomy before laying out details. "
                "Bipeds stand on two legs with a vertical torso and separate arms. Quadrupeds use a horizontal "
                "torso with distinct front and rear leg pairs. Birds use two legs and separate wings; a serpentine "
                "creature uses a long limbless form. "
                "Create exactly one head and at most one nose and one snout or muzzle. Never mirror or duplicate "
                "any of those central features. A nose can sit on the center of the muzzle. Mirror paired eyes, "
                "ears, legs, arms or wings only. "
                "Return the torso as the separate main object. In parts, refer to it by its name. "
                "Each other part has a unique singular name and one earlier visible parent. "
                "The harness creates the invisible root. Size is the actual full XYZ dimensions in meters. Y is up and the subject faces negative Z. "
                "Anchors are named surfaces of the parent bounds. Offset is a small XYZ adjustment in meters from that anchor, "
                "not an absolute position. Attach facial features to Head at front or front-right; for a pair set mirror true. "
                "Use right for an ear pair, bottom-right for a leg pair, and back for a tail. Do not list left copies. "
                "Children of a mirrored part, such as pupils attached to eyes, are mirrored automatically. "
                "Use a single wide round head, round ears on its left and right edges, and a tan muzzle below two dark eyes. "
                "Place ears at the right anchor with mirror true and add a lighter inner ear on their front surface. "
                "Attach an anatomical tail to the back at hip or pelvis height, below the center of the torso. "
                "For a tailed animal include a long thin capsule named Tail. "
                "A hair Ponytail always attaches to the back of the Head at head height. "
                "Use dark eyes large enough to read from the gameplay camera, "
                "well separated and above the muzzle; place them at front-right with mirror true. Avoid placing another part "
                "in front of either eye. Do not add tiny pupils inside a dark eye. "
                "For symmetrical limbs and facial features, use one singular name and mirror true. "
                "Use small offsets: negative Y moves a muzzle below the head center, positive Y moves eyes up. "
                "The harness bounds offsets so connected parts stay near the surface. "
                "Use muted natural coat colors, a lighter muzzle and dark pupils, with an explicit #RRGGBB on every part. "
                "Return only the structured plan. Do not write scripts or edit files."
            )
            request = f"Object: {name}. {description}"
            explicit_plans = {"quadruped": r"\b(?:quadruped(?:al)?|four[- ]legged)\b",
                              "biped": r"\b(?:biped(?:al)?|upright two[- ]legged)\b",
                              "bird": r"\b(?:bird[- ]type|avian)\b",
                              "serpentine": r"\b(?:serpentine|snake[- ]type)\b"}
            expected_body_plan = next((kind for kind, pattern in explicit_plans.items()
                                       if re.search(pattern, description, re.I)), None)
            if expected_body_plan == "quadruped":
                instructions += (
                    " This brief calls for a quadruped, so use a horizontal torso longer along Z than Y. "
                    "Attach the head to the front of the torso. Use a mirrored Foreleg at front-leg and a "
                    "mirrored Hindleg at rear-leg, with similar leg lengths. The subject-specific landmarks "
                    "in the brief override generic suggestions about round ears, muzzle colors, and long tails. "
                    "For a quadruped capsule rotated 90 degrees, remember that its long axis starts along Y. "
                    "A torso formed from a scaled sphere already uses its full dimensions directly."
                )
            for attempt in range(2):
                plan = structured_reply(instructions, request, "", SCHEMA, 2600)
                (evidence / f"design-{attempt + 1}.json").write_text(json.dumps(plan, indent=2) + "\n")
                try:
                    parts = validate_plan(plan, expected_body_plan=expected_body_plan)
                    validate_landmark_design(parts, description)
                    (evidence / "resolved-parts.json").write_text(json.dumps(parts, indent=2) + "\n")
                    break
                except ValueError as error:
                    if attempt == 1:
                        raise
                    request += f" The verifier rejected the first plan. Correct this specific issue: {error}"
            result["bodyPlan"] = plan["body_plan"]
            values = {"objectName": name, "prefabPath": prefab, "partsJson": json.dumps(parts)}
            header = "".join(f"var {key} = {json.dumps(value)};\n" for key, value in values.items())
            code = SCRIPT.read_text()
            result["stage"] = "prefab_creation"
            run_editor_eval(project, header + "var build = true;\n" + code, timeout=45)
            result["stage"] = "prefab_verification"
            result["prefabVerification"] = run_editor_eval(project, header + "var build = false;\n" + code, timeout=30)
            if result["prefabVerification"]["partCount"] != len(parts):
                raise ValueError("Saved prefab part count does not match the design.")
        result["stage"] = "visual_verification"
        renders = [evidence / f"{angle}.png" for angle in ("front", "three-quarter", "rear")]
        render_code = (f"var prefabPath = {json.dumps(prefab)};\n"
                       + "var renderPaths = new string[] { " + ", ".join(json.dumps(str(path)) for path in renders)
                       + " };\n" + SCRIPT.with_name("unity_prototype_render.cs").read_text())
        run_editor_eval(project, render_code, timeout=45)
        visual = review_prototype(renders, f"{name}. {description}")
        (evidence / "visual.json").write_text(json.dumps(visual, indent=2) + "\n")
        result["visualVerification"] = visual
        if not visual["passed"]:
            missing = set(visual["missing_or_unclear_landmarks"])
            missing.update(name for name, view in visual["landmark_views"].items() if view == "missing_or_unclear")
            failed = [key for key in ("recognizable", "landmarks_visible", "coherent_parts", "appropriate_palette")
                      if not visual[key]]
            detail = " Missing or unclear: " + ", ".join(sorted(missing)) + "." if missing else ""
            raise ValueError("Qwen3-VL rejected the rendered prototype (" + ", ".join(failed) + ")."
                             + detail + " " + " ".join(visual["observations"]))
        result["stage"] = "placement"
        arguments = {"scene": scene, "prefab": prefab, "name": name, "position": [float(x), float(y), float(z)]}
        code = scene_code("instantiate_prefab", arguments, project, asset_path)
        result["placement"] = run_editor_eval(project, code, timeout=45)
        if result["placement"].get("verified") is not True:
            raise ValueError("Unity did not verify saved prefab placement.")
        result.update(stage="complete", verified=True)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    (evidence / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
