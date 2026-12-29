"""Checkpointed mixed game orchestration using the existing design, Sculta and M6 capabilities."""
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time

from unity_command_error import run_editor_eval
from unity_design_workflow import run_design_workflow, require_supported_design
from unity_game_design import check_design
from unity_project_kickoff import kickoff
from unity_m6_workflow import plan_workflow, switch_model, residency
from unity_m6_mixed import plan_specialists, execute_specialist, REQUIRED
from unity_module_contract import verify_contract
from unity_request_route import object_schema, structured_reply
from unity_sculta_workflow import run_sculta_workflow, explicit_dimensions
from unity_scene_tools import scene_code
from unity_slice_workflow import play_probe
from unity_workflow_state import (asset_fingerprints, atomic_json, existing_evidence, new_evidence,
    usage_total, verify_fingerprints, workflow_lock, tool_total, record_tool, remaining_time, check_token_budget)

RESUME = re.compile(r'^\s*["\']?resume M7 (?:integrated )?workflow (m6-[a-z0-9_]{8})[.!]?["\']?\s*$',re.I)
REQUEST = re.compile(r"\bM7\b.*\b(?:integrated|orchestration|mixed)\b",re.I|re.S)
PATH = re.compile(r"\bAssets/[\w./-]+?\.(?:unity|prefab|cs)\b",re.I)
PAUSE = re.compile(r"\bpause after (?:the )?(sculta|planning)\b",re.I)
BUDGET_TOOL = re.compile(r"\b(?:maximum|limit|budget(?: of)?)\s+(\d+)\s+tool calls?\b",re.I)
APPROVAL = re.compile(r"\b(?:approved design|design is approved|approved game design)\b",re.I)
CAPABILITIES = ("design","discovery","sculta","programming","assembly","sound","particles","material","shader","animation","hud","presentation","runtime")
PLAN_SCHEMA=object_schema({
    "capabilities":{"type":"array","minItems":6,"maxItems":len(CAPABILITIES),"items":{"type":"string","enum":list(CAPABILITIES)}},
    "geometry_description":{"type":"string"},
    "follow_brief":{"type":"string"},
    "specialist_brief":{"type":"string"},
    "lighting":{"type":"string","enum":["warm","neutral","none"]},
    "postprocessing":{"type":"boolean"},
})


def supports(brief):
    return bool(REQUEST.search(brief) and re.search(r"\b(?:game|playable)\b",brief,re.I) and re.search(r"\bsculta\b",brief,re.I))


def output_paths(brief):
    paths=list(dict.fromkeys(PATH.findall(brief)))
    result={}
    for suffix in ("unity","prefab","cs"):
        values=[v for v in paths if v.lower().endswith("."+suffix)]
        if len(values)!=1:
            raise ValueError("Provide exactly one game scene, Sculta prefab and new C# asset path for this mixed prototype.")
        result[suffix]=values[0]
    return result


