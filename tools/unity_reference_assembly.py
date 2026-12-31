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
        "elevation":number(0,90),"fov":number(25,70),"yaw":number(-360,360),
        "light_yaw":number(-360,360),"light_elevation":number(0,90),
        "reason":{"type":"string"}})
    estimate = structured_reply(
        "Choose a prototype camera and light estimate for the given single-view 3D scene. Elevation is degrees downward from horizontal; yaw is camera azimuth around the upright axis. FOV is vertical. Use observable perspective and floor cues. Exact depth and camera are uncalibrated.",
        brief, json.dumps({key:specification[key] for key in ("projection","viewpoint","camera_evidence","lighting")}),schema,500,timeout=150)
    validate(estimate,schema)
    estimate["light_yaw"]=(estimate["light_yaw"]+180)%360-180
    estimate["model_elevation"]=estimate["elevation"]
    estimate["elevation"]=max(15,min(65,estimate["elevation"]))
    estimate["model_yaw"]=estimate["yaw"]
    estimate["yaw"]=(estimate["yaw"]+180)%360-180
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
    if background:
        corners=np.array([pixels[0,0],pixels[0,-1],pixels[-1,0],pixels[-1,-1]])
        if np.max(np.linalg.norm(corners-np.median(corners,axis=0),axis=1))<35:
            background="#%02x%02x%02x"%tuple(np.median(corners,axis=0).astype(int))
    lighting_text=specification["lighting"]["description"].lower()
    direction=specification["lighting"]["direction"]
    # Normalize a front/top fill direction relative to the camera, rather
    # than accepting a back-facing directional light for uniformly lit faces.
    if direction in ("front","top") or "uniform" in lighting_text:
        estimate["light_yaw"]=estimate["yaw"]
        estimate["light_elevation"]=max(35,min(65,estimate["light_elevation"]))
    by_id={item["id"]:item for item in specification["objects"]}
    # A single compound object can have a truncated initial object box
    # while its semantic colors extend outside the crop. Refine only
    # a uniquely identified foreground with a separated palette.
    if len(objects)==1 and not objects[0]["support"]:
        observed=by_id[objects[0]["id"]]
        parts=observed["modeling"]["parts"]
        if len(parts)>1:
            colors=[part.get("pixel_evidence",{}).get("sampled_color",part["color"]) for part in parts]
            masks=[]
            for color in colors:
                rgb=np.array([int(color[i:i+2],16) for i in (1,3,5)])
                if np.linalg.norm(rgb-pixels[0,0])>75:
                    masks.append(np.linalg.norm(pixels-rgb,axis=2)<60)
            if masks:
                yy,xx=np.where(np.logical_or.reduce(masks))
                if len(xx)>100:
                    refined=[float(xx.min()/reference["width"]),float(1-(yy.max()+1)/reference["height"]),
                             float((xx.max()+1)/reference["width"]),float(1-yy.min()/reference["height"])]
                    item=objects[0]
                    item["original_bounds"]=item["bounds"]
                    item["bounds"]=refined
                    l,b,r,t=refined
                    item["center"]=[((l+r)/2-.5)*5*reference["width"]/reference["height"],((b+t)/2-.5)*5]
                    item["size"]=[(r-l)*5*reference["width"]/reference["height"],(t-b)*5]
            if specification["viewpoint"]=="isometric":
                surfaces=[part for part in parts if "flat" in part["visible_detail"].lower() and "rectangular" in part["visible_detail"].lower()]
                if len(surfaces)==1:
                    part=surfaces[0]
                    color=part.get("pixel_evidence",{}).get("sampled_color",part["color"])
                    rgb=np.array([int(color[i:i+2],16) for i in (1,3,5)])
                    yy,xx=np.where(np.linalg.norm(pixels-rgb,axis=2)<25)
                    if len(xx)>100:
                        pts=np.column_stack((xx,yy))
                        corners=[pts[np.argmin(xx)],pts[np.argmin(yy)],pts[np.argmax(xx)],pts[np.argmax(yy)]]
                        edges=[corners[(i+1)%4]-corners[i] for i in range(4)]
                        long=max(edges,key=lambda edge:np.linalg.norm(edge))
                        if abs(long[0])>10:
                            slope=float(long[1]/long[0])
                            angle=max(20,min(60,abs(estimate["yaw"])))
                            estimate["yaw"]=-angle if slope>0 else angle
                            estimate["elevation"]=float(np.degrees(np.arcsin(min(.85,abs(slope)))))
                            estimate["alignment"]="Measured orientation of the visible long edge of the rectangular surface."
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
            "orthographic":specification["viewpoint"]=="isometric",
            "shadow_receiver":not any(item["support"] for item in objects) and "shadow" in (specification["camera_evidence"]+" "+specification["lighting"]["description"]).lower(),
            "background":background,"objects":objects,"camera":estimate,
            "cast_shadows":"no shadow" not in lighting_text,
            "assumption":"Single-view estimated depth and camera, image-space bounds are observations."}


