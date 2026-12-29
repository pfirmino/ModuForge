"""Guarded local static-mesh replacement in a new linked prefab variant."""
import base64
import json
import os
from pathlib import Path
import re
import time
import subprocess

from unity_command_error import run_editor_eval
from unity_m6_workflow import switch_model, residency
from unity_request_route import object_schema, structured_reply, record_usage
from unity_slice_workflow import play_probe, pipeline, wait_state
from unity_sculta_workflow import visual_review
from unity_prototype_visual import MODEL, ollama
from unity_workflow_state import (asset_fingerprints, verify_fingerprints, atomic_json,
    new_evidence, enter_child_budget, child_budget_usage, record_tool, remaining_time)

PATH = re.compile(r"\bAssets/[\w./-]+?\.(?:prefab|fbx|obj|glb|unity)\b", re.I)
TOOLS = Path(__file__).parent


def discover_models(project):
    record_tool("filesystem.model-discovery")
    paths=[]
    for path in (project/"Assets").rglob("*"):
        if path.suffix.lower() in {".glb",".gltf",".fbx",".obj"} and path.is_file() and path.resolve().is_relative_to(project/"Assets"):
            paths.append(path.relative_to(project).as_posix())
            if len(paths)>100:raise ValueError("Name a narrower model folder or exact asset path.")
    return sorted(paths)


def ensure_model_import(project, path, evidence):
    probe=f"return new {{ loaded = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>({json.dumps(path)}) != null }};"
    if run_editor_eval(project,probe,20).get("loaded"):return
    if not path.lower().endswith((".glb",".gltf")):
        raise ValueError("Model is not imported by Unity.")
    package="com.unity.cloud.gltfast"
    registered=f"return System.Array.Exists(UnityEditor.PackageManager.PackageInfo.GetAllRegisteredPackages(), p => p.name == {json.dumps(package)});"
    if not run_editor_eval(project,registered,20):
        pipeline(project,"editor","set_auto_tick","--enabled","true")
        # Package Manager owns dependency resolution; the live Editor pumps the request.
        run_editor_eval(project,f"""var request = UnityEditor.PackageManager.Client.Add({json.dumps(package)});
UnityEditor.EditorApplication.CallbackFunction poll = null;
poll = () => {{ if (!request.IsCompleted) return; UnityEditor.EditorApplication.update -= poll;
    UnityEditor.SessionState.SetString("ModuForge.GLTFImport", request.Status.ToString() + ":" + (request.Error == null ? "" : request.Error.message)); }};
UnityEditor.SessionState.EraseString("ModuForge.GLTFImport");
UnityEditor.EditorApplication.update += poll;
return true;""",20)
        deadline=time.monotonic()+min(180,remaining_time(180))
        while time.monotonic()<deadline:
            try:
                receipt=run_editor_eval(project,'return UnityEditor.SessionState.GetString("ModuForge.GLTFImport", "");',8)
                if isinstance(receipt,str) and receipt.startswith("Failure:"):raise RuntimeError(receipt)
                if run_editor_eval(project,registered,8):break
            except RuntimeError as error:raise ValueError(str(error)) from error
            except (ValueError,OSError,subprocess.SubprocessError):pass
            time.sleep(3)
        else:raise ValueError("glTFast package did not become available.")
    run_editor_eval(project,f"UnityEditor.AssetDatabase.ImportAsset({json.dumps(path)},UnityEditor.ImportAssetOptions.ForceSynchronousImport); return true;",90)
    wait_state(project,f"return UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>({json.dumps(path)}) != null && !UnityEditor.EditorApplication.isCompiling && !UnityEditor.EditorApplication.isUpdating;",timeout=60)



def render_model(project, evidence, label, path):
    render_paths=[str(evidence/f"{label}-{i}.png") for i in range(4)]
    code=f"var prefabPath = {json.dumps(path)};\nvar renderPaths = new string[] {{ "+", ".join(json.dumps(p) for p in render_paths)+" };\n"
    run_editor_eval(project,code+(TOOLS/"unity_prototype_render.cs").read_text(),90)
    if not all(Path(p).is_file() for p in render_paths):
        raise ValueError("Preview renders missing.")


