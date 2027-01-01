"""Generate editable 2D projection masks from existing saved mesh prefabs."""
import base64
import io
import json
import os
from pathlib import Path
import re
import time

from unity_command_error import run_editor_eval
from unity_grid_prototype import build_prefab, render
from unity_sculta_workflow import visual_review
from unity_m6_workflow import switch_model
from unity_request_route import object_schema, structured_reply
from unity_workflow_state import new_evidence, atomic_json, enter_child_budget, child_budget_usage, restore_scope


def project_parts(meshes, axis):
    import numpy as np
    from PIL import Image, ImageDraw
    horizontal=0 if axis=="front" else 2
    depth=2 if axis=="front" else 0
    all_vertices=np.concatenate([np.array(mesh["vertices"]) for mesh in meshes])
    overall_min=all_vertices.min(axis=0)
    overall_max=all_vertices.max(axis=0)
    center=(overall_min+overall_max)/2
    span=max(overall_max[horizontal]-overall_min[horizontal],overall_max[1]-overall_min[1])
    if span<=0: raise ValueError("Invalid projected mesh bounds.")
    resolution=384/span
    result=[]
    for order,mesh in enumerate(sorted(meshes,key=lambda mesh:np.array(mesh["vertices"])[:,depth].mean(),reverse=True)):
        vertices=np.array(mesh["vertices"])
        left,bottom=vertices[:,[horizontal,1]].min(axis=0)
        right,top=vertices[:,[horizontal,1]].max(axis=0)
        width,height=right-left,top-bottom
        if min(width,height)<=0: raise ValueError("A projected part has no visible area.")
        pixels=(max(2,round(width*resolution)),max(2,round(height*resolution)))
        mask=Image.new("L",pixels,0)
        draw=ImageDraw.Draw(mask)
        for index in range(0,len(mesh["indices"]),3):
            triangle=vertices[mesh["indices"][index:index+3]]
            points=[((v[horizontal]-left)/width*(pixels[0]-1),(top-v[1])/height*(pixels[1]-1)) for v in triangle]
            draw.polygon(points,fill=255)
        count=int(np.count_nonzero(np.asarray(mask)>127))
        if count==0: raise ValueError("A projected part has no opaque pixels.")
        rgba=Image.new("RGBA",pixels,(255,255,255,255));rgba.putalpha(mask)
        stream=io.BytesIO();rgba.save(stream,format="PNG")
        safe_name=re.sub(r"[^A-Za-z0-9_-]","_",mesh["name"])[:40]
        result.append({"name":f"Part{order}-{safe_name}","shape":"ProjectedMask",
                       "mask":base64.b64encode(stream.getvalue()).decode(),"opaquePixels":count,
                       "x":float((left+right)/2-center[horizontal]),"y":float((bottom+top)/2-center[1]),
                       "width":float(width),"height":float(height),"sort":order,"color":mesh["color"]})
    return result


def run_projected_sprite(project,brief):
    match=re.search(r"\bcreate (?:a )?2d (?:front-view|side-view) projection prefab from (Assets/[\w./-]+\.prefab) in (Assets/[\w./-]+\.prefab)",brief,re.I)
    if not match: return None
    source,destination=match.groups()
    evidence=new_evidence()
    started=time.monotonic()
    previous,tokens,calls=enter_child_budget({"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),
        "MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),"MODUFORGE_WORKFLOW_DEADLINE":str(started+300),
        "MODUFORGE_WORKFLOW_TOKENS":"15000","MODUFORGE_WORKFLOW_TOOLS":"40"})
    result={"route":"projected_sprite","verified":False,"stage":"input","evidence":str(evidence),"brief":brief}
    try:
        for relative in (source,destination):
            if not (project/relative).resolve().is_relative_to(project/"Assets"):
                raise ValueError("Use prefab paths inside the designated project.")
        if not (project/source).is_file() or (project/Path(destination).parent).exists():
            raise ValueError("Use an existing source and fresh destination folder.")
        switch_model("qwen3:latest")
        axis=structured_reply("Choose the requested orthographic viewing direction for this 2D projection.",brief,"",
                              object_schema({"axis":{"type":"string","enum":["front","side"]}}),150)["axis"]
        expected="front" if "front-view" in brief.lower() else "side"
        if axis!=expected: raise ValueError("Selected view does not match the requested projection.")
        result["stage"]="geometry"
        code="var path="+json.dumps(source)+";\n"+"""
var root=UnityEditor.PrefabUtility.LoadPrefabContents(path);
try {
    var parts=new System.Collections.Generic.List<object>();
    foreach(var filter in root.GetComponentsInChildren<UnityEngine.MeshFilter>())
    {
        var mesh=filter.sharedMesh;
        var renderer=filter.GetComponent<UnityEngine.MeshRenderer>();
        if(mesh==null || renderer==null || renderer.sharedMaterials.Length!=1 || renderer.sharedMaterial==null ||
            renderer.sharedMaterial.shader.name!="Universal Render Pipeline/Lit")
            throw new System.InvalidOperationException("Projection requires an inspectable single-material URP mesh per part.");
        var positions=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(mesh.vertices,v=>root.transform.InverseTransformPoint(filter.transform.TransformPoint(v))));
        parts.Add(new {name=filter.name,vertices=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(positions,v=>new[]{v.x,v.y,v.z})),
            indices=mesh.triangles,color="#"+UnityEngine.ColorUtility.ToHtmlStringRGB(renderer.sharedMaterial.color)});
    }
    return new {parts};
} finally { UnityEditor.PrefabUtility.UnloadPrefabContents(root); }
"""
        meshes=run_editor_eval(project,code,40)["parts"]
        parts=project_parts(meshes,axis)
        atomic_json(evidence/"projection.json",parts)
        result["stage"]="assembly"
        result["geometry"]=build_prefab(project,destination,Path(destination).stem,parts,"unity_grid_sprite.cs")
        preview=evidence/"projection.png"
        render(project,destination,[preview])
        result["stage"]="visual_review"
        verdict=visual_review(evidence,brief+" Judge this flat orthographic sprite projection, not a 3D model. Preserve the recognizable silhouette and open spaces.",("projection.png",))
        result.update(verified=verdict["passed"],stage="complete" if verdict["passed"] else "visual_review",review=verdict,prefab=destination,source=source,axis=axis)
    except (ValueError,OSError,KeyError,TypeError) as error:
        result["reason"]=str(error)
    finally:
        try:
            with restore_scope(): switch_model("qwen3:latest")
        except (OSError,ValueError) as error: result.update(verified=False,reason=str(error))
        result["elapsed_seconds"]=round(time.monotonic()-started,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json",result)
        for key,value in previous.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
    return result