def apply_scene_estimates(plan, estimates):
    """Apply bounded user-supplied starting estimates without changing reference targets."""
    from copy import deepcopy
    from jsonschema import validate
    from unity_request_route import object_schema
    number=lambda low,high: {"type":"number","minimum":low,"maximum":high}
    result=deepcopy(plan)
    schema={"type":"object","additionalProperties":False,"properties":{
        "orthographic_size":number(.5,10),
        "camera":{"type":"object","additionalProperties":False,"properties":{
            "elevation":number(10,65),"yaw":number(-180,180),"fov":number(25,70)}},
        "lighting":{"type":"object","additionalProperties":False,"properties":{
            "intensity":number(.05,2),"light_yaw":number(-180,180),"light_elevation":number(0,90)}},
        "placement":{"type":"object","additionalProperties":{"type":"array","minItems":2,"maxItems":2,"items":number(-.4,.4)}},
        "surface":{"type":"object","additionalProperties":{"type":"string","pattern":"^#[0-9A-Fa-f]{6}$"}}}}
    validate(estimates,schema)
    if "orthographic_size" in estimates:
        if result["dimension"]!="2d" and not result.get("orthographic"):
            raise ValueError("Orthographic size requires an orthographic scene.")
        result["orthographic_size"]=estimates["orthographic_size"]
    if "camera" in estimates or "lighting" in estimates:
        if result["dimension"]!="3d":
            raise ValueError("3D camera and lighting estimates require a 3D scene.")
        result["camera"].update(estimates.get("camera",{}))
        result["camera"].update(estimates.get("lighting",{}))
    offsets=estimates.get("placement",{})
    if set(offsets)-{item["id"] for item in result["objects"]}:
        raise ValueError("Unknown placement estimate object.")
    result["placement_offsets"]=offsets
    surfaces=estimates.get("surface",{})
    if set(surfaces)-{item["id"] for item in result["objects"]}:
        raise ValueError("Unknown surface estimate object.")
    if surfaces and result["dimension"]!="3d":
        raise ValueError("Surface material estimates require a 3D scene.")
    result["surface_overrides"]=surfaces
    return result


def correct_scene_plan(plan, baseline, specialist, review, metrics, brief):
    """Use a specialist decision and observed reference targets for a bounded revision."""
    from copy import deepcopy
    from unity_request_route import structured_reply, object_schema
    from jsonschema import validate
    result=deepcopy(plan)
    if specialist=="placement":
        # The original observed bounds remain authoritative; reset offsets.
        result["placement_offsets"]={}
        return result
    if specialist=="material" and plan.get("surface_overrides"):
        result["surface_overrides"]={}
        return result
    if specialist=="camera" and plan["dimension"]=="2d":
        result["orthographic_size"]=baseline["orthographic_size"]
        return result
    if plan["dimension"]!="3d":
        raise ValueError("Lighting correction requires 3D geometry.")
    number=lambda low,high: {"type":"number","minimum":low,"maximum":high}
    if specialist=="camera":
        schema=object_schema({"elevation":number(10,65),"yaw":number(-360,360),"fov":number(25,70)})
        guidance="Estimate corrected camera elevation, yaw and vertical field of view from the reference and visual discrepancy."
    elif specialist=="light":
        schema=object_schema({"intensity":number(.05,2),"light_yaw":number(-360,360),"light_elevation":number(0,90)})
        guidance="Estimate corrected directional light intensity, yaw and elevation. Restore natural visible surface colors and reference lighting."
    else:
        raise ValueError("Unsupported scene correction specialist.")
    # A supplied starting estimate may be replaced with the independently
    # inferred reference plan; for other discrepancies request a new estimate.
    fields=schema["properties"]
    original={key:baseline["camera"].get(key, .85 if baseline.get("orthographic") else 1.15) for key in fields}
    current={key:plan["camera"].get(key, .85 if plan.get("orthographic") else 1.15) for key in fields}
    if current!=original:
        update=original
    else:
        update=structured_reply(guidance,brief,json.dumps({"camera":current,"review":review,"metrics":metrics}),schema,400)
    validate(update,schema)
    if specialist=="light" and current==original:
        import numpy as np
        ratios=list(metrics.get("landmark_luminance_ratio",{}).values())
        if ratios:
            median=float(np.median(ratios))
            if median<.8 or median>1.4:
                update["intensity"]=max(.05,min(2,current["intensity"]/max(.2,median)))
                if median<.8:
                    update["light_yaw"]=plan["camera"]["yaw"]
                    update["light_elevation"]=max(35,min(65,update["light_elevation"]))
    for key in ("yaw","light_yaw"):
        if key in update: update[key]=(update[key]+180)%360-180
    result["camera"].update(update)
    return result

