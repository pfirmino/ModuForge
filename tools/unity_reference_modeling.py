"""Build and review individual reference assets using local specialist models."""
import json
import hashlib
import os
from pathlib import Path
import re
import time
import subprocess

try:
    from jsonschema import ValidationError
except ImportError:
    class ValidationError(ValueError):
        pass

from unity_reference_image import (
    MODEL, image_bytes, ollama, switch_model, validate_scene, validate_parts, SCENE_SCHEMA, PART_SCHEMA, DEPENDENCY_ERROR,
)
from unity_request_route import object_schema, structured_reply, record_usage
from unity_grid_prototype import build_prefab, render, ROOT
from unity_command_error import run_editor_eval
from unity_workflow_state import atomic_json, new_evidence, enter_child_budget, child_budget_usage, restore_scope, record_tool

REQUEST = re.compile(r'\bmodel (?:the )?(?:individual )?(?:reference )?assets\b', re.I)
SPEC = re.compile(r'["\']((?:/|Assets/)[^"\'\n]+/scene-spec\.json)["\']|((?:/|Assets/)[\w./-]+/scene-spec\.json)')
DEST = re.compile(r'\b(Assets/[A-Za-z0-9_/-]+)\b')
PLAN = object_schema({
    "shape": {"type": "string", "enum": ["circle", "triangle", "rectangle", "Cube", "Sphere", "Cylinder", "Capsule", "floor", "background", "compound", "sculta", "unsupported"]},
    "depth_ratio": {"type": "number", "minimum": 0, "maximum": 3},
    "reason": {"type": "string"},
})
REVIEW = object_schema({key: {"type": "boolean"} for key in ("silhouette", "proportions", "palette")} | {"reason": {"type": "string"}})


def select_plan(brief, item, dimension, feedback):
    from copy import deepcopy
    schema=deepcopy(PLAN)
    schema["properties"]["shape"]["enum"]=(["circle","triangle","rectangle","compound","background","unsupported"] if dimension=="2d"
        else ["Cube","Sphere","Cylinder","Capsule","floor","background","compound","sculta","unsupported"])
    if dimension=="3d" and len(item["material_ids"])==1:
        # Visible faces and end caps of one solid are not separate
        # semantic components. Constrain the geometry choice only when
        # the observed primitive and its intrinsic parts unambiguously agree.
        description=(item["label"]+" "+item["observed"]).lower()
        names=[(part["id"]+" "+part["label"]).lower() for part in item["modeling"]["parts"]]
        semantic=None
        if re.search(r"\b(cube|cuboid|rectangular prism)\b",description.replace("_"," ")) and all("face" in name or "cube" in name or "root" in name for name in names):
            semantic="Cube"
        elif re.search(r"\b(cylinder|cylindrical)\b",description.replace("_"," ")) and all(any(term in name for term in ("cylinder","cap","base","body","face","root")) for name in names):
            semantic="Cylinder"
        elif re.search(r"\b(sphere|spherical)\b",description.replace("_"," ")) and len(names)==1:
            semantic="Sphere"
        if semantic:
            schema["properties"]["shape"]["enum"]=[semantic]
    plan=structured_reply(
        "You are the local prototype modeling specialist. Choose the simplest editable geometry matching the supplied object interpretation. The target dimension supplied in context is authoritative even when the source is a flat illustration. For 2D choose circle, triangle or rectangle; for 3D choose Cube, Sphere, Cylinder, Capsule or floor. Prioritize the observed semantic silhouette and visible faces over an ambiguous family label. Use background for nonphysical backdrop, including a uniform background filling the entire frame. A backdrop is not a physical floor or object. For recognizable geometry with multiple major parts select compound; choose sculta for 3D geometry that needs procedural mesh refinement or bevels, and unsupported only when no available workflow fits. Depth ratio is estimated depth divided by width; do not claim exact dimensions. Explain the choice in a single short sentence, at most 120 characters. Incorporate any review feedback.",
        brief, json.dumps({"target_dimension": dimension, "object": item, "feedback": feedback}), schema, 700)
    # Normalize only case-equivalent shape names; semantic shape selection
    # remains a local model decision within the target dimension.
    allowed=schema["properties"]["shape"]["enum"]
    match=next((shape for shape in allowed if shape.lower()==str(plan.get("shape","")).lower()),None)
    if match: plan["shape"]=match
    return plan