def compare_heading(evidence, first, second):
    switch_model(MODEL)
    def facing(label):
        for index,front,rear in ((0,"negative_z","positive_z"),(3,"positive_x","negative_x")):
            name=f"{label}-{index}.png"
            response=ollama("chat",{"model":MODEL,"stream":False,"keep_alive":"5m","think":False,
                "options":{"temperature":0,"seed":42,"num_ctx":8192,"num_predict":300},
                "format":object_schema({"view":{"type":"string","enum":["front","rear","side","uncertain"]},"observations":{"type":"string"}}),
                "messages":[{"role":"user","images":[base64.b64encode((evidence/name).read_bytes()).decode()],
                    "content":"Analyze only this single vehicle render. Which end is directly facing the camera? "
                    "Front: white headlights, grille/hood and windshield. Rear: red or orange taillights, rear window, trunk/hatch and rear bumper/license plate. "
                    "Describe visible evidence before classifying front, rear, side or uncertain. Do not assume the vehicle faces the camera."}]})
            record_usage("replacement heading review",response)
            observation=json.loads(response["message"]["content"])
            atomic_json(evidence/f"heading-{label}-{index}.json",observation)
            if observation["view"] in ("front","rear"):
                return front if observation["view"]=="front" else rear
        raise ValueError("Visual heading could not be determined.")
    heading={"positive_z":0,"positive_x":90,"negative_z":180,"negative_x":270}
    source,candidate=facing(first),facing(second)
    review={"source_front":source,"candidate_front":candidate,"yaw":(heading[source]-heading[candidate])%360}
    atomic_json(evidence/f"heading-{second}.json",review)
    return review


