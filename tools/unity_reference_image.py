"""Local image interpretation and validated, editable scene/model handoff specifications."""
import base64
from collections import deque
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import time
from urllib.parse import unquote, urlparse

DEPENDENCY_ERROR = None
try:
    from PIL import Image, ImageOps, UnidentifiedImageError
    from jsonschema import Draft202012Validator, ValidationError
    import numpy as np
except ImportError as error:
    # Existing Unity routes do not require the image-interpretation extras.
    DEPENDENCY_ERROR = str(error)

from unity_m6_workflow import switch_model, residency
from unity_prototype_visual import MODEL, ollama
from unity_request_route import object_schema, record_usage
from unity_workflow_state import atomic_json, new_evidence, enter_child_budget, child_budget_usage, record_tool, restore_scope

MAX_BYTES=20*1024*1024
MAX_PIXELS=16_000_000
FORMATS={"PNG","JPEG","WEBP"}
IMAGE_PATH=re.compile(r'(?:"([^"\n]+?\.(?:png|jpe?g|webp))"|\x27([^\x27\n]+?\.(?:png|jpe?g|webp))\x27|((?:Assets/|/|\./)[\w./ -]+?\.(?:png|jpe?g|webp)))',re.I)
BOX={"type":"array","minItems":4,"maxItems":4,"items":{"type":"integer","minimum":0,"maximum":1000}}
CONFIDENCE={"type":"number","minimum":0,"maximum":1}
COLOR={"type":"string","pattern":"^#[0-9A-Fa-f]{6}$"}
LABEL={"type":"string","minLength":1,"maxLength":90}
DESCRIPTION={"type":"string","minLength":1,"maxLength":240}
ID={"type":"string","pattern":"^[a-z][a-z0-9_-]{0,39}$"}
FAMILIES=["circle","triangle","rectangle","polygon","silhouette","box","sphere","cylinder","capsule","cone","plane","platform","character","vehicle","building","vegetation","furniture","prop","unknown"]

SCENE_SCHEMA=object_schema({
    "dimension":{"type":"string","enum":["2d","3d","uncertain"]},
    "projection":{"type":"string","enum":["orthographic","perspective","uncertain"]},
    "viewpoint":{"type":"string","enum":["front","side","top_down","three_quarter","isometric","other","uncertain"]},
    "camera_evidence":DESCRIPTION,
    "lighting":object_schema({"description":DESCRIPTION,"direction":{"type":"string","enum":["left","right","top","front","back","ambient","uncertain"]},"confidence":CONFIDENCE}),
    "materials":{"type":"array","minItems":1,"maxItems":16,"items":object_schema({"id":ID,"label":LABEL,"color":COLOR,"surface":LABEL})},
    "objects":{"type":"array","minItems":1,"maxItems":12,"items":object_schema({
        "id":ID,"label":LABEL,"family":{"type":"string","enum":FAMILIES},"bounds":BOX,
        "parent":{"type":"string"},"layer":{"type":"string","enum":["foreground","midground","background","uncertain"]},
        "material_ids":{"type":"array","minItems":1,"maxItems":5,"items":ID},
        "visibility":{"type":"string","enum":["visible","partly_occluded","uncertain"]},
        "confidence":CONFIDENCE,"observed":DESCRIPTION,"uncertainty":{"type":"string","maxLength":180}})},
    "uncertainties":{"type":"array","maxItems":8,"items":LABEL}
})
PART_SCHEMA=object_schema({
    "silhouette":DESCRIPTION,"symmetry":{"type":"string","enum":["bilateral","radial","asymmetric","uncertain"]},
    "parts":{"type":"array","minItems":1,"maxItems":8,"items":object_schema({"id":ID,"label":LABEL,
        "family":{"type":"string","enum":FAMILIES},"bounds":BOX,"parent":{"type":"string"},"color":COLOR,
        "confidence":CONFIDENCE,"visible_detail":DESCRIPTION})},
    "negative_space":{"type":"string","maxLength":180},"unknown_geometry":{"type":"string","maxLength":180},
    "crop_contains_object":{"type":"boolean"}
})