def projected_surface_ratio(crop, observed):
    """Estimate a rectangular top's aspect ratio from a separated color region."""
    import numpy as np
    from PIL import Image
    pixels = np.asarray(Image.open(crop).convert("RGB"), dtype=float)
    color = np.array([int(observed["color"][i:i+2],16) for i in (1,3,5)])
    y,x = np.where(np.linalg.norm(pixels-color,axis=-1) < 25)
    if len(x) < 100:
        return None
    points = np.column_stack((x,y))
    corners = [points[np.argmin(x)],points[np.argmin(y)],points[np.argmax(x)],points[np.argmax(y)]]
    lengths = [np.linalg.norm(corners[i]-corners[(i+1)%4]) for i in range(4)]
    if min(lengths)<5 or max(lengths[0],lengths[2])/min(lengths[0],lengths[2])>1.4 or max(lengths[1],lengths[3])/min(lengths[1],lengths[3])>1.4:
        return None
    a,b = (lengths[0]+lengths[2])/2,(lengths[1]+lengths[3])/2
    return max(0.15,min(a,b)/max(a,b))


def compound_parts(brief, item, dimension, width, height, feedback, reference, crop):
    """Translate a local-model semantic assembly into the generic prefab builder."""
    vector = {"type": "array", "minItems": 3, "maxItems": 3,
              "items": {"type": "number", "minimum": 0, "maximum": 1}}
    size = {"type": "array", "minItems": 3, "maxItems": 3,
            "items": {"type": "number", "minimum": 0.015, "maximum": 2}}
    schema = object_schema({"parts": {"type": "array", "minItems": 2, "maxItems": 16,
        "items": object_schema({
            "name": {"type": "string", "enum": [part["id"] for part in item["modeling"]["parts"]]},
            "shape": {"type": "string", "enum": ["Circle","Triangle","Rectangle"] if dimension=="2d" else ["Cube","Sphere","Cylinder","Capsule"]},
            "center": vector, "size": size,
            "color": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"},
            "layer": {"type": "integer", "minimum": 0, "maximum": 20},
            "supports": {"type": "string", "enum": [""]+[part["id"] for part in item["modeling"]["parts"]]},
        })}})
    from jsonschema import validate
    plan = structured_reply(
        "Design a coherent editable compound prototype from the interpreted silhouette and parts. Return every interpreted semantic part exactly once using its original ID as name. Center x/y/z is normalized from 0 to 1, with x measured left to right, y measured top to bottom, and z measured front to back. Size x/y is a fraction of full object width/height. Size z is a fraction of width. For 3D construct coherent world-space geometry using semantic part relationships; legs should share height and meet the underside of the top, and depth can separate overlapping parts. Keep parts connected where the description says they connect. Use observed colors. For 2D use layer to control overlap. Set supports to the ID of the part directly above a supporting part, or empty. A supporting part must be below its target, occupy an overlapping footprint, and touch its underside. Use Cube for observed flat rectangular solids. Vertical supports must be tall in y and narrow in x and z. Estimate hidden depth for 3D. Revise from review feedback.",
        brief, json.dumps({"dimension": dimension, "object": item, "feedback": feedback}), schema, 1800)
    validate(plan, schema)
    observed = {part["id"]: part for part in item["modeling"]["parts"]}
    if len(plan["parts"]) != len(observed) or {part["name"] for part in plan["parts"]} != set(observed):
        raise ValueError("Compound plan must cover every observed semantic part exactly once.")
    parts = []
    # The observation establishes a support relation when a single flat
    # rectangular surface is described and visible parts meet its underside.
    # Resolve that unambiguous relation mechanically, keeping the model's
    # selected footprint and proportions.
    flat_surfaces = [key for key, value in observed.items()
        if "flat" in value["visible_detail"].lower() and "rectangular" in value["visible_detail"].lower()
        and "underside" not in value["visible_detail"].lower()]
    for part in plan["parts"]:
        x,y,z = part["center"]
        w,h,d = part["size"]
        if dimension == "2d":
            # Crop bounds use a top-left origin. Derive exact relative geometry
            # from observed landmarks rather than trusting model world coordinates.
            left, top, right, bottom = observed[part["name"]]["bounds"]
            cx0, cy0, cx1, cy1 = item["crop_pixels"]
            ox0, oy0, ox1, oy1 = item["bounds"]
            unit = 5 / reference["height"]
            part_x = cx0 + (left+right)/2000*(cx1-cx0)
            part_y = cy0 + (top+bottom)/2000*(cy1-cy0)
            object_x = (ox0+ox1)/2000*reference["width"]
            object_y = (oy0+oy1)/2000*reference["height"]
            x = (part_x-object_x)*unit/width
            y = (object_y-part_y)*unit/height
            w = (right-left)/1000*(cx1-cx0)*unit/width
            h = (bottom-top)/1000*(cy1-cy0)*unit/height
            parts.append({"name":part["name"],"shape":{"Circle":"Sphere","Triangle":"Triangle","Rectangle":"Cube"}[part["shape"]],
                "x":x*width,"y":y*height,"width":w*width,"height":h*height,"sort":part["layer"],"color":observed[part["name"]]["color"]})
        else:
            description = observed[part["name"]]["visible_detail"].lower()
            if "rectangular" in description:
                part["shape"] = "Cube"
            if "vertical" in description:
                # A vertical member has its longest axis along world Y.
                dimensions = sorted([w*width,h*height,d*width])
                w,h,d = dimensions[0]/width, dimensions[2]/height, dimensions[1]/width
                if "rectangular" in description and len(flat_surfaces)==1:
                    part_bounds=observed[part["name"]]["bounds"]
                    surface_bounds=observed[flat_surfaces[0]]["bounds"]
                    # Infer a conservative support cross-section from the
                    # projected width relative to the supporting surface.
                    ratio=(part_bounds[2]-part_bounds[0])/max(1,surface_bounds[2]-surface_bounds[0])
                    cross_section=max(.015,min(.18,ratio*.75))
                    w,d=min(w,cross_section),min(d,cross_section)
            if "underside" in description and not part["supports"]:
                if len(flat_surfaces) != 1:
                    raise ValueError(part["name"]+" must identify the part it supports.")
                part["supports"] = flat_surfaces[0]
            if part["name"] in flat_surfaces:
                dimensions = sorted([w*width,h*height,d*width])
                w,h,d = dimensions[2]/width, dimensions[0]/height, dimensions[1]/width
                ratio = projected_surface_ratio(crop, observed[part["name"]])
                if ratio is not None:
                    d = w*ratio
                h = min(h, 0.15*min(w,d)*width/height)
            parts.append({"name":part["name"],"shape":part["shape"],"position":[(x-.5)*width,(.5-y)*height,(z-.5)*width],
                "scale":[w*width,h*height/(2 if part["shape"] in ("Cylinder","Capsule") else 1),d*width],
                "rotation":[0,0,0],"color":part["color"]})
    if dimension == "3d":
        by_name = {part["name"]: part for part in parts}
        for entry in plan["parts"]:
            target = entry["supports"]
            if not target:
                continue
            a,b = by_name[entry["name"]],by_name[target]
            if a is b:
                raise ValueError("A part cannot support itself.")
            def extent(part, axis):
                return part["scale"][axis]*(2 if axis==1 and part["shape"] in ("Cylinder","Capsule") else 1)
            description = observed[entry["name"]]["visible_detail"].lower()
            if "vertical" in description:
                a["scale"][1] = min(a["scale"][1], max(0.02,height-extent(b,1))/(2 if a["shape"] in ("Cylinder","Capsule") else 1))
            for axis in (0,2):
                # Keep the support inside the load-bearing surface footprint.
                limit = max(0,(extent(b,axis)-extent(a,axis))/2)
                negative,positive = ("left","right") if axis==0 else ("front","back")
                side = -1 if negative in description and positive not in description else 1 if positive in description and negative not in description else 0
                if side:
                    a["position"][axis] = b["position"][axis]+side*limit*0.88
                else:
                    a["position"][axis] = b["position"][axis]+max(-limit,min(limit,a["position"][axis]-b["position"][axis]))
            # A contact constraint mechanically resolves the vertical seam
            # using the local model's selected dimensions and support relation.
            a["position"][1] = b["position"][1]-(extent(a,1)+extent(b,1))/2
        supporting = [entry for entry in plan["parts"] if entry["supports"]]
        for index, entry in enumerate(supporting):
            a=by_name[entry["name"]]
            for other in supporting[index+1:]:
                if other["supports"] != entry["supports"]:
                    continue
                b=by_name[other["name"]]
                if all(abs(a["position"][axis]-b["position"][axis]) < (a["scale"][axis]+b["scale"][axis])/2-0.005 for axis in (0,2)):
                    raise ValueError("Distinct support footprints overlap; choose separated lateral and depth positions.")
    return parts, plan

