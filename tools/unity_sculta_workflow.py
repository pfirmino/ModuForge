"""Local model-led procedural mesh planning, strict Sculta export and review."""
import base64
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import time

from unity_sculta_import import target_path, import_prefab
from unity_sculta_surfaces import select_surfaces
from unity_sculta_layout import LAYOUT, CONTRACT, compile_layout
from unity_sculta_families import FAMILY, PARAMETERS, compile_family, palette_schema, validate_selection
from unity_m6_workflow import switch_model, residency
from unity_prototype_visual import MODEL, ollama
from unity_request_route import object_schema, structured_reply, record_usage
from unity_workflow_state import atomic_json, new_evidence, record_tool, remaining_time, usage_total, tool_total, enter_child_budget, child_budget_usage

REQUEST = re.compile(r"\bsculta\b", re.I)
ACTION = re.compile(r"\b(?:create|generate|model|build|author)\b", re.I)
def bounded_vector(low, high):
    return {"type": "array", "minItems": 3, "maxItems": 3,
            "items": {"type": "number", "minimum": low, "maximum": high}}
SHAPES = ("box", "cylinder", "sphere", "gable", "gable_front", "cylinder_x", "cylinder_y", "cone")
CUTTER = object_schema({"shape": {"type": "string", "enum": list(SHAPES)}, "size": bounded_vector(0.01, 1.4), "center": bounded_vector(-0.8, 0.8)})
PART = object_schema({
    "name": {"type": "string"}, "shape": {"type": "string", "enum": list(SHAPES)},
    "size": bounded_vector(0.015, 1), "center": bounded_vector(-0.5, 0.5), "color": bounded_vector(0, 1),
    "bevel": {"type": "number", "minimum": 0, "maximum": 0.2}, "edges": {"type": "string", "enum": ["vertical", "all", "top_rim"]},
    "cutters": {"type": "array", "maxItems": 4, "items": CUTTER},
})
PLAN = object_schema({"dimensions_m": bounded_vector(0.02, 30), "parts": {"type": "array", "minItems": 1, "maxItems": 12, "items": PART}})
ATTACHED_PART = object_schema({
    **PART["properties"], "parent": {"type": "string"},
    "face": {"type": "string", "enum": ["root", "left", "right", "front", "back", "bottom", "top"]},
})
ATTACHED_PLAN = object_schema({"dimensions_m": bounded_vector(0.02, 30),
    "parts": {"type": "array", "minItems": 1, "maxItems": 12, "items": ATTACHED_PART}})


def resolve_attachments(plan):
    """Place model-selected parts on model-selected parent faces with contact."""
    placed = {}
    faces = {"left": (0,-1), "right": (0,1), "front": (1,-1), "back": (1,1),
             "bottom": (2,-1), "top": (2,1)}
    for index, part in enumerate(plan["parts"]):
        parent = part.pop("parent")
        face = part.pop("face")
        if index == 0:
            if face != "root":
                raise ValueError("First part must be the root.")
            part["center"] = [0,0,0]
        else:
            if parent not in placed or face not in faces:
                raise ValueError(f"Part {part['name']} must attach to an earlier named parent face.")
            anchor = placed[parent]
            axis, sign = faces[face]
            offsets = part["center"]
            part["center"] = [c + offset * size for c,offset,size in zip(anchor["center"], offsets, anchor["size"])]
            overlap = 0.1 * min(anchor["size"][axis], part["size"][axis])
            part["center"][axis] = anchor["center"][axis] + sign * (
                (anchor["size"][axis] + part["size"][axis])/2 - overlap)
        placed[part["name"]] = part
    return plan


REVIEW_KEYS = ("recognizable", "features_visible", "coherent_geometry", "appropriate_palette")


def supported(brief):
    return bool(REQUEST.search(brief) and ACTION.search(brief) and re.search(r"\b(?:prop|mesh|geometry|model|workbench)\b", brief, re.I))


def explicit_dimensions(brief):
    match = re.search(r"\b(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*(?:m\b|metres?\b|meters?\b)", brief, re.I)
    return [float(value) for value in match.groups()] if match else None


def vector(value, low, high):
    if not isinstance(value, list) or len(value) != 3 or any(
            type(axis) not in (int, float) or not math.isfinite(axis) or not low <= axis <= high for axis in value):
        raise ValueError(f"Invalid vector: {value}")


