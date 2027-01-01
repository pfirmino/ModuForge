"""Local model-led URP environment composition, bake and render verification."""
import json
import os
from pathlib import Path
import re
import time

from unity_command_error import run_editor_eval
from unity_m6_workflow import switch_model, residency
from unity_request_route import object_schema, structured_reply
from unity_sculta_workflow import visual_review
from unity_workflow_state import atomic_json, new_evidence, usage_total, tool_total, remaining_time, asset_fingerprints, verify_fingerprints, enter_child_budget, child_budget_usage

REQUEST = re.compile(r"\b(?:create|assemble|build)\b.*\b(?:environment|display|courtyard|showcase)\b.*\bscene\b",re.I|re.S)
SCENE = re.compile(r"\bAssets/[\w./-]+?\.unity\b",re.I)
VEC = {"type":"array","minItems":3,"maxItems":3,"items":{"type":"number"}}
RGB = {"type":"array","minItems":3,"maxItems":3,"items":{"type":"number","minimum":0,"maximum":1}}



def explicit_prefab_matches(paths,brief):
    """Resolve explicitly named prefab assets without interpreting environment terms as assets."""
    explicit_paths={path.casefold() for path in re.findall(r"Assets/[\w./-]+?\.prefab\b",brief,re.I)}
    generic={"ground","floor","wall","platform","plane","terrain","cube","sphere","camera","light","room","door","window","roof","building","environment","scene","material"}
    def named(path):
        stem=Path(path).stem
        if explicit_paths:
            return path.casefold() in explicit_paths
        name=re.escape(stem)
        qualified=re.search(rf"(?<![\w-]){name}(?![\w-])\s+prefab\b|\b(?:named|called)\s+{name}(?![\w-])",brief,re.I)
        distinctive=len(stem)>=6 and stem.casefold() not in generic and re.search(rf"(?<![\w-]){name}(?![\w-])",brief,re.I)
        return bool(qualified or distinctive)
    requested=sorted((path for path in paths if named(path)),key=len,reverse=True)
    if explicit_paths:
        if explicit_paths!={path.casefold() for path in requested}:
            raise ValueError("An explicitly requested prefab path was not discovered.")
        return requested
    return [p for p in requested if not any(Path(p).stem.casefold() in Path(q).stem.casefold() and p!=q for q in requested)]