def review_asset(crop, previews, item, plan):
    from PIL import Image
    images = [image_bytes(Image.open(p)) for p in [crop, *previews]]
    envelope = ollama("chat", {"model": MODEL, "stream": False, "keep_alive": "5m", "think": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 12288, "num_predict": 700}, "format": REVIEW,
        "messages": [{"role": "user", "images": images, "content": "First image is the reference crop including surrounding context. Remaining images show the actual editable Unity prototype from different views. Compare only the named object. Allow simple primitive geometry, estimated hidden depth and lighting differences. Check recognizable silhouette, approximate relative proportions and dominant palette. Give a short explanation in one or two sentences. Reject material mismatches and missing major features. Object: " + item["label"] + ". Model plan: " + json.dumps(plan)}]})
    record_usage("reference asset visual review", envelope)
    return json.loads(envelope["message"]["content"])


def run_reference_modeling(project, brief):
    if not REQUEST.search(brief):
        return None
    evidence = new_evidence()
    start = time.monotonic()
    result = {"brief": brief, "route": "reference_modeling", "verified": False, "stage": "input", "evidence": str(evidence), "assets": []}
    previous, tokens, calls = enter_child_budget({"MODUFORGE_USAGE_JSONL": str(evidence/"usage.jsonl"),
        "MODUFORGE_TOOL_LEDGER": str(evidence/"tools.jsonl"), "MODUFORGE_WORKFLOW_DEADLINE": str(start+900),
        "MODUFORGE_WORKFLOW_TOKENS": "45000", "MODUFORGE_WORKFLOW_TOOLS": "100"})
    try:
        if DEPENDENCY_ERROR:
            raise ValueError("Reference modeling requires Pillow, NumPy and jsonschema: "+DEPENDENCY_ERROR)
        if not (SPEC.search(brief) and DEST.search(brief)):
            raise ValueError('Supply a scene-spec.json path and a fresh Assets/output folder.')
        match = SPEC.search(brief)
        spec_path = Path(match[1] or match[2]).resolve()
        destination = DEST.search(brief, SPEC.search(brief).end())
        if not destination:
            raise ValueError("Supply an Assets output folder after the reference specification.")
        dest = destination[1]
        if (project/dest).exists():
            raise ValueError("Choose a fresh asset output folder.")
        spec_bytes = spec_path.read_bytes()
        spec = json.loads(spec_bytes)
        result.update(project=str(project), specification=str(spec_path),
                      specification_sha256=hashlib.sha256(spec_bytes).hexdigest())
        reference = spec["reference"]
        original = spec_path.parent/reference.get("original_file","reference.png")
        if original.parent.resolve() != spec_path.parent or hashlib.sha256(original.read_bytes()).hexdigest() != reference["sha256"]:
            raise ValueError("Reference bytes do not match the interpreted source identity.")
        canonical = {key: spec[key] for key in SCENE_SCHEMA["properties"]}
        fields = SCENE_SCHEMA["properties"]["objects"]["items"]["properties"]
        canonical["objects"] = [{key: item[key] for key in fields} for item in spec["objects"]]
        validate_scene(canonical)
        dimension = spec["dimension"]
        target = re.search(r"\bas (?:an? )?(2d|3d) prototype\b", brief, re.I)
        if target:
            dimension = target[1].lower()
        result["source_dimension"], result["target_dimension"] = spec["dimension"], dimension
        if dimension not in ("2d", "3d"):
            raise ValueError("Resolve the reference dimension before modeling.")
        palette = {m["id"]: m["color"] for m in spec["materials"]}
        # Validate all inputs before authoring any assets.
        for item in spec["objects"]:
            parts = dict(item["modeling"])
            part_fields = PART_SCHEMA["properties"]["parts"]["items"]["properties"]
            parts["parts"] = [{key: part[key] for key in part_fields} for part in parts["parts"]]
            validate_parts(parts)
            crop = spec_path.parent / item["crop"]
            if crop.parent.resolve() != spec_path.parent or not crop.is_file():
                raise ValueError("Missing or invalid reference crop.")
        for item in spec["objects"]:
            result["stage"] = item["id"]
            feedback = ""
            # The interpreted full-frame backdrop is an environment
            # observation, not a physical object. Preserve the semantic
            # classification even if the geometry planner suggests a plane.
            observed_text=item["observed"].lower()
            backdrop_description=" ".join((item["label"], item["id"], observed_text)).lower()
            if item["layer"]=="background" and item["bounds"]==[0,0,1000,1000] and "background" in backdrop_description and any(word in observed_text for word in ("solid","uniform","fills","entire frame","flat surface","no depth cues")):
                result["assets"].append({"id":item["id"],"status":"background","reason":"Interpreted nonphysical full-frame backdrop."})
                continue
            for attempt in range(3):
                switch_model("qwen3:latest")
                try:
                    plan = select_plan(brief, item, dimension, feedback)
                except (ValueError, TypeError) as error:
                    feedback = "Return complete schema-valid compact JSON. Prior model response was invalid: "+str(error)[:160]
                    atomic_json(evidence/f'{item["id"]}-{attempt}-plan-rejection.json',{"reason":feedback})
                    continue
                atomic_json(evidence/f'{item["id"]}-{attempt}-plan.json', plan)
                from jsonschema import validate
                validate(plan, PLAN)
                shape = plan["shape"]
                if shape in ("background", "rectangle") and item["layer"] == "background" and item["bounds"] == [0, 0, 1000, 1000]:
                    result["assets"].append({"id": item["id"], "status": "background", "reason": plan["reason"]})
                    break
                width, height = [v*5 for v in item["world_geometry"]["image_plane_proxy"]["size"]]
                color = palette[item["material_ids"][0]]
                folder = f'{dest}/{item["id"]}-{attempt+1}'
                path = f'{folder}/{item["id"]}.prefab'
                if dimension == "3d" and (shape == "sculta" or re.search(r"\busing sculta\b", brief, re.I)):
                    from unity_sculta_workflow import run_sculta_workflow
                    # The existing specialist owns the parametric plan and mesh
                    # generation. Only observed semantic evidence and estimates
                    # are forwarded; no authored task implementation is supplied.
                    run_editor_eval(project, "var parent = \"Assets\"; foreach (var segment in "+
                        json.dumps(folder[len("Assets/"):])+".Split('/')) { var next = parent + \"/\" + segment; if (!UnityEditor.AssetDatabase.IsValidFolder(next)) UnityEditor.AssetDatabase.CreateFolder(parent, segment); parent = next; } return true;", timeout=30)
                    depth = width*max(0.15,plan["depth_ratio"])
                    semantic = item["modeling"]
                    features = []
                    for part in semantic["parts"]:
                        detail = part["visible_detail"]
                        # Map a triangular roof observation to the existing
                        # parametric 3D vocabulary, as for any reference building.
                        if "roof" in part["label"].lower() and re.search(r"triang", detail, re.I):
                            detail += " Use a front-facing gabled roof; the triangular profile is on the entrance elevation, and the viewed-from-above roof is rectangular."
                        features.append(f"{part['label']}: {detail} Observed color {part['color']}.")
                    subbrief = (f"Create a connected Sculta prototype prop model for {item['label']} in {path}. Use URP Lit surfaces. "
                        f"Estimated prototype dimensions {width:.3f} x {depth:.3f} x {height:.3f} m; hidden dimensions are estimates. "
                        f"Reference silhouette: {semantic['silhouette']}. Parts: "+" ".join(features)+". Corrective feedback: "+feedback[:500])
                    subresult = run_sculta_workflow(subbrief)
                    atomic_json(evidence/f'{item["id"]}-{attempt}-sculta.json', subresult)
                    if not subresult or not subresult.get("verified"):
                        feedback = "Sculta specialist failed: "+str((subresult or {}).get("reason","no route"))
                        continue
                    previews = [evidence/f'{item["id"]}-{attempt}-{v}.png' for v in range(3)]
                    render(project,path,previews)
                    switch_model(MODEL)
                    verdict = review_asset(spec_path.parent/item["crop"],previews,item,plan)
                    validate(verdict, REVIEW)
                    atomic_json(evidence/f'{item["id"]}-{attempt}-review.json', verdict)
                    if all(verdict.get(k) is True for k in ("silhouette","proportions","palette")):
                        result["assets"].append({"id":item["id"],"prefab":path,"source":"sculta","geometry":subresult["unity"],
                            "review":verdict,"specialist_evidence":subresult["evidence"],"scale_assumption":"Five prototype units per image height; depth estimated from one view."})
                        break
                    feedback=verdict["reason"]
                    continue
                elif shape == "compound":
                    try:
                        parts, compound = compound_parts(brief, item, dimension, width, height, feedback, spec["reference"], spec_path.parent/item["crop"])
                    except (ValueError, ValidationError) as error:
                        feedback = str(error)
                        atomic_json(evidence/f'{item["id"]}-{attempt}-geometry-rejection.json', {"reason": feedback})
                        continue
                    atomic_json(evidence/f'{item["id"]}-{attempt}-compound.json', {"model": compound, "resolved_parts": parts})
                    script = "unity_grid_sprite.cs" if dimension == "2d" else "unity_object_prototype.cs"
                elif dimension == "2d" and shape in ("circle", "triangle", "rectangle"):
                    parts = [{"name": "Surface", "shape": {"circle": "Sphere", "triangle": "Triangle", "rectangle": "Cube"}[shape],
                        "x": 0, "y": 0, "width": width, "height": height, "sort": 0, "color": color}]
                    script = "unity_grid_sprite.cs"
                elif dimension == "3d" and shape in ("Cube", "Sphere", "Cylinder", "Capsule", "floor"):
                    depth = width*max(0.05, plan["depth_ratio"])
                    if shape == "floor":
                        depth, height, shape = max(height, depth), 0.1, "Cube"
                    if shape == "Sphere":
                        width = height = depth = (width+height)/2
                    parts = [{"name": "Surface", "shape": shape, "position": [0,0,0], "rotation": [0,0,0],
                        "scale": [width, height/2 if shape in ("Cylinder","Capsule") else height, depth], "color": color}]
                    script = "unity_object_prototype.cs"
                else:
                    feedback = "Choose only a shape allowed for the reference dimension. Use background for an identified full-frame nonphysical backdrop. Compound objects require a different modeling capability."
                    continue
                receipt = None
                source = "new"
                if attempt == 0 and shape != "compound":
                    record_tool("reference.prefab.discovery")
                    candidates = subprocess.run(
                        ["rg", "--files", "Assets", "-g", item["id"]+".prefab"],
                        cwd=project, capture_output=True, text=True, timeout=10)
                    for candidate in sorted(candidates.stdout.splitlines())[:4]:
                        header = "".join(f"var {key} = {json.dumps(value)};\n" for key, value in
                            {"objectName": item["id"], "prefabPath": candidate, "partsJson": json.dumps(parts)}.items())
                        try:
                            candidate_receipt = run_editor_eval(project, header+"var build = false;\n"+
                                (ROOT/"tools"/script).read_text(), timeout=30)
                            if dimension == "3d" and shape != "compound":
                                expected = [parts[0]["scale"][0], height, parts[0]["scale"][2]]
                                if any(abs(a-b) > 0.025 for a,b in zip(candidate_receipt["dimensions"], expected)):
                                    continue
                            if candidate_receipt["partCount"] != len(parts):
                                continue
                            receipt, path, source = candidate_receipt, candidate, "reused"
                            break
                        except (ValueError, KeyError, OSError):
                            continue
                if receipt is None:
                    receipt = build_prefab(project, path, item["id"], parts, script)
                previews = [evidence/f'{item["id"]}-{attempt}-{v}.png' for v in range(1 if dimension=="2d" else 3)]
                render(project, path, previews)
                switch_model(MODEL)
                verdict = review_asset(spec_path.parent/item["crop"], previews, item, plan)
                validate(verdict, REVIEW)
                atomic_json(evidence/f'{item["id"]}-{attempt}-review.json', verdict)
                if all(verdict.get(k) is True for k in ("silhouette","proportions","palette")):
                    result["assets"].append({"id": item["id"], "prefab": path, "source": source, "geometry": receipt, "review": verdict,
                        "scale_assumption": "Five prototype units per image height; depth estimated from one view."})
                    break
                feedback = verdict["reason"]
            else:
                raise ValueError("Visual acceptance failed for "+item["id"]+": "+feedback)
        result.update(verified=True, stage="complete")
    except (ValueError, KeyError, TypeError, OSError, ValidationError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    finally:
        try:
            with restore_scope():
                switch_model("qwen3:latest")
        except (ValueError, OSError) as error:
            result.update(verified=False, reason=str(error))
        result["elapsed_seconds"] = round(time.monotonic()-start,3)
        result["observed_tokens"], result["observed_tool_calls"] = child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json", result)
        for key,value in previous.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
    return result