def run_reference_assembly(project, brief, correction_depth=0, plan_override=None):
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
        if plan_override is not None:
            plan=plan_override
            if plan["dimension"]!=handoff["dimension"] or {item["path"] for item in plan["objects"]}!={item["path"] for item in handoff["dependencies"] if item["kind"]=="prefab"}:
                raise ValueError("A revised plan must retain the verified dependency handoff.")
        else:
            if handoff["dimension"]=="3d": switch_model("qwen3:latest")
            plan = plan_2d_scene(spec,handoff) if handoff["dimension"]=="2d" else plan_3d_scene(spec,handoff,brief,spec_path.parent/"reference.png")
        baseline=plan
        start_match=re.search(r"initial estimates (?:from )?(/[\w./-]+/initial-estimates\.json)",brief,re.I)
        if plan_override is not None:
            plan=plan_override
        elif start_match:
            plan=apply_scene_estimates(baseline,json.loads(Path(start_match[1]).read_text()))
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
        luminance_ratios = {}
        for item in plan["objects"]:
            x,y = item["center"]
            w,h = item["size"]
            cx = int((x/(5*plan["width"]/plan["height"])+.5)*plan["width"])
            cy = int((.5-y/5)*plan["height"])
            radius_x = max(1,int(w*plan["height"]/20))
            radius_y = max(1,int(h*plan["height"]/20))
            region = difference[max(0,cy-radius_y):cy+radius_y,max(0,cx-radius_x):cx+radius_x]
            landmarks[item["id"]] = float((region<65).mean())
            ys=slice(max(0,cy-radius_y),cy+radius_y);xs=slice(max(0,cx-radius_x),cx+radius_x)
            luminance_ratios[item["id"]]=float(actual_pixels[ys,xs].mean()/max(1,reference_pixels[ys,xs].mean()))
        metrics["landmark_color_match"] = landmarks
        metrics["landmark_luminance_ratio"]=luminance_ratios
        if plan["dimension"]=="3d":
            projected=result["editor"].get("projected",{})
            def iou(a,b):
                intersection=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
                union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
                return intersection/max(union,1e-9)
            scores={item["id"]:iou(item["bounds"],projected[item["id"]]) for item in plan["objects"]}
            metrics["projected_iou"]=scores
            errors={}
            for item in plan["objects"]:
                target=item["bounds"]; actual=projected[item["id"]]
                errors[item["id"]]={"center_error":round(abs((actual[0]+actual[2]-target[0]-target[2])/2)+abs((actual[1]+actual[3]-target[1]-target[3])/2),4),
                  "size_ratio":round((actual[3]-actual[1])/max(target[3]-target[1],1e-6),4)}
            metrics["geometry_errors"]=errors
            metrics["passed"]=all(value>=.45 for value in scores.values()) and metrics["fraction_within_rgb_distance_45"]>=.65
            surface_edges={}
            for item in plan["objects"]:
                if "far_edge" not in item: continue
                observed=next(obj for obj in spec["objects"] if obj["id"]==item["id"])
                color=next(m["color"] for m in spec["materials"] if m["id"]==observed["material_ids"][0])
                rgb=np.array([int(color[i:i+2],16) for i in (1,3,5)])
                row=min(plan["height"]-1,int((1-item["far_edge"][2])*plan["height"])+5)
                xs=np.where(np.linalg.norm(actual_pixels[row]-rgb,axis=-1)<55)[0]
                if len(xs)>10:
                    left,right=xs.min()/plan["width"],(xs.max()+1)/plan["width"]
                    edge=item["far_edge"]
                    surface_edges[item["id"]]=float(max(0,min(right,edge[1])-max(left,edge[0]))/max(1e-6,max(right,edge[1])-min(left,edge[0])))
                else: surface_edges[item["id"]]=0.0
            metrics["support_edge_iou"]=surface_edges
            if surface_edges:
                metrics["passed"]=metrics["passed"] and all(value>=.60 for value in surface_edges.values())
            if len(plan["objects"])>1:
                metrics["passed"]=metrics["passed"] and all(value>=.5 for value in landmarks.values()) and all(e["center_error"]<.075 for e in errors.values())
            # Independently measure major material-region coverage for an
            # isolated compound object. A large uniform background must not
            # hide oversized members or missing semantic surfaces.
            if len(plan["objects"])==1:
                observed=next(item for item in spec["objects"] if item["id"]==plan["objects"][0]["id"])
                if len(observed["modeling"]["parts"])>1:
                    colors=[]
                    for part in observed["modeling"]["parts"]:
                        color=part.get("pixel_evidence",{}).get("sampled_color",part["color"])
                        rgb=np.array([int(color[i:i+2],16) for i in (1,3,5)])
                        if np.linalg.norm(rgb-reference_pixels[0,0])>75 and all(np.linalg.norm(rgb-c)>45 for c in colors):
                            colors.append(rgb)
                    if len(colors)>=2:
                        palette=np.array(colors)
                        def coverage(pixels):
                            distances=np.linalg.norm(pixels[:,:,None,:]-palette[None,None,:,:],axis=-1)
                            return [int(((distances.argmin(axis=-1)==i)&(distances[:,:,i]<85)).sum()) for i in range(len(colors))]
                        expected=coverage(reference_pixels)
                        actual=coverage(actual_pixels)
                        ratios={("#%02x%02x%02x"%tuple(color)):n/m for color,m,n in zip(colors,expected,actual) if m>=100}
                        metrics["compound_region_area_ratio"]=ratios
                        metrics["passed"] = metrics["passed"] and all(.5<=ratio<=1.8 for ratio in ratios.values())
        else:
            projected=result["editor"].get("projected",{})
            errors={}
            for item in plan["objects"]:
                x,y=item["center"];w,h=item["size"]
                a=projected[item["id"]]
                expected=[x/(5*plan["width"]/plan["height"])+.5,y/5+.5,w/(5*plan["width"]/plan["height"]),h/5]
                actual=[(a[0]+a[2])/2,(a[1]+a[3])/2,a[2]-a[0],a[3]-a[1]]
                errors[item["id"]]={"center_error":round(abs(actual[0]-expected[0])+abs(actual[1]-expected[1]),4),
                                    "size_ratio":round(actual[3]/max(expected[3],1e-6),4)}
            metrics["geometry_errors"]=errors
            metrics["passed"] = metrics["fraction_within_rgb_distance_45"] >= .85 and all(value >= .65 for value in landmarks.values()) and all(e["center_error"]<.035 and .85<=e["size_ratio"]<=1.15 for e in errors.values())
        result["metrics"] = metrics
        switch_model(MODEL)
        verdict = vision(comparison,"Compare left reference and right actual editable Unity prototype scene. Check major geometry, relative placement, palette, framing and visible lighting cues. Accept minor surface shading, mesh tessellation and shadow differences within prototype fidelity. Reject missing major parts, materially wrong proportions or composition, or wrong dominant colors. Return honest verdict.",object_schema({"matches":{"type":"boolean"},"reason":{"type":"string"}}))
        result["review"]=verdict
        result["verified"]=result["editor"].get("verified") is True and verdict.get("matches") is True and metrics["passed"]
        result["stage"]="complete" if result["verified"] else "visual_review"
        if not result["verified"] and correction_depth==0:
            from unity_request_route import structured_reply
            from unity_reference_modeling import run_reference_modeling
            switch_model("qwen3:latest")
            decision=structured_reply(
                "Classify the primary discrepancy from objective measurements first. A shared size-ratio error across objects indicates camera framing; one displaced object with correct size indicates placement. Correct projected bounds with widely darkened surfaces indicate light. Choose geometry if the modeled object proportions or semantic parts are wrong, material if surface color is wrong, camera if projection is wrong, placement for scene layout, light for illumination, or unsupported. Explain the evidence. Do not accept a failed review.",
                brief,json.dumps({"review":verdict,"metrics":metrics,"dimension":plan["dimension"]}),
                object_schema({"specialist":{"type":"string","enum":["geometry","material","camera","placement","light","unsupported"]},"reason":{"type":"string"}}),350,timeout=150)
            result["model_correction_decision"]=dict(decision)
            # A homogeneous framing scale error is not asset geometry.
            # Resolve unambiguous numerical signatures before accepting
            # a small language model's semantic classification.
            errors=metrics.get("geometry_errors",{})
            ratios=[item["size_ratio"] for item in errors.values()]
            if len(ratios)>1 and max(ratios)-min(ratios)<.04 and (max(ratios)<.85 or min(ratios)>1.15):
                decision={"specialist":"camera","reason":"All projected objects share the same incorrect scale ratio."}
            elif errors and all(.85<=item["size_ratio"]<=1.15 for item in errors.values()) and any(item["center_error"]>=(.035 if plan["dimension"]=="2d" else .075) for item in errors.values()):
                decision={"specialist":"placement","reason":"Projected sizes are correct but one or more image-space centers are displaced."}
            elif plan["dimension"]=="3d" and any(item.get("support") and metrics.get("projected_iou",{}).get(item["id"],1)<.6 for item in plan["objects"]) and all(errors[item["id"]]["center_error"]<.05 for item in plan["objects"] if not item.get("support")):
                decision={"specialist":"camera","reason":"Foreground projections align, but the ground surface projected extent is wrong; re-estimate the camera-to-ground fit."}
            elif metrics.get("projected_iou") and min(metrics["projected_iou"].values())>=.7 and len(luminance_ratios)>1 and (float(np.median(list(luminance_ratios.values())))<.8 or float(np.median(list(luminance_ratios.values())))>1.4):
                decision={"specialist":"light","reason":"Projected geometry aligns but scene-wide landmark luminance differs."}
            elif metrics.get("support_edge_iou") and min(metrics["support_edge_iou"].values())<.6 and min(metrics.get("projected_iou",{}).values())>.45:
                decision={"specialist":"camera","reason":"The supporting surface silhouette is misaligned despite aligned object projections."}
            elif metrics.get("compound_region_area_ratio") and any(not .5<=ratio<=1.8 for ratio in metrics["compound_region_area_ratio"].values()):
                decision={"specialist":"geometry","reason":"Compound semantic region coverage is outside the geometry acceptance range."}
            if plan["dimension"]=="3d" and metrics.get("projected_iou") and min(metrics["projected_iou"].values())>=.7 and len(landmarks)>1 and any(value<.5 for value in landmarks.values()) and sum(value>=.65 for value in landmarks.values())>=len(landmarks)-1 and .7<=float(np.median(list(luminance_ratios.values())))<=1.4:
                decision={"specialist":"material","reason":"A localized color mismatch remains while projected geometry and scene-wide illumination align."}
            result["correction_decision"]=decision
            if decision.get("specialist") in ("geometry","material") and handoff["dimension"]=="3d" and not (decision.get("specialist")=="material" and plan.get("surface_overrides")):
                # Author a separate candidate through the existing modeling
                # specialist. Never alter the accepted original prefab.
                destination="Assets/M8ReferenceModels/Corrections/"+Path(scene_path).stem
                revised_brief=(f'Model the individual reference assets from "{spec_path}" in "{destination}" as a 3D prototype. '
                    "Create a revised candidate matching the reference. Preserve semantic parts and URP Lit. "
                    "Measured scene discrepancy: "+str(verdict.get("reason",""))+" Objective region measurements: "+json.dumps(metrics)+" Specialist diagnosis: "+decision["reason"])
                revised=run_reference_modeling(project,revised_brief)
                result["modeling_correction"]=revised
                if revised and revised.get("verified"):
                    revision_path=scene_path.removesuffix(".unity")+"Revision1.unity"
                    revision_brief=(f"Assemble the reference scene from {spec_path} using the verified modeling receipt "
                        f"{revised['evidence']}/result.json in {revision_path}. Match the original reference and verify the saved scene.")
                    correction=run_reference_assembly(project,revision_brief,correction_depth=1)
                    result["correction"]=correction
                    if correction and correction.get("verified"):
                        result["initial_attempt"]={key:result[key] for key in ("editor","metrics","review")}
                        result.update(verified=True,stage="complete",accepted_scene=correction["editor"]["scene"],
                                      editor=correction["editor"],metrics=correction["metrics"],review=correction["review"])
            elif decision.get("specialist") in ("camera","placement","light","material"):
                revised_plan=correct_scene_plan(plan,baseline,decision["specialist"],verdict,metrics,brief)
                revision_path=scene_path.removesuffix(".unity")+"Revision1.unity"
                revision_brief=(f"Assemble the reference scene from {spec_path} using the verified modeling receipt "
                    f"{receipt_match[1]} in {revision_path}. Match the original reference and verify the saved scene.")
                correction=run_reference_assembly(project,revision_brief,correction_depth=1,plan_override=revised_plan)
                result["correction"]=correction
                if correction and correction.get("verified"):
                    result["initial_attempt"]={key:result[key] for key in ("editor","metrics","review")}
                    result.update(verified=True,stage="complete",accepted_scene=correction["editor"]["scene"],
                                  editor=correction["editor"],metrics=correction["metrics"],review=correction["review"])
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