def validate_plan(plan, dimensions=None):
    vector(plan["dimensions_m"], 0.02, 30)
    if dimensions and any(abs(a-b) > 0.001 for a, b in zip(plan["dimensions_m"], dimensions)):
        raise ValueError("The plan changed the explicit physical dimensions.")
    if not 1 <= len(plan["parts"]) <= 12:
        raise ValueError("Use one to twelve final visible parts.")
    names = set()
    for part in plan["parts"]:
        name = part["name"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", name) or name.casefold() in names:
            raise ValueError("Use unique simple names for final visible parts.")
        names.add(name.casefold())
        if part["shape"] not in SHAPES or part["edges"] not in {"vertical", "all", "top_rim"}:
            raise ValueError("Unsupported modeled shape or bevel selector.")
        vector(part["size"], 0.015, 1.0)
        vector(part["center"], -0.5, 0.5)
        vector(part["color"], 0, 1)
        if any(abs(c) + s/2 > 0.505 for c, s in zip(part["center"], part["size"])):
            raise ValueError(f"Part {name} exceeds the approved model envelope.")
        if (type(part["bevel"]) not in (int, float) or not 0 <= part["bevel"] <= 0.2
                or (part["shape"] != "box" and part["bevel"] != 0)):
            raise ValueError(f"Invalid bevel for {name}.")
        if not isinstance(part["cutters"], list) or len(part["cutters"]) > 4:
            raise ValueError("Use at most four inline Boolean cutters per part.")
        for cutter in part["cutters"]:
            if cutter["shape"] not in SHAPES:
                raise ValueError("Unsupported cutter primitive.")
            vector(cutter["size"], 0.01, 1.4)
            vector(cutter["center"], -0.8, 0.8)
    return plan


def fit_envelope(plan):
    """Fit the model-selected relative proportions to the requested physical envelope."""
    parts = plan["parts"]
    minimum = [min(p["center"][i] - p["size"][i]/2 for p in parts) for i in range(3)]
    maximum = [max(p["center"][i] + p["size"][i]/2 for p in parts) for i in range(3)]
    spans = [b-a for a,b in zip(minimum, maximum)]
    if any(not 0.35 <= span <= 1.8 for span in spans):
        raise ValueError(f"Relative geometry envelope {spans} is too distorted to fit safely.")
    centers = [(a+b)/2 for a,b in zip(minimum, maximum)]
    for part in parts:
        for item in [part, *part["cutters"]]:
            item["size"] = [v/s for v,s in zip(item["size"], spans)]
            item["center"] = [(v-c)/s for v,c,s in zip(item["center"], centers, spans)]
    return {"original_normalized_span": spans, "axis_scale": [1/span for span in spans]}


def source_for(plan):
    """Serialize the model's typed geometry; no object-specific templates."""
    size = plan["dimensions_m"]
    def number(value):
        return format(value, ".9g")
    def tuple_text(values):
        return ",".join(number(value) for value in values)
    def geometry(item, bevel=0, edges="vertical"):
        physical = [value * extent for value, extent in zip(item["size"], size)]
        if item["shape"] == "box":
            expression = f'box({tuple_text(physical)})'
        elif item["shape"] == "gable_front":
            width, depth, height = physical
            expression = (f'extrude2d([({number(-width/2)},{number(-height/2)}),'
                          f'({number(width/2)},{number(-height/2)}),(0,{number(height/2)})],'
                          f'{number(-depth/2)},{number(depth/2)},plane="xz")')
        elif item["shape"] == "gable":
            width, depth, height = physical
            expression = (f'extrude2d([({number(-depth/2)},{number(-height/2)}),'
                          f'({number(depth/2)},{number(-height/2)}),(0,{number(height/2)})],'
                          f'{number(-width/2)},{number(width/2)},plane="yz")')
        elif item["shape"]=="cone":
            expression=f'cone({number(.5*item.get("taper",.65))},0.5,1,segs=48) | scale({tuple_text(physical)})'
        else:
            primitive = {"cylinder":"cyl(0.5,1)","cylinder_x":"cyl(0.5,1,axis=x)","cylinder_y":"cyl(0.5,1,axis=y)","sphere":"sphere(0.5)"}[item["shape"]]
            expression = f'{primitive} | scale({tuple_text(physical)})'
        if bevel:
            expression += f' | bevel({edges},{number(bevel * min(physical))})'
        center = [value * extent for value, extent in zip(item["center"], size)]
        if any(center):
            expression += f' | move({tuple_text(center)})'
        return expression
    lines = ['units("m")']
    for part in plan["parts"]:
        expression = geometry(part, part["bevel"], part["edges"])
        for cutter in part["cutters"]:
            expression += f' | cut({geometry(cutter)})'
        if part.get("smooth"):
            expression += " | smooth(angle=45)"
        if "surface" in part:
            expression += " | unwrap(angle=45,margin=0.01)"
        expression += f' | mat("{part["name"]}_material", color=({tuple_text(part["color"])}), metallic={number(part.get("metallic",0))}, roughness={number(part.get("roughness",0.65))})'
        lines.append(f'{part["name"]} = {expression}')
    return "\n".join(lines) + "\n"


def sculta(arguments, directory, timeout=60):
    record_tool("sculta." + arguments[0])
    result = subprocess.run(["sculta", *arguments], cwd=directory, capture_output=True, text=True,
                            timeout=remaining_time(timeout))
    if result.returncode:
        raise ValueError(f"Sculta {arguments[0]} failed ({result.returncode}): {(result.stdout or result.stderr)[:1800]}")
    return result.stdout


def require_connected(parts):
    """Reject separated groups using conservative physical bounding-box contact."""
    names = sorted(parts)
    if not names:
        raise ValueError("No exported geometry.")
    neighbors = {name: set() for name in names}
    for index, left in enumerate(names):
        for right in names[index+1:]:
            a, b = parts[left], parts[right]
            gap = [max(a["bbox_min"][axis] - b["bbox_max"][axis],
                       b["bbox_min"][axis] - a["bbox_max"][axis], 0) for axis in range(3)]
            if max(gap) <= 0.0005:
                neighbors[left].add(right)
                neighbors[right].add(left)
    groups = []
    pending = set(names)
    while pending:
        visited = {min(pending)}
        frontier = list(visited)
        while frontier:
            for adjacent in neighbors[frontier.pop()] - visited:
                visited.add(adjacent)
                frontier.append(adjacent)
        groups.append(sorted(visited))
        pending -= visited
    if len(groups) > 1:
        raise ValueError("Disconnected physical part groups: " + json.dumps(groups) +
                         ". Resize/reposition parts so their occupied intervals overlap, including on height Z.")
    return groups


def validate_export(plan, evaluation, inspection, glb, *, connected=False):
    if not evaluation.get("ok") or evaluation.get("boolean_approximate") or not inspection.get("ok"):
        raise ValueError("Strict mesh evaluation or exported-file inspection failed.")
    wanted = {part["name"] for part in plan["parts"]}
    if set(evaluation["parts"]) != wanted:
        raise ValueError("Export included missing or unexpected intermediate parts.")
    def manifold(mesh):
        return (mesh.get("watertight") is True and mesh.get("consistent_winding") is True
                and all(mesh.get(key) == 0 for key in ("non_manifold_edges", "non_manifold_verts", "boundary_edges", "degenerate_faces", "nan_verts"))
                and mesh.get("volume", 0) > 0)
    if not all(manifold(mesh) for mesh in evaluation["parts"].values()) or not manifold(inspection["invariants"]):
        raise ValueError("A part or exported mesh failed watertight manifold checks.")
    contact_groups = require_connected(evaluation["parts"]) if connected else None
    actual = inspection["invariants"]["size"]
    expected = plan["dimensions_m"]
    if any(abs(a - b) > max(0.003, b * 0.12) for a, b in zip(actual, expected)):
        raise ValueError(f"Export dimensions {actual} differ from requested {expected}.")
    if inspection["invariants"]["tris"] > 20000:
        raise ValueError("Exceeded the prototype mesh triangle budget.")
    data = glb.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("Invalid GLB export.")
    length = struct.unpack_from("<I", data, 12)[0]
    document = json.loads(data[20:20 + length])
    colors = {material["name"]: material.get("pbrMetallicRoughness", {}).get("baseColorFactor", [])[:3]
              for material in document.get("materials", [])}
    material_by_part = {
        node["name"]: document["materials"][document["meshes"][node["mesh"]]["primitives"][0]["material"]]
        for node in document["nodes"]
    }
    def linear(value):
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
    for part in plan["parts"]:
        actual_color = material_by_part.get(part["name"], {}).get("pbrMetallicRoughness", {}).get("baseColorFactor", [])[:3]
        if actual_color is None or len(actual_color) != 3 or any(abs(a-b) > 0.01 for a, b in zip(actual_color, map(linear, part["color"]))):
            raise ValueError(f"Exported material color differs for {part['name']}.")
    return {"verified": True, "dimensions_m": actual, "triangles": inspection["invariants"]["tris"], "parts": sorted(wanted),
            "materials": colors, "watertight": True, "contact_groups": contact_groups, "warnings": evaluation.get("warnings", [])}


def _visual_review_once(directory, brief, image_names=("preview.png", "iso.png"), contract=None):
    switch_model(MODEL)
    envelope = ollama("chat", {
        "model": MODEL, "stream": False, "keep_alive": 0, "think": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 12288, "num_predict": 1000},
        "format": object_schema({**{key: {"type": "boolean"} for key in REVIEW_KEYS},
                                 "observations": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 6},
                                 "proportions_correct": {"type":"boolean"}, "defects": {"type":"array","items":{"type":"string"},"maxItems":8},
                                 "identified_object":{"type":"string"}}),
        "messages": [{"role": "user", "images": [
            base64.b64encode((directory / name).read_bytes()).decode() for name in image_names],
            "content": "First describe what the images actually depict and whether the object has a usable real-world silhouette. Do not infer features from the brief or part labels. Review the actual graybox-to-refined environment prop from multiple fixed views. "
                       "and the isometric close-up. Judge recognizability, explicitly requested visible details, coherent "
                       "geometry, and requested palette. Accept clean stylized prototype geometry. Reject missing or "
                       "ambiguous requested features and visible duplicate or detached shapes. Examine the gaps in the front and side views first; a shadow or apparent overlap in an isometric view is not evidence of physical contact. A through-opening shows the same background color within the aperture as outside the object; the side view may be occluded by its own thick supports. Do not mistake uniform camera background visible through an aperture for a filled surface. Check relative proportions, clear functional negative space, and each characteristic feature. A 3D feature can have different correct silhouettes in different views; a gabled roof has a triangular end view and rectangular top projection. Match reference-facing orientation and check other views for coherent geometry. Reject oversized details, blocked functional spaces, inaccurate silhouettes, uncertain features, and malformed or visibly detached parts. List every material defect concisely, with each observation and defect at most one short sentence. If there are no defects, return an empty defects array [], not a no-defect sentence. Return complete JSON. Do not pass a prop merely because it is vaguely similar. Brief: " + brief + "\nIndependent design criteria: " + json.dumps(contract or {})}],
    })
    record_usage("sculta visual review", envelope)
    return normalize_visual_review(json.loads(envelope["message"]["content"]))


