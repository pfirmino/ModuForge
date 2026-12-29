"""Local-model geometry refinement of a verified procedural prefab as a variant."""
import hashlib
import json
import os
from pathlib import Path
import re
import time

from unity_command_error import run_editor_eval
from unity_slice_workflow import play_probe
from unity_workflow_state import asset_fingerprints,verify_fingerprints
from unity_m6_workflow import switch_model,residency
from unity_request_route import object_schema,structured_reply
from unity_sculta_import import PREFAB,mesh_payload
from unity_sculta_workflow import source_for,sculta,validate_export,validate_plan,visual_review
from unity_workflow_state import atomic_json,new_evidence,state_root,usage_total,tool_total

def refinement_scope(brief, parts):
    """Resolve directly requested edit names, separate from preservation clauses."""
    instructions = re.split(r"\b(?:keep|preserve|retain|do not change|unchanged)\b", brief, maxsplit=1, flags=re.I)[0]
    # Named source/target assets are not part-name requests.
    instructions = PREFAB.sub("", instructions)
    scope=[]
    for part in parts:
        name=part["name"]
        words=re.sub(r"(?<=[a-z])(?=[A-Z])"," ",re.sub(r"\d+$","",name)).lower().split()
        phrase=r"\b"+r"\s+".join(re.escape(word) for word in words)+r"s?\b"
        if re.search(phrase,instructions,re.I):
            scope.append(name)
    return scope or [part["name"] for part in parts]


CHANGE=object_schema({"bevel":{"type":"string","enum":["preserve","soft","rounded"]},
                      "smooth":{"type":"boolean"}})