def plan_m7(project, brief, answers, outputs, evidence):
    # Labeled game-design decisions stay with the game-design specialist.
    technical = re.split(r"^\s*(?:dimension|perspective|genre|core loop|gameplay|variants?|player|goal|objectives|interactions|feedback|rules|outcomes|progression|buffs|debuffs|juice|accessibility)\s*:",brief,maxsplit=1,flags=re.I|re.M)[0]
    requested={kind for kind,pattern in REQUIRED.items() if re.search(pattern,technical,re.I)}
    # The game's own approved HUD is provided by the design workflow.
    requested.discard("hud")
    required={"design","discovery","sculta","programming","assembly","runtime"}|requested
    if re.search(r"\b(?:lighting|directional light|postprocessing|post-processing|vignette)\b",technical,re.I):
        required.add("presentation")
    feedback=""
    for attempt in range(3):
        proposal=structured_reply(
            "You coordinate a supported playable side-view game with a Sculta-authored background actor that follows a stationary target, a compiled standalone follow component and optional scene specialists. "
            "Choose every needed capability from the schema. Extract the exact visual geometry description including original physical dimensions and palette, follower and target names, coordinates, speed, stopping distance and serialized field, "
            "and the requested supplemental effects and any extra primitive roots. Keep game-design labels separate from supplemental tasks. "
            "Do not invent new objectives, assets, roles or exact command sequences. The controller builds dependencies and verifies receipts. Return no prose outside the schema.",
            technical,json.dumps({"outputs":outputs,"required_capabilities":sorted(required),"prior_feedback":feedback}),
            PLAN_SCHEMA,1800,timeout=120,seed=42+attempt)
        atomic_json(evidence/f"proposal-{attempt+1}.json",proposal)
        try:
            if set(proposal["capabilities"])!=required or len(proposal["capabilities"])!=len(required):
                raise ValueError("Capability coverage differs from requested work: "+str(sorted(required)))
            if explicit_dimensions(proposal["geometry_description"])!=explicit_dimensions(technical):
                raise ValueError("Preserve the explicit Sculta prop dimensions.")
            movement=technical+" The named Sculta background prototype is the follower. Extract the explicitly requested stationary target and serialized field."
            # Follow planner receives just the extracted follower dependency, not the game player's unrelated motion.
            follow=plan_workflow(movement,feedback,project)
            atomic_json(evidence/f"follow-{attempt+1}.json",follow)
            if follow["scene"]!=outputs["unity"] or follow["script"]!=outputs["cs"]:
                raise ValueError("Follow plan changed the requested output paths.")
            if not all(follow[k].casefold() in technical.casefold() for k in ("prototype","target","reference_field")):
                raise ValueError("Preserve explicitly requested follower, target and reference field: "+json.dumps({k:follow[k] for k in ("prototype","target","reference_field")}))
            if abs(follow["position"][2])<1.0 or abs(follow["target_position"][2])<1.0:
                raise ValueError("The background 3D actor and target must be separated from the 2D gameplay plane.")
            extras=plan_specialists(project,technical,follow,required=requested,all_materials=True) if requested else []
            atomic_json(evidence/f"specialists-{attempt+1}.json",extras)
            actual={p["kind"] for p in extras if p["kind"]!="primitive"}
            if actual!=requested:
                raise ValueError("Supplemental specialist coverage differs from requested work.")
            # Explicit fixture values are preserved by the specialized planners.
            prop=proposal["geometry_description"]
            if follow["prototype"].casefold() not in prop.casefold():
                prop=follow["prototype"]+". "+prop
            sculta_brief=f"Create a Sculta environment prop {prop}. Export verified mesh and preview. Import as {outputs['prefab']} using active URP Lit. Verify local visual review and saved prefab. Preserve existing assets."
            return {"capabilities":proposal["capabilities"],"follow":follow,"specialists":extras,
                    "sculta_brief":sculta_brief,"lighting":proposal["lighting"],"postprocessing":proposal["postprocessing"]}
        except (KeyError,TypeError,ValueError) as error:
            feedback=str(error)
            if attempt==2:raise
    raise ValueError("No viable mixed dependency plan.")