def run_environment_scene(project, brief):
    if not REQUEST.search(brief) or not re.search(r"\bURP\b",brief,re.I):
        return None
    targets = set(SCENE.findall(brief))
    if len(targets) != 1:
        return {"route":"environment_scene","verified":False,"stage":"preflight","reason":"Specify one new scene path under Assets."}
    target = targets.pop()
    evidence = new_evidence()
    result = {"route":"environment_scene","verified":False,"stage":"preflight","scene":target,"brief":brief,"evidence":str(evidence)}
    start=time.monotonic()
    settings={"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),"MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),
              "MODUFORGE_WORKFLOW_DEADLINE":str(start+900),"MODUFORGE_WORKFLOW_TOOLS":"100","MODUFORGE_WORKFLOW_TOKENS":"36000"}
    previous, initial_tokens, initial_tools = enter_child_budget(settings)
    def save(stage=None):
        if stage: result["stage"]=stage
        result["elapsed_seconds"]=round(time.monotonic()-start,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(initial_tokens,initial_tools)
        atomic_json(evidence/"result.json",result)
    try:
        scene=project/target
        folder=scene.with_suffix("").as_posix()+"-Visuals"
        relative_folder=Path(folder).relative_to(project).as_posix()
        if ".." in Path(target).parts or not scene.resolve().is_relative_to(project/"Assets") or not scene.parent.is_dir() or scene.exists() or Path(folder).exists():
            raise ValueError("Choose a new scene and unoccupied companion folder under Assets.")
        # Bounded actual project-owned prefab search; explicit asset names receive priority.
        paths=sorted(p.relative_to(project).as_posix() for p in (project/"Assets").rglob("*.prefab") if p.is_file())
        requested=explicit_prefab_matches(paths,brief)
        candidates=(requested or paths)[:40]
        if not candidates: raise ValueError("No existing prefab assets discovered.")
        atomic_json(evidence/"discovery.json",{"candidates":candidates,"explicit_matches":requested})
        probe = "var paths = new string[] { " + ", ".join(json.dumps(p) for p in candidates) + " };\n"
        probe += """
var data = new System.Collections.Generic.Dictionary<string,float[]>();
foreach(var path in paths)
{
    var root=UnityEditor.PrefabUtility.LoadPrefabContents(path);
    try
    {
        var renderers=root.GetComponentsInChildren<UnityEngine.MeshRenderer>();
        if(renderers.Length==0) continue;
        var bounds=renderers[0].bounds;
        foreach(var renderer in renderers) bounds.Encapsulate(renderer.bounds);
        data.Add(path,new[]{bounds.size.x,bounds.size.y,bounds.size.z});
    }
    finally {UnityEditor.PrefabUtility.UnloadPrefabContents(root);}
}
return new { bounds=data };
"""
        bounds=run_editor_eval(project,probe,45)["bounds"]
        if any(p not in bounds for p in requested):
            raise ValueError("Requested prefab lacks a 3D mesh.")
        candidates=[p for p in candidates if p in bounds]
        atomic_json(evidence/"prefab-bounds.json",bounds)
        slots={"front-left":(-1,-1),"front":(0,-1),"front-right":(1,-1),
               "left":(-1,0),"center":(0,0),"right":(1,0),
               "back-left":(-1,1),"back":(0,1),"back-right":(1,1)}
        schema=object_schema({
            "placements":{"type":"array","minItems":1,"maxItems":9,"items":object_schema({"prefab":{"type":"string","enum":candidates},"name":{"type":"string"},
                "slot":{"type":"string","enum":list(slots)},"orientation":{"type":"string","enum":["front","left","right","back"]}})},
            "spacing":{"type":"string","enum":["compact","comfortable","wide"]},
            "floor":{"type":"string","enum":["neutral_gray","warm_stone","cool_stone"]},
            "daylight":{"type":"string","enum":["warm","neutral","cool"]},
            "camera":{"type":"string","enum":["front_left","front_right","back_left","back_right"]},
            "grading":{"type":"string","enum":["neutral","warm","muted"]},
            "vignette":{"type":"string","enum":["subtle","medium"]},
        })
        for theme in ("warm","neutral","cool"):
            if re.search(rf"\b{theme} daylight\b",brief,re.I):
                schema["properties"]["daylight"]["enum"]=[theme]
        switch_model("qwen3:latest")
        feedback=""
        for attempt in range(1,4):
            save("planning")
            choices=structured_reply(
                "Compose an environment from existing prefab paths. Assign each requested object a distinct semantic grid slot and an orientation so its defining features face the camera. "
                "Select comfortable spacing and a three-quarter camera. Choose floor, daylight and grading according to brief. The tool computes positions, camera distance and lighting values from measured prefab dimensions. Correct prior feedback.",
                brief,json.dumps({"prefab_candidates":bounds,"previous_feedback":feedback}),schema,1500,timeout=120,seed=41+attempt)
            atomic_json(evidence/f"choices-{attempt}.json",choices)
            try:
                items=choices["placements"]
                if requested and {p["prefab"] for p in items}!=set(requested):
                    raise ValueError("Each explicitly requested prefab must occur in the layout.")
                if len({p["slot"] for p in items})!=len(items):
                    raise ValueError("Use unique composition slots.")
                if len({p["name"] for p in items})!=len(items) or any(not re.fullmatch(r"[\w -]{1,50}",p["name"]) or p["prefab"] not in candidates for p in items):
                    raise ValueError("Use unique instance names and discovered paths.")
                span=max(max(bounds[p["prefab"]][0],bounds[p["prefab"]][2]) for p in items)
                step=span+{"compact":.4,"comfortable":.8,"wide":1.4}[choices["spacing"]]
                yaw={"front":0,"left":90,"right":270,"back":180}
                positions=[slots[p["slot"]] for p in items]
                x_rank={x:i for i,x in enumerate(sorted({p[0] for p in positions}))}
                z_rank={z:i for i,z in enumerate(sorted({p[1] for p in positions}))}
                positions=[(x_rank[x],z_rank[z]) for x,z in positions]
                cx=sum(p[0] for p in positions)/len(positions)
                cz=sum(p[1] for p in positions)/len(positions)
                placements=[{"name":item["name"],"prefab":item["prefab"],
                             "position":[(x-cx)*step,0,(z-cz)*step],"yaw":yaw[item["orientation"]]}
                            for item,(x,z) in zip(items,positions)]
                width=max(abs(p["position"][0])*2+span+1 for p in placements)
                depth=max(abs(p["position"][2])*2+span+1 for p in placements)
                height=max(bounds[p["prefab"]][1] for p in items)
                distance=max(width,depth,height)*.9
                camera_direction={"front_left":(-.7,-1),"front_right":(.7,-1),"back_left":(-.7,1),"back_right":(.7,1)}[choices["camera"]]
                plan={"placements":placements,"floor_size":[max(3,width),max(3,depth)],
                      "floor_color":{"neutral_gray":[.5,.51,.52],"warm_stone":[.62,.56,.46],"cool_stone":[.46,.53,.58]}[choices["floor"]],
                      "light_color":{"warm":[1,.88,.71],"neutral":[1,.98,.95],"cool":[.8,.9,1]}[choices["daylight"]],
                      "light_intensity":2.0,"light_euler":[48,-35,0],
                      "fill_intensity":.9 if re.search(r"\bfill light(?:ing)?\b",brief,re.I) else 0,
                      "camera_offset":[camera_direction[0]*distance,distance*.75,camera_direction[1]*distance],
                      "camera_target":[0,height*.45,0],
                      "exposure":.15,"saturation":{"neutral":0,"warm":8,"muted":-12}[choices["grading"]],
                      "vignette":{"subtle":.15,"medium":.25}[choices["vignette"]]}
                break
            except (ValueError,KeyError,TypeError) as error:
                feedback=str(error)
                if attempt==3: raise
        atomic_json(evidence/"plan.json",plan)
        source_paths = [p["prefab"] for p in plan["placements"]]
        dependency_probe=run_editor_eval(project,
            "var paths = new string[] { "+", ".join(json.dumps(path) for path in source_paths)+" };\n"+
            """var dependencies = new System.Collections.Generic.HashSet<string>();
foreach(var path in paths)
    foreach(var dependency in UnityEditor.AssetDatabase.GetDependencies(path,true))
        if(dependency.StartsWith("Assets/")) dependencies.Add(dependency);
return new { paths=System.Linq.Enumerable.ToArray(dependencies) };
""",30)
        fingerprints=asset_fingerprints(project, sorted(set(source_paths+dependency_probe["paths"])))
        result["sourceDependencyCount"]=len(dependency_probe["paths"])
        header="".join(f"var {key} = {json.dumps(value)};\n" for key,value in
                       (("scenePath",target),("folder",relative_folder),("planPath",str(evidence/"plan.json")),
                        ("beforePath",str(evidence/"before.png")),("afterPath",str(evidence/"after.png"))))
        script=Path(__file__).with_suffix(".cs").read_text()
        save("urp_preflight")
        result["urp_setup"]=run_editor_eval(project,header+Path(__file__).with_name("unity_environment_urp_setup.cs").read_text(),60)
        save("assembly")
        result["assembly"]=run_editor_eval(project,header+script,90)
        save("bake")
        # Bake is asynchronous; the Editor can continue processing its event loop.
        for _ in range(90):
            state=run_editor_eval(project,'''return new { running=UnityEditor.Lightmapping.isRunning, lightmaps=UnityEngine.LightmapSettings.lightmaps.Length, lightingData=UnityEditor.Lightmapping.lightingDataAsset == null ? "" : UnityEditor.AssetDatabase.GetAssetPath(UnityEditor.Lightmapping.lightingDataAsset) };''',30)
            if not state["running"]:
                result["bake"]=state
                break
            time.sleep(remaining_time(3))
        else: raise ValueError("Lighting bake exceeded bounded polling budget.")
        if result["bake"]["lightmaps"]<1 or not result["bake"]["lightingData"]:
            raise ValueError("The actual bake did not produce persisted lighting data and lightmaps.")
        save("saved_verification")
        receipt=run_editor_eval(project,header+Path(__file__).with_name("unity_environment_verify.cs").read_text(),90)
        result["verification"]=receipt
        verify_fingerprints(project,fingerprints)
        result["sourcePrefabsPreserved"]=True
        if not receipt.get("verified"):
            raise ValueError("Saved lighting, prefab or postprocess verification failed.")
        save("visual_review")
        review=visual_review(evidence,brief+" Review the composition: each requested prop must be visible, correctly grounded and separated; assess lighting readability and palette. Two images show the camera before and after postprocessing.",
                             ("before.png","after.png"))
        result["review"]=review
        if not review["passed"]:
            raise ValueError("Local visual review rejected scene composition.")
        result.update(verified=True,stage="complete",residents=residency())
    except (OSError,ValueError,TypeError,KeyError) as error:
        result["reason"]=str(error)
    finally:
        save()
        for key,value in previous.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
    return result