def normalize_visual_review(review):
    """Admit only a complete typed visual verdict; keep real defects intact."""
    if not isinstance(review,dict):
        raise ValueError("Visual review must be a JSON object.")
    for key in (*REVIEW_KEYS,"proportions_correct"):
        if type(review.get(key)) is not bool:
            raise ValueError("Missing or invalid visual review boolean: "+key)
    for key,minimum,maximum in (("observations",1,6),("defects",0,8)):
        values=review.get(key)
        if not isinstance(values,list) or not minimum<=len(values)<=maximum or any(not isinstance(value,str) or not value.strip() for value in values):
            raise ValueError("Missing or invalid visual review list: "+key)
    if not isinstance(review.get("identified_object"),str) or not review["identified_object"].strip():
        raise ValueError("Missing identified object in visual review.")
    # Normalize unequivocal no-defect prose only. Preserve the raw verdict,
    # and never discard a description of an actual defect.
    defects=review["defects"]
    if defects and all(re.fullmatch(
        r"\s*no (?:material |visible |major |significant )?defects?(?: (?:were )?(?:observed|found|identified|detected))?(?: in (?:the )?(?:geometry|rendering|geometry or rendering|images|views))?\.?\s*",text,re.I) for text in defects):
        review["raw_defects"]=defects[:]
        review["defects"]=[]
    review["passed"]=all(review[key] for key in (*REVIEW_KEYS,"proportions_correct")) and not review["defects"]
    return review