def run_m7_workflow(project,brief,context,*,approval,asset_path,require_ready,program):
    resume=RESUME.fullmatch(brief)
    if not resume and not supports(brief):return None
    evidence=existing_evidence(resume[1]) if resume else new_evidence()
    previous=json.loads((evidence/"result.json").read_text()) if resume else None
    if previous and (previous.get("route")!="m7_workflow" or previous.get("project")!=str(project)):
        return {"route":"m7_workflow","verified":False,"stage":"preflight","reason":"Checkpoint belongs to a different workflow or project.","evidence":str(evidence)}
    if previous and previous.get("verified"):return previous
    if previous:
        if not previous.get("paused") or previous.get("resume_count",0)>=1:
            return {"route":"m7_workflow","verified":False,"stage":"preflight","reason":"Only a verified pause boundary may be resumed once.","evidence":str(evidence)}
        try:verify_fingerprints(project,previous.get("asset_fingerprints",{}))
        except ValueError as error:return {"route":"m7_workflow","verified":False,"stage":"preflight","reason":str(error),"evidence":str(evidence)}
        brief=previous["brief"]
        result=previous
        result.pop("paused",None); result.pop("reason",None)
        result["resume_count"]=result.get("resume_count",0)+1
    else:
        result={"route":"m7_workflow","verified":False,"stage":"preflight","brief":brief,"project":str(project),
                "evidence":str(evidence),"checkpoint":evidence.name,"stages":[],"asset_fingerprints":{},
                "budget":{"seconds":1800,"tokens":120000,"tool_calls":600,"max_stages":30}}
        requested=BUDGET_TOOL.search(brief)
        if requested: result["budget"]["tool_calls"]=max(1,min(600,int(requested[1])))
    started=time.monotonic()-result.get("elapsed_seconds",0)
    settings={"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),"MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),
              "MODUFORGE_WORKFLOW_DEADLINE":str(started+result["budget"]["seconds"]),
              "MODUFORGE_WORKFLOW_TOKENS":str(result["budget"]["tokens"]),
              "MODUFORGE_WORKFLOW_TOOLS":str(result["budget"]["tool_calls"])}
    old={key:os.environ.get(key) for key in settings};os.environ.update(settings)
    def checkpoint():
        result["elapsed_seconds"]=round(time.monotonic()-started,3)
        result["observed_tokens"],result["usage_records"]=usage_total(evidence/"usage.jsonl")
        result["observed_tool_calls"]=tool_total()
        atomic_json(evidence/"result.json",result)
    def fingerprints():
        paths=set(result.get("outputs",{}).values())
        for path in list(paths):
            if path.endswith(".prefab"):
                folder=project/(Path(path).with_suffix("").as_posix()+"-Geometry")
                if folder.is_dir():paths.update(p.relative_to(project).as_posix() for p in folder.rglob("*") if p.is_file() and not p.name.endswith(".meta"))
            if path.endswith(".unity"):
                paths.add(Path(path).with_name(Path(path).stem+"-Panel.asset").as_posix())
                paths.add(Path(path).with_suffix("").as_posix()+"-M7Volume.asset")
        for row in result["stages"]:
            saved=row.get("receipt",{}).get("saved",{})
            for key in ("asset","prefab"):
                if saved.get(key):paths.add(saved[key])
        result["asset_fingerprints"]=asset_fingerprints(project,paths)
    def budget():
        check_token_budget();remaining_time(1)
        if tool_total()>=result["budget"]["tool_calls"] or len(result["stages"])>=result["budget"]["max_stages"]:
            raise ValueError("M7 cumulative tool/stage budget exhausted.")
    class Paused(Exception):pass
    def stage(name,role,action,model=None,depends=()):
        existing=next((row for row in result["stages"] if row["stage"]==name),None)
        if existing and existing["status"]=="passed":return existing["receipt"]
        if existing:raise ValueError("Cannot repeat an uncertain mutation.")
        passed={row["stage"] for row in result["stages"] if row["status"]=="passed"}
        if not set(depends)<=passed:raise ValueError("Unverified dependency blocked "+name)
        result["stage"]=name;checkpoint();budget()
        row={"stage":name,"role":role,"model":model,"depends_on":list(depends),"status":"running"}
        result["stages"].append(row);checkpoint()
        start=time.monotonic()
        try:
            row["resident_before"]=switch_model(model) if model else residency()
            receipt=action()
            row["receipt"]=receipt
            row["resident_after"]=residency()
            if len(row["resident_after"])>1:raise ValueError("Multiple resident local models detected.")
            if receipt.get("verified") is not True:raise ValueError(receipt.get("reason",f"{name} verification failed."))
            row.update(status="passed",elapsed_seconds=round(time.monotonic()-start,3))
            fingerprints();checkpoint();budget()
            pause=PAUSE.search(brief)
            if pause and not resume and pause[1].lower()==name:
                result["paused"]=True;checkpoint();raise Paused()
            return receipt
        except Paused:raise
        except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as error:
            row.update(status="failed",reason=str(error),elapsed_seconds=round(time.monotonic()-start,3))
            checkpoint();raise
    try:
        require_ready(project)
        if previous:
            outputs=result["outputs"];answers=result["approved_design"]
        else:
            outputs=output_paths(brief)
            for path in outputs.values():
                target=project/path
                if ".." in Path(path).parts or not target.resolve().is_relative_to(project/"Assets") or target.exists():
                    raise ValueError("Choose unused game scene, prefab and C# outputs.")
            if approval:
                from unity_design_workflow import approved_answers
                answers=approved_answers(approval)
            else:
                resolved=kickoff(brief,context)
                if not resolved or not resolved["ready"] or not APPROVAL.search(brief):
                    raise ValueError("Complete and explicitly approve the mandatory game-design foundation before M7 integration.")
                answers=resolved["answers"]
            require_supported_design(answers)
            result["outputs"]=outputs;result["approved_design"]=answers
        checkpoint()
        plan=stage("planning","Qwen3 dependency orchestration",
                   lambda:{"verified":True,"plan":plan_m7(project,brief,answers,outputs,evidence)},"qwen3:latest")["plan"]
        result["plan"]=plan;checkpoint()
        sculta=stage("sculta","local geometry, materials and Qwen-VL",
                     lambda:run_sculta_workflow(plan["sculta_brief"]),"qwen3:latest",("planning",))
        if sculta.get("unity",{}).get("prefab")!=outputs["prefab"]:
            raise ValueError("Sculta handoff did not provide the planned prefab.")
        design=stage("design","approved game-design and reusable gameplay assembly",
                     lambda:run_design_workflow(project,"Implement approved game design in "+outputs["unity"],None,inline_answers=answers),
                     "qwen3:latest",("planning",))
        follow=plan["follow"];scene=outputs["unity"]
        def ensure_scene():
            return run_editor_eval(project,f"var targetPath={json.dumps(scene)};\n"+"""
var scene=UnityEngine.SceneManagement.SceneManager.GetSceneByPath(targetPath);
if(!scene.isLoaded)
{
    for(int i=0;i<UnityEngine.SceneManagement.SceneManager.sceneCount;i++)
        if(UnityEngine.SceneManagement.SceneManager.GetSceneAt(i).isDirty)
            throw new System.InvalidOperationException("Save existing scene edits before switching.");
    scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(targetPath);
}
if(scene.isDirty)throw new System.InvalidOperationException("Target scene is not saved.");
return new { verified=scene.isLoaded,scene=scene.path };
""",30)
        def placement():
            ensure_scene()
            return run_editor_eval(project,scene_code("instantiate_prefab",{
                "scene":scene,"prefab":outputs["prefab"],"name":follow["prototype"],"position":follow["position"]},project,asset_path),30)
        stage("placement","assembly",placement,None,("sculta","design"))
        def author():
            return program(project,follow,evidence,min(900,int(remaining_time(900))))
        script=stage("programming","Qwen3-Coder",author,"qwen3-coder:latest",("planning",))
        if script["published_script"]!=outputs["cs"]:raise ValueError("Programmer handoff differs from approved script.")
        def assembly():
            ensure_scene()
            target=run_editor_eval(project,scene_code("create_primitive",{"scene":scene,"name":follow["target"],
                "shape":follow["target_shape"],"position":follow["target_position"],"scale":[.5,.5,.5]},project,asset_path),30)
            if not target.get("verified"):return target
            return run_editor_eval(project,scene_code("attach_and_wire",{"scene":scene,"owner":"/"+follow["prototype"],
                "reference":"/"+follow["target"],"script":outputs["cs"],"field":follow["reference_field"],"reference_type":"GameObject"},project,asset_path),30)
        stage("assembly","assembly and Inspector wiring",assembly,"qwen3:latest",("placement","programming"))
        if "presentation" in plan["capabilities"]:
            header=f"var scenePath = {json.dumps(scene)};\nvar lighting = {json.dumps(plan['lighting'])};\nvar postprocess = {str(plan['postprocessing']).lower()};\n"
            def presentation():
                ensure_scene()
                return run_editor_eval(project,header+Path(__file__).with_name("unity_m7_presentation.cs").read_text(),60)
            stage("presentation","URP scene lighting and Volume",presentation,None,("assembly",))
        for item in plan["specialists"]:
            deps=tuple(d if d=="assembly" else "specialist:"+d for d in item["depends_on"])
            if "presentation" in plan["capabilities"] and item["kind"] in {"material","shader","particles"}:
                deps += ("presentation",)
            def specialist(item=item):
                ensure_scene()
                return execute_specialist(project,scene,item,asset_path,evidence)
            stage("specialist:"+item["id"],item["kind"],specialist,None,deps)
        all_dependencies=tuple(row["stage"] for row in result["stages"] if row["stage"] not in ("runtime","gameplay"))
        def follow_runtime():
            header=f"var planJson = {json.dumps(json.dumps(follow))};\n"
            saved=run_editor_eval(project,header+Path(__file__).with_name("unity_m6_saved_probe.cs").read_text(),30)
            if not saved.get("verified"):return saved
            directory=evidence/"follow-runtime";directory.mkdir(exist_ok=True)
            runtime=play_probe(project,scene,evidence.name+"-follow",directory,probe="unity_m6_follow_probe.cs",variables=header,receipt_timeout=45)
            return {"verified":runtime.get("passed") is True,"saved":saved,"runtime":runtime}
        stage("runtime","follow gameplay runtime verifier",follow_runtime,None,all_dependencies)
        def game_runtime():
            source=Path(design["evidence"])
            contract=json.loads((source/"contract.json").read_text())
            params=json.loads((source/"plan.json").read_text())
            expected=json.loads((source/"expected.json").read_text())
            expected["roots"].extend([follow["prototype"],follow["target"]])
            expected["roots"].extend(item["target"] for item in plan["specialists"] if item["kind"] in ("primitive","hud"))
            if "presentation" in plan["capabilities"]:
                if plan["lighting"]!="none":expected["roots"].append("M7 Key Light")
                if plan["postprocessing"]:expected["roots"].append("M7 Visual Volume")
            atomic_json(evidence/"final-expected.json",expected)
            saved=verify_contract(project,evidence/"final-expected.json")
            atomic_json(evidence/"final-saved.json",saved)
            if not saved.get("passed"):return {"verified":False,"reason":"Final mixed-scene saved game contract failed.","saved":saved}
            directory=evidence/"game-runtime";directory.mkdir(exist_ok=True)
            variables=f"var designPlan = Newtonsoft.Json.Linq.JObject.Parse({json.dumps(json.dumps(params))});\n"
            runtime=play_probe(project,scene,evidence.name+"-game",directory,probe="unity_design_play_probe.cs",variables=variables,receipt_timeout=60)
            runtime["scene"]=scene;atomic_json(directory/"runtime.json",runtime)
            coverage=check_design(project,contract,{r["id"]:str(directory/"runtime.json") for r in contract["requirements"]},evidence_roots=[evidence])
            atomic_json(directory/"coverage.json",coverage)
            return {"verified":runtime.get("passed") is True and coverage["implementation_verified"],"coverage":coverage,"runtime":runtime,
                    "saved_checks":len(saved.get("checks",{}))}
        final=stage("gameplay","independent final game-design runtime verifier",game_runtime,None,("runtime",))
        result.update(verified=True,stage="complete",scene=scene,requirements_passed=sum(r["status"]=="passed" for r in final["coverage"]["requirements"]))
    except Paused:
        result["reason"]="Paused at verified checkpoint. Resume M7 integrated workflow "+evidence.name
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as error:
        result["reason"]=str(error)
    finally:
        checkpoint()
        for key,value in old.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    return result
