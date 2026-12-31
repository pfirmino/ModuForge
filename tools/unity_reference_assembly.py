"""Read-only dependency admission for reference-driven scene assembly."""
import hashlib
import json
from pathlib import Path

from unity_reference_modeling import SPEC


def validate_modeling_handoff(project, specification_path, receipt_path):
    """Resolve only a successful modeling receipt for this reference and project."""
    project = Path(project).resolve()
    specification_path = Path(specification_path).resolve()
    receipt_path = Path(receipt_path).resolve()
    if not all((project / folder).is_dir() for folder in ("Assets", "Packages", "ProjectSettings")):
        raise ValueError("The designated Unity project is invalid.")
    spec_bytes = specification_path.read_bytes()
    specification = json.loads(spec_bytes)
    receipt = json.loads(receipt_path.read_text())
    if receipt.get("route") != "reference_modeling" or receipt.get("verified") is not True:
        raise ValueError("Scene assembly requires a successful reference-modeling receipt.")
    if receipt.get("project") and Path(receipt["project"]).resolve() != project:
        raise ValueError("The modeling receipt belongs to a different Unity project.")
    identity = receipt.get("specification_sha256")
    if identity:
        if identity != hashlib.sha256(spec_bytes).hexdigest():
            raise ValueError("The scene specification has changed since modeling.")
    else:
        # Historical accepted M8.3 receipts recorded the exact admitted brief.
        match = SPEC.search(receipt.get("brief", ""))
        if not match or Path(match[1] or match[2]).resolve() != specification_path:
            raise ValueError("The modeling receipt does not identify this scene specification.")
    source = specification["reference"]
    original = specification_path.parent / source.get("original_file", "reference.png")
    if original.parent.resolve() != specification_path.parent or hashlib.sha256(original.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError("The reference image identity does not match the specification.")
    objects = specification["objects"]
    assets = receipt["assets"]
    by_id = {asset["id"]: asset for asset in assets}
    if len(by_id) != len(assets) or set(by_id) != {item["id"] for item in objects}:
        raise ValueError("Each reference object must have exactly one accepted modeling record.")
    dimension = receipt.get("target_dimension", specification["dimension"])
    if dimension not in ("2d", "3d"):
        raise ValueError("The assembly target dimension must be resolved.")
    dependencies = []
    for item in objects:
        asset = by_id[item["id"]]
        if asset.get("status") == "background":
            if item["layer"] != "background" or item["bounds"] != [0, 0, 1000, 1000]:
                raise ValueError("A physical reference object cannot be omitted as a backdrop.")
            dependencies.append({"id": item["id"], "kind": "backdrop"})
            continue
        if not all(asset.get("review", {}).get(key) is True for key in ("silhouette", "proportions", "palette")):
            raise ValueError("Asset visual acceptance is missing: " + item["id"])
        prefab = asset.get("prefab", "")
        path = (project / prefab).resolve()
        if not prefab.startswith("Assets/") or not path.is_relative_to(project / "Assets") or path.suffix != ".prefab" or not path.is_file():
            raise ValueError("The verified prefab is missing or outside the project: " + prefab)
        dependencies.append({"id": item["id"], "kind": "prefab", "path": prefab,
                             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return {"verified": True, "dimension": dimension, "reference_sha256": source["sha256"],
            "specification_sha256": hashlib.sha256(spec_bytes).hexdigest(),
            "dependencies": dependencies, "requires_live_prefab_revalidation": True}


def plan_2d_scene(specification, handoff):
    """Translate normalized image geometry into a five-unit orthographic canvas."""
    if handoff["dimension"] != "2d":
        raise ValueError("This assembly operation requires a 2D handoff.")
    reference = specification["reference"]
    aspect = reference["width"] / reference["height"]
    dependencies = {item["id"]: item for item in handoff["dependencies"]}
    materials = {item["id"]: item["color"] for item in specification["materials"]}
    objects = []
    background = None
    for item in specification["objects"]:
        asset = dependencies[item["id"]]
        if asset["kind"] == "backdrop":
            background = materials[item["material_ids"][0]]
            continue
        left, top, right, bottom = item["bounds"]
        objects.append({"id": item["id"], "path": asset["path"],
                        "center": [((left+right)/2000-.5)*5*aspect, (.5-(top+bottom)/2000)*5],
                        "size": [(right-left)/1000*5*aspect,(bottom-top)/1000*5],
                        "layer": {"background":0,"midground":100,"foreground":200}.get(item["layer"],100)})
    return {"dimension":"2d","width":reference["width"],"height":reference["height"],
            "orthographic_size":2.5,"background":background,"objects":objects}



def plan_3d_scene(specification, handoff, brief, image_path):
    """Choose a bounded camera estimate and retain observed image-space targets."""
    from unity_request_route import structured_reply, object_schema
    from jsonschema import validate
    number = lambda low, high: {"type":"number","minimum":low,"maximum":high}
    schema = object_schema({
        "elevation":number(10,65),"fov":number(25,70),"yaw":number(-45,45),
        "light_yaw":number(-180,180),"light_elevation":number(25,85),
        "reason":{"type":"string"}})
    estimate = structured_reply(
        "Choose a prototype camera and light estimate for the given single-view 3D scene. Elevation is degrees downward from horizontal; yaw is camera azimuth around the upright axis. FOV is vertical. Use observable perspective and floor cues. Exact depth and camera are uncalibrated.",
        brief, json.dumps({key:specification[key] for key in ("projection","viewpoint","camera_evidence","lighting")}),schema,500)
    validate(estimate,schema)
    estimate["model_fov"]=estimate["fov"]
    if "no extreme" in specification["camera_evidence"].lower():
        estimate["fov"]=min(55,estimate["fov"])
    reference=specification["reference"]
    assets={item["id"]:item for item in handoff["dependencies"]}
    materials={item["id"]:item["color"] for item in specification["materials"]}
    objects=[]
    background=None
    for item in specification["objects"]:
        asset=assets[item["id"]]
        if asset["kind"]=="backdrop":
            background=materials[item["material_ids"][0]]
            continue
        l,t,r,b=item["bounds"]
        objects.append({"id":item["id"],"path":asset["path"],"bounds":[l/1000,1-b/1000,r/1000,1-t/1000],
                        "center":[((l+r)/2000-.5)*5*reference["width"]/reference["height"],(.5-(t+b)/2000)*5],
                        "size":[(r-l)/1000*5*reference["width"]/reference["height"],(b-t)/1000*5],
                        "support":item["family"] in ("platform","plane") and "surface" in item["observed"].lower()})
    from PIL import Image
    import numpy as np
    pixels=np.asarray(Image.open(image_path).convert("RGB"),dtype=float)
    by_id={item["id"]:item for item in specification["objects"]}
    for item in objects:
        if not item["support"]:
            continue
        observed=by_id[item["id"]]
        color=materials[observed["material_ids"][0]]
        rgb=np.array([int(color[i:i+2],16) for i in (1,3,5)])
        mask=np.linalg.norm(pixels-rgb,axis=2)<35
        left,top,right,bottom=observed["bounds"]
        row=min(reference["height"]-1,int(top/1000*reference["height"])+3)
        xs=np.where(mask[row])[0]
        if len(xs)>reference["width"]*.1:
            item["far_edge"]=[float(xs.min()/reference["width"]),float((xs.max()+1)/reference["width"]),float(1-top/1000)]
            if specification["viewpoint"]=="front" and abs(sum(item["far_edge"][:2])-1)<.05:
                estimate["yaw"]=0
                estimate["alignment"]="Symmetric observed horizontal support edge in front view."
    return {"dimension":"3d","width":reference["width"],"height":reference["height"],
            "background":background,"objects":objects,"camera":estimate,
            "assumption":"Single-view estimated depth and camera, image-space bounds are observations."}

def run_reference_assembly(project, brief):
    import re
    import os
    import time
    from unity_command_error import run_editor_eval
    from unity_workflow_state import new_evidence, atomic_json, enter_child_budget, child_budget_usage, restore_scope
    from unity_reference_image import vision, switch_model, MODEL
    from unity_request_route import object_schema
    from PIL import Image
    from jsonschema import ValidationError
    if not re.search(r"\bassemble (?:the )?reference scene\b", brief, re.I):
        return None
    evidence = new_evidence()
    started=time.monotonic()
    previous,tokens,calls=enter_child_budget({"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),
        "MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),"MODUFORGE_WORKFLOW_DEADLINE":str(started+600),
        "MODUFORGE_WORKFLOW_TOKENS":"30000","MODUFORGE_WORKFLOW_TOOLS":"60"})
    result = {"route":"reference_assembly","verified":False,"stage":"input","evidence":str(evidence),"brief":brief,"project":str(project)}
    try:
        spec_match = SPEC.search(brief)
        receipt_match = re.search(r"(/[^\s\"']+/result\.json)",brief)
        scene_match = re.search(r"(Assets/Scenes/[\w/-]+\.unity)",brief)
        if not all((spec_match,receipt_match,scene_match)):
            raise ValueError("Provide the scene specification, modeling result.json and a new Assets/Scenes path.")
        spec_path = Path(spec_match[1] or spec_match[2])
        scene_path = scene_match[1]
        handoff = validate_modeling_handoff(project,spec_path,receipt_match[1])
        spec = json.loads(spec_path.read_text())
        if handoff["dimension"]=="3d": switch_model("qwen3:latest")
        plan = plan_2d_scene(spec,handoff) if handoff["dimension"]=="2d" else plan_3d_scene(spec,handoff,brief,spec_path.parent/"reference.png")
        atomic_json(evidence/"plan.json",plan)
        with Image.open(spec_path.parent/"reference.png") as source:
            background = plan["background"] or "#%02x%02x%02x" % source.convert("RGB").getpixel((0,0))
        result["stage"]="assembly"
        render_path = evidence/"scene.png"
        values = {"planJson":json.dumps(plan),"scenePath":scene_path,"renderPath":str(render_path),"backgroundColor":background}
        header = "".join(f"var {key} = {json.dumps(value)};\n" for key,value in values.items())
        result["editor"] = run_editor_eval(project,header+Path(__file__).with_name("unity_reference_scene_"+plan["dimension"]+".cs").read_text(),timeout=60)
        result["stage"]="visual_review"
        with Image.open(spec_path.parent/"reference.png") as reference, Image.open(render_path) as rendered:
            comparison = Image.new("RGB",(reference.width*2,reference.height))
            comparison.paste(reference,(0,0)); comparison.paste(rendered,(reference.width,0))
        import numpy as np
        reference_pixels = np.asarray(comparison.crop((0,0,reference.width,reference.height)),dtype=float)
        actual_pixels = np.asarray(comparison.crop((reference.width,0,reference.width*2,reference.height)),dtype=float)
        difference = np.linalg.norm(reference_pixels-actual_pixels,axis=2)
        metrics = {"mean_rgb_error":float(np.abs(reference_pixels-actual_pixels).mean()),
                   "fraction_within_rgb_distance_45":float((difference<45).mean())}
        # Include each significant object so a large uniform background cannot
        # hide a missing landmark in the global pixel score.
        landmarks = {}
        for item in plan["objects"]:
            x,y = item["center"]
            w,h = item["size"]
            cx = int((x/(5*plan["width"]/plan["height"])+.5)*plan["width"])
            cy = int((.5-y/5)*plan["height"])
            radius_x = max(1,int(w*plan["height"]/20))
            radius_y = max(1,int(h*plan["height"]/20))
            region = difference[max(0,cy-radius_y):cy+radius_y,max(0,cx-radius_x):cx+radius_x]
            landmarks[item["id"]] = float((region<65).mean())
        metrics["landmark_color_match"] = landmarks
        if plan["dimension"]=="3d":
            projected=result["editor"].get("projected",{})
            def iou(a,b):
                intersection=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
                union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
                return intersection/max(union,1e-9)
            scores={item["id"]:iou(item["bounds"],projected[item["id"]]) for item in plan["objects"]}
            metrics["projected_iou"]=scores
            metrics["passed"]=all(value>=.45 for value in scores.values()) and metrics["fraction_within_rgb_distance_45"]>=.65
        else:
            metrics["passed"] = metrics["fraction_within_rgb_distance_45"] >= .85 and all(value >= .65 for value in landmarks.values())
        result["metrics"] = metrics
        switch_model(MODEL)
        verdict = vision(comparison,"Compare left reference and right actual Unity scene. Check geometry, placement, palette and framing. Return honest verdict.",object_schema({"matches":{"type":"boolean"},"reason":{"type":"string"}}))
        result["review"]=verdict
        result["verified"]=result["editor"].get("verified") is True and verdict.get("matches") is True and metrics["passed"]
        result["stage"]="complete" if result["verified"] else "visual_review"
    except (ValueError,KeyError,OSError,TypeError,ValidationError) as error:
        result["reason"]=str(error)
    finally:
        try:
            with restore_scope():
                switch_model("qwen3:latest")
        except (ValueError,OSError) as error:
            result.update(verified=False,reason=str(error))
        result["elapsed_seconds"]=round(time.monotonic()-started,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json",result)
        for key,value in previous.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
    return result