def run_asset_replacement(project, brief, require_ready):
    if not re.search(r"\breplace\b.*\b(?:visual|mesh|model|geometry)\b", brief, re.I | re.S):
        return None
    if not re.search(r"\b(?:variant|asset replacement)\b", brief, re.I):
        return None
    evidence = new_evidence()
    start = time.monotonic()
    result = {"route": "asset_replacement", "verified": False, "stage": "preflight",
              "brief": brief, "project": str(project), "evidence": str(evidence)}
    settings = {"MODUFORGE_USAGE_JSONL": str(evidence/"usage.jsonl"),
                "MODUFORGE_TOOL_LEDGER": str(evidence/"tools.jsonl"),
                "MODUFORGE_WORKFLOW_DEADLINE": str(start+600),
                "MODUFORGE_WORKFLOW_TOKENS": "25000", "MODUFORGE_WORKFLOW_TOOLS": "100"}
    previous, initial_tokens, initial_tools = enter_child_budget(settings)
    def save(stage):
        result["stage"] = stage
        result["elapsed_seconds"] = round(time.monotonic()-start,3)
        result["observed_tokens"], result["observed_tool_calls"] = child_budget_usage(initial_tokens,initial_tools)
        atomic_json(evidence/"result.json",result)
    try:
        paths=list(dict.fromkeys(PATH.findall(brief)))
        existing=[p for p in paths if (project/p).is_file()]
        new=[p for p in paths if p not in existing]
        if len(existing) not in (2,3) or len(new)!=1 or not new[0].endswith(".prefab"):
            raise ValueError("Provide two existing model/prefab assets, an existing Play Mode fixture scene, and one unused variant prefab path.")
        if any(not (project/p).resolve().is_relative_to(project/"Assets") for p in paths):
            raise ValueError("Paths must remain in project Assets.")
        if (project/(new[0]+".meta")).exists() or not (project/new[0]).parent.is_dir():
            raise ValueError("Output must be an unused prefab path.")
        require_ready(project)
        save("planning")
        switch_model("qwen3:latest")
        models=[p for p in existing if not p.endswith(".unity")]
        scenes=[p for p in existing if p.endswith(".unity")]
        if len(models)==1:
            discovered=discover_models(project)
            result["discovered_models"]=discovered
            models+=discovered
        if len(models)<2 or len(scenes)!=1: raise ValueError("Expected source, a discovered replacement model and a test scene.")
        plan=structured_reply("Resolve the original gameplay prefab, the replacement visual asset and new output variant from the brief. Preserve the original and all gameplay. Choose only the provided paths.",
            brief,json.dumps({"existing":models,"output":new[0],"test_scene":scenes[0]}),
            object_schema({"source":{"type":"string","enum":models},"replacement":{"type":"string","enum":models}}),500)
        source,replacement=plan["source"],plan["replacement"]
        if source==replacement or source not in existing or replacement not in models or not source.endswith(".prefab"):
            raise ValueError("Original must be a distinct prefab.")
        result.update(plan=plan,prefab=new[0],scene=scenes[0])
        if replacement not in existing:existing.append(replacement)
        save("model_import")
        ensure_model_import(project,replacement,evidence)
        dependency_code="var paths = new string[] { "+", ".join(json.dumps(p) for p in existing)+" };\n"
        dependency_code+="return new { dependencies = UnityEditor.AssetDatabase.GetDependencies(paths,true) };"
        dependencies=run_editor_eval(project,dependency_code,30).get("dependencies")
        if not isinstance(dependencies,list):raise ValueError("Dependency inspection failed.")
        before=asset_fingerprints(project,existing+[p for p in dependencies if p.startswith("Assets/")])
        result["source_fingerprints"]=before
        header="".join(f"var {k} = {json.dumps(v)};\n" for k,v in {
            "sourcePath":source,"replacementPath":replacement,"outputPath":new[0]}.items())
        header+="var preserveProportions = "+str(bool(re.search(r"\b(?:proportions|uniform|aspect ratio)\b",brief,re.I))).lower()+";\n"
        oriented=bool(re.search(r"\b(?:forward orientation|heading|facing direction)\b",brief,re.I))
        header+="var orientationYaw = -1;\n"
        save("replacement")
        result["replacement"]=run_editor_eval(project,header+(TOOLS/"unity_urp_surface_material.cs").read_text()+(TOOLS/"unity_gltf_urp_material.cs").read_text()+(TOOLS/"unity_asset_replace.cs").read_text(),60)
        if not isinstance(result["replacement"],dict) or not result["replacement"].get("verified"):raise ValueError("Replacement failed.")
        save("saved_verification")
        result["saved"]=run_editor_eval(project,header+(TOOLS/"unity_urp_surface_material.cs").read_text()+(TOOLS/"unity_asset_replace_verify.cs").read_text(),45)
        if not isinstance(result["saved"],dict) or not result["saved"].get("verified"):raise ValueError("Saved variant verification failed: "+json.dumps(result["saved"]))
        save("visual_verification")
        render_model(project,evidence,"before",source)
        render_model(project,evidence,"after",new[0])
        if oriented:
            result["orientation"]=compare_heading(evidence,"before","after")
            yaw=result["orientation"]["yaw"]
            if yaw:
                for index in range(4):
                    (evidence/f"after-{index}.png").rename(evidence/f"unaligned-{index}.png")
                save("orientation_correction")
                result["orientation_correction"]=run_editor_eval(project,header+f"var correctionYaw = {yaw};\n"+(TOOLS/"unity_asset_replace_heading.cs").read_text(),45)
                if not result["orientation_correction"].get("verified"):raise ValueError("Heading correction failed.")
                result["saved"]=run_editor_eval(project,header+(TOOLS/"unity_urp_surface_material.cs").read_text()+(TOOLS/"unity_asset_replace_verify.cs").read_text(),45)
                if not result["saved"].get("verified"):raise ValueError("Corrected saved variant verification failed.")
                render_model(project,evidence,"after",new[0])
                result["heading_verified"]=compare_heading(evidence,"before","after")
                if result["heading_verified"]["yaw"]!=0:
                    raise ValueError("Rendered replacement heading differs from original.")
            else:
                result["heading_verified"]=result["orientation"]
        result["visual_review"]=visual_review(evidence, "Verify the visually upgraded asset described in this replacement request: "+brief, tuple(f"after-{i}.png" for i in range(4)))
        if not result["visual_review"].get("passed"):raise ValueError("Local visual review rejected replacement.")
        save("physics")
        variables=f"var sourcePath = {json.dumps(source)};\nvar variantPath = {json.dumps(new[0])};\nvar requireReference = true;\n"
        result["physics"]=play_probe(project,scenes[0],evidence.name,evidence,probe="unity_sculta_refinement_physics.cs",variables=variables)
        if not result["physics"].get("passed"):raise ValueError("Play Mode comparison failed.")
        verify_fingerprints(project,before)
        result.update(verified=True,sourcePreserved=True,residents=residency())
        save("complete")
    except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.SubprocessError) as error:
        result["reason"]=str(error)
        save(result["stage"])
    finally:
        for key,value in previous.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    return result