def run_sculta_refinement(project,brief):
    if not re.search(r"\b(?:refine|polish|improve)\b.*\bsculta\b",brief,re.I|re.S):
        return None
    paths=list(dict.fromkeys(PREFAB.findall(brief)))
    if len(paths)!=2:
        return {"route":"sculta_refinement","verified":False,"stage":"preflight","reason":"Provide existing source prefab and a distinct new variant prefab path."}
    source,target=paths
    evidence=new_evidence()
    result={"route":"sculta_refinement","verified":False,"stage":"preflight","brief":brief,"source":source,"prefab":target,"evidence":str(evidence)}
    start=time.monotonic()
    settings={"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),"MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),
              "MODUFORGE_WORKFLOW_DEADLINE":str(start+600),"MODUFORGE_WORKFLOW_TOOLS":"80","MODUFORGE_WORKFLOW_TOKENS":"25000"}
    previous={key:os.environ.get(key) for key in settings}
    os.environ.update(settings)
    def save(stage=None):
        if stage:result["stage"]=stage
        result["elapsed_seconds"]=round(time.monotonic()-start,3)
        result["observed_tokens"],_=usage_total(evidence/"usage.jsonl")
        result["observed_tool_calls"]=tool_total()
        atomic_json(evidence/"result.json",result)
    try:
        source_file=project/source
        target_file=project/target
        folder=Path(target).with_suffix("").as_posix()+"-Geometry"
        if any(".." in Path(p).parts or not (project/p).resolve().is_relative_to(project/"Assets") for p in (source,target)) or not source_file.is_file() or target_file.exists() or (project/folder).exists() or not target_file.parent.is_dir():
            raise ValueError("Choose an existing source and new distinct variant and geometry paths under Assets.")
        # Discover prior authored source by exact prefab receipt, bounded to recent sessions.
        source_plan=None
        manifest=project/(Path(source).with_suffix("").as_posix()+"-Geometry")/"ScultaAuthoring.json"
        if manifest.is_file():
            authored=json.loads(manifest.read_text())
            if authored.get("prefab")==source:
                source_plan=authored["plan"]
                result["source_manifest"]=str(manifest)
        for receipt in sorted(state_root().glob("*/result.json"),key=lambda p:p.stat().st_mtime,reverse=True)[:120]:
            try:
                if source_plan is not None: break
                data=json.loads(receipt.read_text())
                if data.get("verified") and data.get("unity",{}).get("prefab")==source and data.get("source") and data.get("project",str(project))==str(project):
                    plan_path=Path(data["source"]).parent/"fitted-plan.json"
                    if plan_path.is_file():
                        source_plan=json.loads(plan_path.read_text())
                        result["source_receipt"]=str(receipt)
                        break
            except (OSError,ValueError,KeyError): continue
        if source_plan is None:
            raise ValueError("No verified editable Sculta plan found for the existing prefab.")
        # Fingerprint original project prefab and its generated mesh/material folder.
        originals=[source_file,Path(str(source_file)+".meta")]
        source_folder=project/(Path(source).with_suffix("").as_posix()+"-Geometry")
        originals += [p for p in source_folder.rglob("*") if p.is_file()]
        hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in originals}
        atomic_json(evidence/"source-plan.json",source_plan)
        # Source inspection must agree with receipt names and physical dimensions.
        source_header=f"var sourcePath = {json.dumps(source)};\n"
        inspection=run_editor_eval(project,source_header+"""
var root=UnityEditor.PrefabUtility.LoadPrefabContents(sourcePath);
try {
    var meshes=root.GetComponentsInChildren<UnityEngine.MeshFilter>();
    var renderers=root.GetComponentsInChildren<UnityEngine.MeshRenderer>();
    var bounds=renderers[0].bounds;
    foreach(var renderer in renderers) bounds.Encapsulate(renderer.bounds);
    return new { names=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(meshes,m=>m.gameObject.name)),
        dimensions=new[]{bounds.size.x,bounds.size.z,bounds.size.y},
        colliders=root.GetComponentsInChildren<UnityEngine.Collider>().Length,
        rigidbodies=root.GetComponentsInChildren<UnityEngine.Rigidbody>().Length,
        components=root.GetComponentsInChildren<UnityEngine.Component>().Length };
}
finally { UnityEditor.PrefabUtility.UnloadPrefabContents(root); }
""",45)
        if set(inspection["names"])!={p["name"] for p in source_plan["parts"]} or any(abs(a-b)>.001 for a,b in zip(inspection["dimensions"],source_plan["dimensions_m"])):
            raise ValueError("Saved source prefab differs from its procedural authoring receipt.")
        result["source_inspection"]=inspection
        switch_model("qwen3:latest")
        scope=refinement_scope(brief,source_plan["parts"])
        result["edit_scope"]=scope
        names={name:CHANGE for name in scope}
        feedback=""
        for attempt in range(1,4):
            directory=evidence/f"attempt-{attempt}"
            directory.mkdir()
            save("refinement_plan")
            changes=structured_reply(
                "Refine only requested visible geometry of the allowed part list. Every listed part must receive its requested change; leave all other parts unchanged. Preserve exact part names, color, layout, dimensions, pivot and existing materials. "
                "Choose preserve for unchanged bevels, soft or rounded for increased bevels on box parts, smooth=true for curved surfaces when requested. "
                "Do not add or remove components or alter physics. Choose only corrections requested by the brief.",
                brief,json.dumps({"source_parts":[{"name":p["name"],"shape":p["shape"],"bevel":p["bevel"]} for p in source_plan["parts"] if p["name"] in scope],"prior_feedback":feedback}),
                object_schema(names),1500,timeout=120,seed=41+attempt)
            atomic_json(directory/"changes.json",changes)
            plan=json.loads(json.dumps(source_plan))
            try:
                if set(changes)!=set(names):raise ValueError("Refinement must cover exact existing part names.")
                changed_names=[]
                for part in plan["parts"]:
                    if part["name"] not in scope:
                        continue
                    choice=changes[part["name"]]
                    if choice["bevel"] not in ("preserve","soft","rounded") or type(choice["smooth"]) is not bool:
                        raise ValueError("Invalid bounded refinement selection.")
                    if part["shape"]=="box" and choice["bevel"]!="preserve":
                        amount=min(.2,max(part["bevel"]+(.03 if choice["bevel"]=="soft" else .06),.12 if choice["bevel"]=="soft" else .19))
                        if amount>part["bevel"]:
                            part["bevel"]=amount;changed_names.append(part["name"])
                    if part["shape"] in ("cylinder","cylinder_x","sphere") and choice["smooth"]:
                        part["smooth"]=True;changed_names.append(part["name"])
                if set(changed_names)!=set(scope):raise ValueError("Every targeted part requires an actual geometry refinement: "+", ".join(sorted(set(scope)-set(changed_names))))
                validate_plan(plan,source_plan["dimensions_m"])
                atomic_json(directory/"fitted-plan.json",plan)
                (directory/"model.sculta").write_text(source_for(plan))
                save("strict_export")
                evaluation=json.loads(sculta(["eval","--strict","--no-fs","--json","--scene","--profile","visual","--critique","--out","model.glb","--render","preview.png","--size","768","model.sculta"],directory))
                atomic_json(directory/"evaluation.json",evaluation)
                inspection_glb=json.loads(sculta(["inspect","--json","model.glb"],directory))
                atomic_json(directory/"inspection.json",inspection_glb)
                geometry=validate_export(plan,evaluation,inspection_glb,directory/"model.glb",connected=True)
                sculta(["render","--strict","--no-fs","--scene","--view","iso","--size","768","--out","iso.png","model.sculta"],directory)
                save("visual_review")
                review=visual_review(directory,brief+" The preview is the revised geometry before Unity import; assess the intended improved surfaces and preserved form.")
                atomic_json(directory/"review.json",review)
                if not review["passed"]:raise ValueError("Refined geometry failed local visual review.")
                break
            except (ValueError,KeyError,TypeError,OSError) as error:
                feedback=str(error)
                if attempt==3:raise
        payload=mesh_payload(directory/"model.glb",geometry)
        for part in payload: part["replace"]=part["name"] in changed_names
        atomic_json(directory/"unity-mesh.json",payload)
        header="".join(f"var {key} = {json.dumps(value)};\n" for key,value in
                       (("sourcePath",source),("prefabPath",target),("folder",folder),("payloadPath",str(directory/"unity-mesh.json"))))
        save("variant_import")
        code=Path(__file__).with_suffix(".cs").read_text()
        result["import"]=run_editor_eval(project,header+"var build=true;\n"+code,90)
        result["verification"]=run_editor_eval(project,header+"var build=false;\n"+code,60)
        if not result["verification"].get("verified") or any(abs(a-b)>.001 for a,b in zip(result["verification"]["dimensions"],[source_plan["dimensions_m"][i] for i in (0,2,1)])):
            raise ValueError("Saved variant verification failed.")
        if any(hashlib.sha256(Path(p).read_bytes()).hexdigest()!=digest for p,digest in hashes.items()):
            raise ValueError("Existing prefab or geometry changed during refinement.")
        renders=[directory/f"unity-{i}.png" for i in range(4)]
        render_header=f"var prefabPath = {json.dumps(target)};\nvar renderPaths = new string[] {{ "+", ".join(json.dumps(str(p)) for p in renders)+" };\n"
        run_editor_eval(project,render_header+Path(__file__).with_name("unity_prototype_render.cs").read_text(),90)
        save("unity_visual_review")
        review=visual_review(directory,brief,tuple(p.name for p in renders))
        result["review"]=review
        if not review["passed"]:raise ValueError("Unity rendered variant rejected by Qwen-VL.")
        atomic_json(project/folder/"ScultaAuthoring.json",{"prefab":target,"project":str(project),"plan":plan,"source":(directory/"model.sculta").read_text()})
        run_editor_eval(project,f'UnityEditor.AssetDatabase.ImportAsset({json.dumps(folder+"/ScultaAuthoring.json")}); return true;',30)
        result.update(verified=True,stage="complete",geometry=geometry,changedParts=changed_names,model=str(directory/"model.glb"),
                      sourceFile=str(directory/"model.sculta"),unity={"prefab":target},sourcePreserved=True,residents=residency())
    except (ValueError,KeyError,TypeError,OSError) as error:
        result["reason"]=str(error)
    finally:
        save()
        for key,value in previous.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    return result