def supports_reference_image(brief,attachments):
    return bool(attachments or (re.search(r"\b(?:reference image|reference-image|image reference|image interpretation|analy[sz]e|describe|interpret)\b",brief,re.I)
                               and (IMAGE_PATH.search(brief) or re.search(r"\bimage\b",brief,re.I))))


def read_image(project,brief,attachments):
    attachments=attachments or []
    paths=list(dict.fromkeys(next(g for g in match.groups() if g) for match in IMAGE_PATH.finditer(brief)))
    if len(attachments)+len(paths)!=1:
        raise ValueError("Provide exactly one attached image or explicit local PNG, JPEG or WebP path.")
    record_tool("reference.read")
    if attachments:
        item=attachments[0]
        if not isinstance(item,dict):raise ValueError("Invalid image attachment.")
        if item.get("data"):
            try:
                encoded=item["data"]
                if len(encoded)>MAX_BYTES*4//3+8:raise ValueError("Image attachment exceeds size budget.")
                data=base64.b64decode(encoded,validate=True)
            except (TypeError,ValueError) as error:raise ValueError("Invalid or oversized attachment encoding.") from error
            origin={"kind":"attachment","name":str(item.get("name","attached-image"))[:180]}
        elif item.get("path"):
            path=Path(item["path"])
            if not path.is_absolute():path=project/path
            if not path.is_file():raise ValueError("Attached image file unavailable.")
            if path.stat().st_size>MAX_BYTES:raise ValueError("Image exceeds size budget.")
            data=path.read_bytes();origin={"kind":"attachment","name":path.name,"path":str(path)}
        else:raise ValueError("Attachment did not contain readable local image data.")
    else:
        path=Path(paths[0])
        if not path.is_absolute():path=project/path
        if not path.is_file():raise ValueError("Reference image file not found: "+str(path))
        if path.stat().st_size>MAX_BYTES:raise ValueError("Image exceeds size budget.")
        data=path.read_bytes();origin={"kind":"local_path","path":str(path.resolve()),"name":path.name}
    if not data or len(data)>MAX_BYTES:raise ValueError("Image is empty or exceeds size budget.")
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in FORMATS or image.width*image.height>MAX_PIXELS or min(image.size)<32:
                raise ValueError("Unsupported image format or dimensions.")
            source_format=image.format;image.verify()
        with Image.open(io.BytesIO(data)) as image:
            normalized=ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as error:
        raise ValueError("Reference image is invalid or unreadable.") from error
    origin.update(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),format=source_format,
                  width=normalized.width,height=normalized.height)
    return normalized,origin,data


def validate_bounds(box):
    if len(box)!=4 or not 0<=box[0]<box[2]<=1000 or not 0<=box[1]<box[3]<=1000:
        raise ValueError("Invalid ordered normalized bounds: "+str(box))


def validate_hierarchy(items):
    identifiers={item["id"] for item in items}
    for item in items:
        if item["parent"] not in identifiers and item["parent"].strip().casefold() in {"none","null","root","no parent"}:
            item["parent"]=""
    parents={item["id"]:item["parent"] for item in items}
    if len(parents)!=len(items):raise ValueError("Duplicate object or part identifier.")
    for name in parents:
        visited={name};parent=parents[name]
        while parent:
            if parent not in parents or parent in visited:
                raise ValueError("Missing or cyclic parent: "+parent)
            visited.add(parent);parent=parents[parent]


def validate_scene(plan):
    Draft202012Validator(SCENE_SCHEMA).validate(plan)
    validate_hierarchy(plan["objects"])
    materials={m["id"] for m in plan["materials"]}
    if len(materials)!=len(plan["materials"]):raise ValueError("Duplicate material IDs.")
    for item in plan["objects"]:
        validate_bounds(item["bounds"])
        if not set(item["material_ids"])<=materials:raise ValueError("Unknown material reference.")
    return plan


def validate_parts(plan):
    Draft202012Validator(PART_SCHEMA).validate(plan)
    validate_hierarchy(plan["parts"])
    for part in plan["parts"]:validate_bounds(part["bounds"])
    if not plan["crop_contains_object"]:raise ValueError("Object is not visible in its reference crop.")
    return plan