def run_reference_reconstruction(project, brief, attachments=None):
    """Run the image-to-scene dependency chain from a single admitted brief."""
    import os
    import re
    import time
    from unity_reference_image import run_reference_image, supports_reference_image
    from unity_reference_modeling import run_reference_modeling
    from unity_workflow_state import new_evidence, atomic_json, enter_child_budget, child_budget_usage
    if SPEC.search(brief) or not re.search(r"\b(?:assemble|reconstruct|recreate|build|create)\b.*\b(?:scene|reference image)\b",brief,re.I|re.S):
        return None
    scene_match=re.search(r"(Assets/Scenes/[\w/-]+\.unity)",brief)
    if not scene_match or not supports_reference_image(brief,attachments):
        return None
    scene=scene_match[1]
    evidence=new_evidence()
    started=time.monotonic()
    previous,tokens,calls=enter_child_budget({"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),
        "MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),"MODUFORGE_WORKFLOW_DEADLINE":str(started+1800),
        "MODUFORGE_WORKFLOW_TOKENS":"110000","MODUFORGE_WORKFLOW_TOOLS":"220"})
    result={"route":"reference_reconstruction","verified":False,"stage":"input","brief":brief,
            "project":str(project),"evidence":str(evidence)}
    try:
        destination="Assets/M8ReferenceModels/"+Path(scene).stem
        if (project/scene).exists() or (project/destination).exists():
            raise ValueError("Choose an unused scene and associated reference asset destination.")
        result["stage"]="interpretation"
        interpretation=run_reference_image(project,brief,attachments)
        result["interpretation"]=interpretation
        if not interpretation or not interpretation.get("verified"):
            raise ValueError("Reference interpretation failed: "+str((interpretation or {}).get("reason")))
        result["stage"]="modeling"
        dimension=re.search(r"\bas (?:an? )?(2d|3d) prototype\b",brief,re.I)
        target=f" as a {dimension[1]} prototype" if dimension else ""
        modeling_brief=(f'Model the individual reference assets from "{interpretation["specification"]}" in "{destination}"{target}. '
                        "Preserve the observed reference silhouette, colors and semantic parts. Reuse compatible assets, verify prefabs with local Qwen-VL, and use URP Lit for 3D surfaces.")
        modeling=run_reference_modeling(project,modeling_brief)
        result["modeling"]=modeling
        if not modeling or not modeling.get("verified"):
            raise ValueError("Reference asset modeling failed: "+str((modeling or {}).get("reason")))
        result["stage"]="assembly"
        assembly_brief=(f"Assemble the reference scene from {interpretation['specification']} using the verified modeling receipt "
                        f"{modeling['evidence']}/result.json in {scene}. Match the original reference; save, reopen, render and correct measured discrepancies.")
        assembly=run_reference_assembly(project,assembly_brief)
        result["assembly"]=assembly
        if not assembly or not assembly.get("verified"):
            raise ValueError("Reference scene assembly failed: "+str((assembly or {}).get("reason") or (assembly or {}).get("stage")))
        result.update(verified=True,stage="complete",scene=assembly["editor"]["scene"])
    except (ValueError,KeyError,OSError,TypeError) as error:
        result["reason"]=str(error)
    finally:
        result["elapsed_seconds"]=round(time.monotonic()-started,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json",result)
        for key,value in previous.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
    return result