def verify_refinement_physics(project,brief):
    if not re.search(r"\bverify\b.*\bsculta\b.*\brefinement\b.*\bphysics\b",brief,re.I|re.S):
        return None
    paths=list(dict.fromkeys(PREFAB.findall(brief)))
    scenes=list(dict.fromkeys(re.findall(r"\bAssets/[\w./-]+?\.unity\b",brief,re.I)))
    if len(paths)!=2 or len(scenes)!=1:
        return {"route":"sculta_refinement_physics","verified":False,"stage":"preflight","reason":"Provide source prefab, variant prefab and an existing saved Play Mode fixture scene."}
    source,variant=paths
    scene=scenes[0]
    evidence=new_evidence()
    result={"route":"sculta_refinement_physics","verified":False,"stage":"preflight","brief":brief,"source":source,"variant":variant,"scene":scene,"evidence":str(evidence)}
    start=time.monotonic()
    try:
        for path in paths+scenes:
            if ".." in Path(path).parts or not (project/path).is_file() or not (project/path).resolve().is_relative_to(project/"Assets"):
                raise ValueError("All requested existing assets must be inside the project Assets.")
        before=asset_fingerprints(project,paths+scenes)
        result["stage"]="play_mode"
        atomic_json(evidence/"result.json",result)
        requires_reference=bool(re.search(r"\breference\b",brief,re.I))
        variables=f"var sourcePath = {json.dumps(source)};\nvar variantPath = {json.dumps(variant)};\nvar requireReference = {str(requires_reference).lower()};\n"
        result["physics"]=play_probe(project,scene,evidence.name,evidence,probe="unity_sculta_refinement_physics.cs",variables=variables)
        verify_fingerprints(project,before)
        if not result["physics"].get("passed"):
            raise ValueError("Source and variant physics behavior did not match: "+json.dumps(result["physics"]))
        result.update(verified=True,stage="complete",assetsPreserved=True)
    except (ValueError,KeyError,TypeError,OSError) as error:
        result["reason"]=str(error)
    finally:
        result["elapsed_seconds"]=round(time.monotonic()-start,3)
        atomic_json(evidence/"result.json",result)
    return result