def intersection_over_union(first,second):
    x0,y0=max(first[0],second[0]),max(first[1],second[1])
    x1,y1=min(first[2],second[2]),min(first[3],second[3])
    overlap=max(0,x1-x0)*max(0,y1-y0)
    total=(first[2]-first[0])*(first[3]-first[1])+(second[2]-second[0])*(second[3]-second[1])-overlap
    return overlap/total if total else 0


def refine_color_bounds(image,bounds,color):
    """Use a unique connected region near a model proposal; keep ambiguous estimates."""
    reduced=image.copy();reduced.thumbnail((512,512),Image.Resampling.NEAREST)
    pixels=np.asarray(reduced).astype(np.int16)
    height,width=pixels.shape[:2]
    expected=np.array([int(color[i:i+2],16) for i in (1,3,5)],dtype=np.int16)
    delta=pixels.astype(np.int32)-expected
    mask=(np.sum(delta*delta,axis=2)<=65**2)
    # Do not use a palette match as evidence for an unrelated region.
    if np.count_nonzero(mask)>width*height*.65:return None
    visited=np.zeros(mask.shape,dtype=bool)
    candidates=[]
    for row,col in zip(*np.where(mask)):
        if visited[row,col]:continue
        queue=deque([(int(row),int(col))]);visited[row,col]=True
        coords=[]
        while queue:
            y,x=queue.popleft();coords.append((y,x))
            for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if 0<=ny<height and 0<=nx<width and mask[ny,nx] and not visited[ny,nx]:
                    visited[ny,nx]=True;queue.append((ny,nx))
        if len(coords)<max(12,width*height*.0003):continue
        ys,xs=np.asarray(coords).T
        box=[round(xs.min()*1000/width),round(ys.min()*1000/height),
             round((xs.max()+1)*1000/width),round((ys.max()+1)*1000/height)]
        iou=intersection_over_union(bounds,box)
        center_distance=math.hypot((bounds[0]+bounds[2]-box[0]-box[2])/2,
                                   (bounds[1]+bounds[3]-box[1]-box[3])/2)
        area_ratio=((box[2]-box[0])*(box[3]-box[1]))/((bounds[2]-bounds[0])*(bounds[3]-bounds[1]))
        if iou<.15 or center_distance>180 or not .25<=area_ratio<=4:continue
        rgb=np.median(pixels[ys,xs],axis=0).astype(int)
        candidates.append((iou,box,"#"+"".join(f"{c:02X}" for c in rgb),len(coords)))
    candidates.sort(reverse=True)
    if not candidates or (len(candidates)>1 and candidates[1][0]>.8*candidates[0][0]):return None
    overlap,box,measured,count=candidates[0]
    return {"bounds":box,"sampled_color":measured,"overlap_with_model":round(overlap,4),"pixels":count}


def refine_scene_bounds(image,plan):
    materials={m["id"]:m for m in plan["materials"]}
    for item in plan["objects"]:
        item["model_bounds"]=item["bounds"][:]
        if len(item["material_ids"])!=1 or item["visibility"]!="visible":continue
        color=materials[item["material_ids"][0]]["color"]
        refined=refine_color_bounds(image,item["bounds"],color)
        if refined:
            item["bounds"]=refined["bounds"]
            item["pixel_evidence"]=refined
    return plan


def image_bytes(image,max_size=1024):
    copy=image.copy();copy.thumbnail((max_size,max_size),Image.Resampling.LANCZOS)
    stream=io.BytesIO();copy.save(stream,format="PNG")
    return base64.b64encode(stream.getvalue()).decode()


def vision(image,prompt,schema,seed=42,tokens=1800):
    envelope=ollama("chat",{"model":MODEL,"stream":False,"keep_alive":"5m","think":False,
        "options":{"temperature":0,"seed":seed,"num_ctx":12288,"num_predict":tokens},"format":schema,
        "messages":[{"role":"user","images":[image_bytes(image)],"content":prompt}]})
    record_usage("reference vision interpretation",envelope)
    return json.loads(envelope["message"]["content"])


def crop_image(image,box):
    w,h=image.size
    x0,y0,x1,y1=box
    # Keep modest context around the object rather than cutting off inferred edges.
    margin=35
    pixels=[max(0,math.floor((x0-margin)*w/1000)),max(0,math.floor((y0-margin)*h/1000)),
            min(w,math.ceil((x1+margin)*w/1000)),min(h,math.ceil((y1+margin)*h/1000))]
    return image.crop(tuple(pixels)),pixels