def visual_review(directory, brief, image_names=("preview.png", "iso.png"), contract=None):
    try:
        return _visual_review_once(directory,brief,image_names,contract)
    except (ValueError,KeyError,TypeError) as error:
        atomic_json(directory/("review-invalid-"+image_names[0].replace(".png","")+".json"),{"reason":str(error)})
        return _visual_review_once(directory,brief+" Return compact complete JSON without long explanations.",image_names,contract)


def run_sculta_workflow(brief):
    if not supported(brief):
        return None
    evidence = new_evidence()
    started = time.monotonic()
    settings = {"MODUFORGE_USAGE_JSONL": str(evidence / "usage.jsonl"),
                "MODUFORGE_TOOL_LEDGER": str(evidence / "tools.jsonl"), "MODUFORGE_WORKFLOW_TOOLS": "100",
                "MODUFORGE_WORKFLOW_TOKENS": "45000", "MODUFORGE_WORKFLOW_DEADLINE": str(started + 900)}
    previous, initial_tokens, initial_tools = enter_child_budget(settings)
    result = {"route": "sculta_workbench", "verified": False, "stage": "preflight", "evidence": str(evidence), "brief": brief, "project": str(Path.cwd().resolve()), "attempts": []}
    def save():
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        result["observed_tokens"], result["observed_tool_calls"] = child_budget_usage(initial_tokens, initial_tools)
        atomic_json(evidence / "result.json", result)
    try:
        prefab = target_path(brief)
        if prefab:
            project=Path.cwd().resolve()
            target=project/prefab
            folder=project/(Path(prefab).with_suffix("").as_posix()+"-Geometry")
            if (".." in Path(prefab).parts or not target.resolve().is_relative_to(project/"Assets") or
                not target.parent.is_dir() or target.exists() or folder.exists()):
                raise ValueError("Choose a new unoccupied prefab and geometry output folder beneath Assets.")
        textured = bool(re.search(r"\b(?:texture[ds]?|texturing|UVs?|wood grain|brushed metal)\b", brief, re.I))
        if textured and not prefab:
            raise ValueError("Textured prop requests require a Unity prefab output for texture validation.")
        if re.search(r"Assets/[^\n]+?\.unity\b", brief, re.I):
            raise ValueError("Scene placement is a separate pending gate. Specify a new prefab output path.")
        version = sculta(["--version"], evidence).strip()
        spec = sculta(["spec"], evidence)
        result["version"] = version
        (evidence / "language-spec.txt").write_text(spec)
        dimensions = explicit_dimensions(brief)
        connected = bool(re.search(r"\b(?:touching|connected|detached|disconnected|assembled)\b", brief, re.I))
        attachment_guidance = (
            "For connected props use a parent-face attachment tree: first part is the root (face root, parent empty). "
            "Every other part chooses an earlier named parent and a face left/right (X), front/back (Y), bottom/top (Z). "
            "For attached parts center is a relative tangent offset as a fraction of the parent size, not world center. "
            "The tool supplies the face-axis position and slight contact overlap. Use different tangent offsets for distinct "
            "supports. Choose physical shape sizes relative to the total target dimensions. "
        ) if connected else ""
        contract = None
        family = "freeform"
        if connected and dimensions:
            switch_model("qwen3:latest")
            family = structured_reply(
                "Choose the generic geometry family. Seating covers chairs, benches and similar supported seating with backrests; cylindrical_vessel covers upright cylindrical storage containers with a base and cap. Small_building covers a single-story building with gable or flat roof, entry and windows. Four_wheel_vehicle covers a stylized car or similar four-wheel vehicle with body, cabin, wheels and lights. Arched_opening covers a freestanding masonry arch, gate or doorway with a curved through-opening. Open_shelving covers open storage shelving or racks with distinct horizontal shelves and upright sides. Hollow_planter covers a tapered round pot or planter with an open top, solid base and continuous side wall. Choose freeform for other objects.",
                brief, "", FAMILY, 150, timeout=120)["family"]
            result["family"] = family
            contract = structured_reply(
                "You are a product design reviewer. Derive realistic functional proportions and visible structural features for the requested object. "
                "Describe essential proportions in plain relative language, count and placement of supports, negative space, and the relative size of small details. Avoid exact numeric measurements except those explicitly specified by the user. Do not invent extra embellishments, texture requirements or unsupported rotation. "
                "State decisive visual rejection criteria. Keep the list short and focused on recognizable functional form.",
                brief, "", CONTRACT, 850, timeout=120)
            atomic_json(evidence / "design-contract.json", contract)
        feedback = ""
        previous_plan = None
        for attempt in range(1, 5):
            directory = evidence / f"attempt-{attempt}"
            directory.mkdir()
            row = {"attempt": attempt}
            result["attempts"].append(row)
            try:
                result["stage"] = "geometry_plan"
                save()
                switch_model("qwen3:latest")
                if family in PARAMETERS:
                    selected_schema = palette_schema(family, brief)
                    config = structured_reply(
                        "You are a procedural modeling specialist. Select physically plausible proportions for the chosen general prop family. "
                        "Choose small, medium, or large proportional categories to achieve natural functional dimensions. Select the closest named color palette entry. "
                        "For vertical panels keep thickness small; keep the principal body dominant and cap or fittings small. "
                        "Choose semantically appropriate palette names; warm wood should resemble naturally brown wood, not peach or pink. Use the exact typed schema. Correct any previous validation feedback.",
                        brief, json.dumps({"family":family,"dimensions_m":dimensions,"design_contract":contract,
                                           "explicit_palette":{key: field["enum"][0] for key,field in selected_schema["properties"].items() if len(field.get("enum",[])) == 1},
                                           "previous_feedback":feedback}), selected_schema, 1200, timeout=120, seed=41+attempt)
                    atomic_json(directory / "family-parameters.json", config)
                    validate_selection(selected_schema, config)
                    plan = compile_family(family,config,dimensions)
                elif contract:
                    layout = structured_reply(
                        "Design an accurate recognizable prop using named three-axis intervals on a 0–100 grid. Width is left/right; depth is front/back (0 front, 100 back); height is bottom/top (0 ground, 100 top). "
                        "Each part's width, depth, height fields are min/max integer coordinate ranges, never sizes. A 10-grid-unit span at position 20 uses min 20 max 30, never min 10 max 10. Every interval min must be less than max.  Use thin structural panels and beams, appropriate functional voids, "
                        "small detail footprints and meaningful supporting structure based on the design contract. The main silhouette must reach all six envelope boundaries. "
                        "Parts must overlap slightly at physical joints. Use mirror width/depth/both for repeated symmetric parts, with the original on one side, not at center. "
                        "Mirror only when symmetry makes sense. Cylinders are upright along height, use equal physical width/depth for circular shape. Use colors in sRGB. "
                        "Do not fill functional negative space or duplicate parts. Return only the typed layout. Correct every previous rejection.",
                        brief, json.dumps({"dimensions_m":dimensions,"design_contract":contract,"previous_feedback":feedback,
                                           "previous_layout":previous_plan if attempt == 2 else None}), LAYOUT, 3500, timeout=120, seed=41+attempt)
                    previous_plan = layout
                    atomic_json(directory / "layout.json",layout)
                    plan = compile_layout(layout, dimensions)
                else:
                    plan = structured_reply(
                    "You are a local procedural prop geometry specialist. Design final visible named parts using "
                    "the supported typed geometry operations. Use physical dimensions in metres (width X, depth Y, height Z). "
                    "All part sizes and center positions are normalized fractions of the requested full envelope: "
                    "a full-sized part has size [1,1,1], center [0,0,0]; parts must remain within the centered envelope. "
                    "Z is height, ground is -0.5, top is +0.5. For every part compute its minimum and maximum "
                    "as center minus/plus half size. Aim to occupy the full envelope; the tool fits relative geometry to the full dimensions. "
                    "Parts that should connect must overlap slightly, never merely meet at identical vertices. "
                    "Use simple box, cylinder or sphere. Bevel is the fraction of each box's smallest physical "
                    "dimension, 0 to 0.2; cylinder and sphere MUST have bevel 0. Choose RGB colors from 0 to 1. "
                    "Use cutters: [] for solid components. Only use cutters when a visible recess or hole is expressly needed; "
                    "all three cutter dimensions must be strictly positive. Do not use cutters for bevels. "
                    "Inline subtractive cutters use the same world-normalized coordinates, may extend beyond the surface, "
                    "and never appear as separate final parts. Include requested visible detail without stray intermediate parts. "
                    "Use a small number of purposeful components, preserve the stated physical dimensions and respond to "
                    "actual prior validation feedback. " + attachment_guidance + "Long upright elements have their largest dimension on Z; a thin vertical panel has its smallest dimension on X or Y. Distinct supports use distinct horizontal centers. Avoid stacked floating pieces. Return only typed geometry.",
                    brief, json.dumps({"explicit_dimensions_m": dimensions, "previous_plan": previous_plan if "Disconnected physical part groups" in feedback or (result["attempts"][-2:-1] and result["attempts"][-2].get("geometry")) else None,
                                      "previous_feedback": feedback, "installed_language": spec[:3500]}), ATTACHED_PLAN if connected else PLAN, 3600, timeout=240)
                if not contract:
                    previous_plan = json.loads(json.dumps(plan))
                atomic_json(directory / "plan.json", plan)
                if connected and not contract:
                    resolve_attachments(plan)
                row["envelope_fit"] = fit_envelope(plan)
                validate_plan(plan, dimensions)
                if textured:
                    result["stage"] = "surface_plan"
                    save()
                    row["surface_plan"] = select_surfaces(plan, brief, directory, feedback)
                atomic_json(directory / "fitted-plan.json", plan)
                (directory / "model.sculta").write_text(source_for(plan))
                result["stage"] = "strict_export"
                save()
                evaluation = json.loads(sculta(["eval", "--strict", "--no-fs", "--json", "--scene", "--profile", "visual",
                    "--critique", "--out", "model.glb", "--render", "preview.png", "--size", "768", "model.sculta"], directory))
                atomic_json(directory / "evaluation.json", evaluation)
                inspection = json.loads(sculta(["inspect", "--json", "model.glb"], directory))
                atomic_json(directory / "inspection.json", inspection)
                geometry = validate_export(plan, evaluation, inspection, directory / "model.glb",
                                           connected=connected)
                row["geometry"] = geometry
                if plan.get("functional_checks"):
                    from unity_sculta_functional import verify_openings
                    row["functional_geometry"]=verify_openings(directory/"model.glb",geometry,plan)
                    atomic_json(directory/"functional-geometry.json",row["functional_geometry"])
                sculta(["render", "--strict", "--no-fs", "--scene", "--view", "iso", "--size", "768",
                        "--out", "iso.png", "model.sculta"], directory)
                result["stage"] = "visual_review"
                save()
                review = visual_review(directory, brief + (" Review geometry and base palette only; texture application is checked in the Unity render stage." if textured else ""), contract=contract if family == "freeform" else None)
                row["review"] = review
                atomic_json(directory / "review.json", review)
                if not review["passed"]:
                    raise ValueError("Visual review did not accept the prop: " + json.dumps(review))
                if prefab:
                    result["stage"] = "unity_import"
                    save()
                    result["unity"] = import_prefab(Path.cwd().resolve(), prefab, directory, geometry, require_urp=bool(re.search(r"\bURP\b", brief,re.I)), surfaces=row.get("surface_plan"), functional_openings=bool(plan.get("functional_checks")))
                    result["stage"] = "unity_visual_review"
                    save()
                    unity_review = visual_review(directory, brief, ("unity-0.png", "unity-1.png", "unity-2.png", "unity-3.png"), contract=contract if family == "freeform" else None)
                    atomic_json(directory / "unity-review.json", unity_review)
                    if not unity_review["passed"] and row.get("functional_geometry",{}).get("verified") and any(
                        re.search(r"\b(?:opening|aperture|cavity|compartment|negative space|cutout)\b",defect,re.I)
                        for defect in unity_review.get("defects",[])):
                        # The mesh probes and visual response disagree. Re-render
                        # actual saved geometry against a different contrasting
                        # background and ask for a new independent verdict.
                        from unity_sculta_import import render_prefab_views
                        alternate=render_prefab_views(Path.cwd().resolve(),prefab,directory,prefix="opening-review",background=(.63,.84,.91))
                        row["first_unity_review"]=unity_review
                        unity_review=visual_review(directory,brief+" Inspect the actual through-opening and visible background carefully.",tuple(Path(path).name for path in alternate),contract=contract if family=="freeform" else None)
                        atomic_json(directory/"unity-opening-review.json",unity_review)
                    result["unity"]["review"] = unity_review
                    if not unity_review["passed"]:
                        raise ValueError("Unity rendered prefab did not pass local visual review.")
                row["status"] = "passed"
                result.update(verified=True, stage="complete", model=str(directory / "model.glb"),
                              source=str(directory / "model.sculta"), preview=str(directory / "preview.png"),
                              residents=residency())
                break
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
                feedback = str(error)
                row.update(status="failed", reason=feedback)
                result["reason"] = feedback
                save()
                if result["stage"].startswith("unity_"):
                    break
        if result["verified"]:
            result.pop("reason", None)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    finally:
        save()
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return result