def run_reference_image(project,brief,attachments):
    if not supports_reference_image(brief,attachments):return None
    evidence=new_evidence();start=time.monotonic()
    result={"route":"reference_image","verified":False,"stage":"input","brief":brief,"evidence":str(evidence),
            "project":str(project),"unity_mutations":0}
    previous,tokens,calls=enter_child_budget({"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),
        "MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),"MODUFORGE_WORKFLOW_DEADLINE":str(start+600),
        "MODUFORGE_WORKFLOW_TOKENS":"45000","MODUFORGE_WORKFLOW_TOOLS":"70"})
    def save(stage):
        result["stage"]=stage;result["elapsed_seconds"]=round(time.monotonic()-start,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json",result)
    vision_started=False
    try:
        if DEPENDENCY_ERROR:
            raise ValueError("Reference interpretation requires Pillow, NumPy and jsonschema: "+DEPENDENCY_ERROR)
        image,origin,original_bytes=read_image(project,brief,attachments)
        original=evidence/("reference-original."+{"PNG":"png","JPEG":"jpg","WEBP":"webp"}[origin["format"]])
        original.write_bytes(original_bytes)
        origin["original_file"]=original.name
        result["reference"]=origin
        image.save(evidence/"reference.png")
        save("interpretation");vision_started=True;switch_model(MODEL)
        prompt=("Interpret this one reference image for a future editable Unity scene. Identify every major visible physical object or surface separately; "
                "exclude purely decorative small details from top-level objects (describe them as parts later). Use one or more materials per object. "
                "Bounds are tight [left,top,right,bottom] in NORMALIZED image coordinates 0 to 1000, top-left origin, not pixels or world units. "
                "Use stable unique IDs. Parent must be an existing object ID or empty. Describe relative foreground/midground/background, object families, "
                "dominant observed hex color, actual visible features, camera projection/viewpoint and lighting evidence. "
                "Do not assume unseen backs, exact camera parameters, depth or real-world dimensions from a single view. Flag uncertainty. "
                "Distinguish a flat 2D illustration from an image with actual perspective/depth cues. Return only the JSON schema. Brief: "+brief)
        feedback=""
        for attempt in range(3):
            try:
                plan=vision(image,prompt+"\nValidation feedback: "+feedback,SCENE_SCHEMA,42+attempt,2600)
                atomic_json(evidence/f"scene-attempt-{attempt+1}.json",plan);validate_scene(plan);break
            except (ValueError,KeyError,TypeError,ValidationError) as error:
                feedback=str(error)[:500]
        else:raise ValueError("Scene specification failed schema validation: "+feedback)
        refine_scene_bounds(image,plan)
        atomic_json(evidence/"scene-refined.json",plan)
        save("object_crops")
        objects=[]
        for item in plan["objects"]:
            cropped,rectangle=crop_image(image,item["bounds"])
            cropped.save(evidence/f"crop-{item['id']}.png")
            description="Analyze this crop of the identified object "+item["label"]+". Describe its actual visible silhouette, semantic component shapes, part hierarchy, relative proportions, symmetry, connections, negative space and surface colors. Part bounds use normalized crop coordinates 0-1000, top-left origin. Root part parent must be an empty string. Mark unobservable geometry as unknown. If the indicated object cannot be seen, set crop_contains_object false. Avoid inventing hidden parts."
            feedback=""
            for attempt in range(2):
                try:
                    parts=vision(cropped,description+"\nValidation feedback: "+feedback,PART_SCHEMA,43+attempt,1100)
                    atomic_json(evidence/f"parts-{item['id']}-{attempt+1}.json",parts);validate_parts(parts);break
                except (ValueError,KeyError,TypeError,ValidationError) as error:feedback=str(error)[:500]
            else:raise ValueError("Object crop failed: "+item["id"]+" "+feedback)
            for part in parts["parts"]:
                part["model_bounds"]=part["bounds"][:]
                refined_part=refine_color_bounds(cropped,part["bounds"],part["color"])
                if refined_part:
                    part["bounds"]=refined_part["bounds"];part["pixel_evidence"]=refined_part
            # A partially cropped single-part object can reveal a more
            # reliable color than the initial full-image interpretation.
            # Use it only to recover a unique nearby connected region.
            if len(item["material_ids"])==1 and item["layer"]!="background" and not item.get("pixel_evidence"):
                measured=[part["pixel_evidence"] for part in parts["parts"] if part.get("pixel_evidence")]
                sampled=max(measured,key=lambda row:row["pixels"])["sampled_color"] if measured else None
                if sampled:
                    rgb=np.array([int(sampled[i:i+2],16) for i in (1,3,5)])
                    if any(np.linalg.norm(rgb-np.array([int(part["color"][i:i+2],16) for i in (1,3,5)]))>75 for part in parts["parts"]):
                        sampled=None
                if sampled:
                    recovered=refine_color_bounds(image,item["bounds"],sampled)
                    if recovered:
                        item["bounds"]=recovered["bounds"]
                        item["pixel_evidence"]={**recovered,"source":"crop_semantic_palette"}
                        if sum(item["material_ids"][0] in obj["material_ids"] for obj in plan["objects"])==1:
                            material=next(m for m in plan["materials"] if m["id"]==item["material_ids"][0])
                            item["pixel_evidence"]["original_material_color"]=material["color"]
                            material["color"]=recovered["sampled_color"]
                        cropped,rectangle=crop_image(image,item["bounds"])
                        cropped.save(evidence/f"crop-{item['id']}.png")
                        parts=vision(cropped,description+" The crop has been expanded using a measured color region.",PART_SCHEMA,47,1500)
                        validate_parts(parts)
                        atomic_json(evidence/f"parts-{item['id']}-expanded.json",parts)
                        for part in parts["parts"]:
                            part["model_bounds"]=part["bounds"][:]
                            refined_part=refine_color_bounds(cropped,part["bounds"],part["color"])
                            if refined_part:
                                part["bounds"]=refined_part["bounds"];part["pixel_evidence"]=refined_part
            bounds=item["bounds"]
            objects.append({**item,"crop":f"crop-{item['id']}.png","crop_pixels":rectangle,"modeling":parts,
                "relative_image_center":[(bounds[0]+bounds[2])/2000,(bounds[1]+bounds[3])/2000],
                "relative_image_size":[(bounds[2]-bounds[0])/1000,(bounds[3]-bounds[1])/1000],
                "world_geometry":{"status":"estimated_relative_only","position":None,"rotation":None,"dimensions_m":None,
                    "image_plane_proxy":{"units":"image_height","center":[((bounds[0]+bounds[2])/2000-.5)*image.width/image.height,.5-(bounds[1]+bounds[3])/2000],
                    "size":[(bounds[2]-bounds[0])/1000*image.width/image.height,(bounds[3]-bounds[1])/1000]},
                    "reason":"Single uncalibrated view; world transform and absolute scale require reconstruction or user calibration."}})
        specification={**plan,"objects":objects,"schema_version":1,"reference":origin,
            "absolute_scale_known":False,"viewpoint_status":"ambiguous_flat_view" if plan["dimension"]=="2d" else "single_view_estimate","camera_world_parameters":{"status":"unresolved","position":None,"rotation":None,"fov":None,"orthographic_size":None},
            "coordinate_system":"normalized image bounds 0–1000, top-left origin",
            "handoff":{"modeling":"pending M8.3","assembly":"pending M8.4"}}
        atomic_json(evidence/"scene-spec.json",specification)
        result.update(verified=True,specification=str(evidence/"scene-spec.json"),objects=len(objects),dimension=plan["dimension"],projection=plan["projection"])
        save("complete")
    except (ValueError,KeyError,TypeError,OSError) as error:
        result["reason"]=str(error);save(result["stage"])
    finally:
        if vision_started:
            try:
                with restore_scope():
                    switch_model("qwen3:latest");result["residents"]=residency()
            except (ValueError,OSError) as error:
                result.update(verified=False,reason="Model residency cleanup failed: "+str(error))
            save(result["stage"])
        for key,value in previous.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    return result
