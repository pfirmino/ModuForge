"""Verified Humanoid import, controller retargeting and gameplay-root replacement."""
import base64
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import time
import subprocess

from unity_command_error import run_editor_eval
from unity_m6_workflow import switch_model, residency
from unity_request_route import object_schema, structured_reply, record_usage
from unity_prototype_visual import MODEL, ollama
from unity_slice_workflow import play_probe
from unity_workflow_state import (asset_fingerprints, verify_fingerprints, atomic_json,
    new_evidence, enter_child_budget, child_budget_usage, record_tool)

TOOLS=Path(__file__).parent
SCENE=re.compile(r"\bAssets/[\w./-]+?\.unity\b",re.I)
CLIPS=("Idle","Walk","Run","Jump")


def named_model(path, brief):
    file=Path(path)
    tokens=re.findall(r"[A-Za-z0-9]{4,}",file.stem)
    folder=re.sub(r"characters?$","",file.parent.name,flags=re.I)
    if len(folder)>=4:tokens.append(folder)
    generic={"character","model","source","replacement","humanoid","mixamo","animation","rigged","asset"}
    words=re.findall(r"[A-Za-z0-9]{4,}",brief.casefold())
    for token in tokens:
        token=token.casefold()
        if token in generic:continue
        for word in words:
            if token==word or (min(len(token),len(word))>=5 and SequenceMatcher(None,token,word).ratio()>=.88):
                return True
    return False


def review_rig_poses(directory):
    switch_model(MODEL)
    keys=("complete_body","coherent_silhouette","plausible_pose","no_severe_deformation")
    envelope=ollama("chat",{"model":MODEL,"stream":False,"keep_alive":0,"think":False,
        "options":{"temperature":0,"seed":42,"num_ctx":12288,"num_predict":500},
        "format":object_schema({**{key:{"type":"boolean"} for key in keys},"observations":{"type":"string"}}),
        "messages":[{"role":"user","images":[base64.b64encode((directory/(name+".png")).read_bytes()).decode() for name in CLIPS],
            "content":"These are actual baked skeletal poses from the same imported humanoid in Idle, Walk, Run and Jump order. "
            "Check that the full character is visible, head torso arms and legs remain coherent, poses are plausible for the clips, and there are no severely stretched or detached body parts. "
            "The source may be untextured white or gray; that is acceptable. Do not require missing art textures. Report actual visible issues."}]})
    record_usage("humanoid pose vision review",envelope)
    review=json.loads(envelope["message"]["content"]);review["passed"]=all(review.get(k) is True for k in keys)
    atomic_json(directory/"visual-review.json",review)
    return review


def run_rig_replacement(project,brief,require_ready):
    if not re.search(r"\breplace\b",brief,re.I) or not re.search(r"\b(?:humanoid|rigged|mixamo|rig compatibility)\b",brief,re.I):
        return None
    evidence=new_evidence();start=time.monotonic()
    result={"route":"rig_replacement","verified":False,"stage":"preflight","project":str(project),"brief":brief,"evidence":str(evidence)}
    previous,tokens,calls=enter_child_budget({"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),
        "MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),"MODUFORGE_WORKFLOW_DEADLINE":str(start+900),
        "MODUFORGE_WORKFLOW_TOKENS":"30000","MODUFORGE_WORKFLOW_TOOLS":"180"})
    def save(stage):
        result["stage"]=stage;result["elapsed_seconds"]=round(time.monotonic()-start,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json",result)
    def code(values,filename):
        return "".join(f"var {k}={json.dumps(v)};\n" for k,v in values.items())+(TOOLS/filename).read_text()
    try:
        scenes=list(dict.fromkeys(SCENE.findall(brief)))
        existing=[p for p in scenes if (project/p).is_file()]
        outputs=[p for p in scenes if not (project/p).exists()]
        if len(existing)!=1 or len(outputs)!=2 or any(not (project/p).resolve().is_relative_to(project/"Assets") for p in scenes):
            raise ValueError("Provide an existing gameplay scene and two distinct unused rigged character scene paths.")
        if any((project/(p+".meta")).exists() or not (project/p).parent.is_dir() for p in outputs):
            raise ValueError("Scene output already reserved or parent folder missing.")
        folder=str(Path(outputs[-1]).with_suffix(""))+"-Rig"
        if (project/folder).exists():raise ValueError("Rig output folder occupied.")
        require_ready(project)
        record_tool("filesystem.rig-discovery")
        files=sorted(p.relative_to(project).as_posix() for p in (project/"Assets").rglob("*.fbx") if p.resolve().is_relative_to(project/"Assets"))
        if not files or len(files)>300:raise ValueError("Specify a narrower character source folder.")
        # Inspect actual imported mesh-bearing FBXs without relying on naming alone.
        inspect="var paths=new string[]{"+",".join(json.dumps(p) for p in files)+"};\n"+"""
var rows=new System.Collections.Generic.List<object>();
foreach(var path in paths)
{
    var model=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
    if(model==null)continue;
    var skins=model.GetComponentsInChildren<UnityEngine.SkinnedMeshRenderer>(true);
    var clips=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(System.Linq.Enumerable.Where(System.Linq.Enumerable.OfType<UnityEngine.AnimationClip>(UnityEditor.AssetDatabase.LoadAllAssetsAtPath(path)),c=>!c.name.StartsWith("__preview__")),c=>new{name=c.name,length=c.length}));
    rows.Add(new{path,skinCount=skins.Length,clips});
}
return new{rows};
"""
        rows=run_editor_eval(project,inspect,50)["rows"]
        models=[r["path"] for r in rows if r["skinCount"]>0]
        models=[p for p in models if named_model(p,brief)]
        if len(models)<2:raise ValueError("Two distinct, explicitly named skinned character model assets are required.")
        result["discovered"]=rows
        root_code=f"var path={json.dumps(existing[0])};\n"+"""
var scene=UnityEngine.SceneManagement.SceneManager.GetSceneByPath(path);
var previous=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
bool opened=!scene.isLoaded;
if(opened)scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path,UnityEditor.SceneManagement.OpenSceneMode.Additive);
try{
if(scene.isDirty)throw new System.InvalidOperationException("Save the source scene first.");
return new{roots=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(System.Array.FindAll(scene.GetRootGameObjects(),g=>g.GetComponent<UnityEngine.CharacterController>()!=null),g=>g.name))};
}finally{if(opened)UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);if(previous.isLoaded)UnityEditor.SceneManagement.EditorSceneManager.SetActiveScene(previous);}
"""
        roots=run_editor_eval(project,root_code,30)["roots"]
        if not roots:raise ValueError("No gameplay root with CharacterController in source scene.")
        result["gameplay_roots"]=roots
        save("planning");switch_model("qwen3:latest")
        feedback=""
        for attempt in range(3):
            plan=structured_reply("Select the original character model and distinct replacement rigged model by user names. "
                "Use the first supplied output as source-character scene and the second as replaced-character scene. "
                "Use the exact gameplay root name (one GameObject name without slash). Choose only discovered skinned assets.",
                brief,json.dumps({"models":models,"source_scene":outputs[0],"replacement_scene":outputs[1],"root_names":roots,"prior_feedback":feedback}),
                object_schema({"source":{"type":"string","enum":models},"replacement":{"type":"string","enum":models},
                    "source_scene":{"type":"string","enum":[outputs[0]]},"replacement_scene":{"type":"string","enum":[outputs[1]]},"target":{"type":"string","enum":roots}}),700,seed=42+attempt)
            atomic_json(evidence/f"plan-{attempt+1}.json",plan)
            plan["target"]=plan["target"].strip().lstrip("/")
            if plan["source"]!=plan["replacement"] and named_model(plan["source"],brief) and named_model(plan["replacement"],brief) and plan["source_scene"]==outputs[0] and plan["replacement_scene"]==outputs[1] and plan["target"] in roots:
                break
            feedback="Character and output roles must be distinct and explicitly named in the brief: "+json.dumps(plan)
        else:
            raise ValueError(feedback)
        source_folder=str(Path(plan["source"]).parent)+"/"
        candidates=[r["path"] for r in rows if r["path"].startswith(source_folder) and r["skinCount"]==0 and any(c["length"]>.1 for c in r["clips"])]
        if len(candidates)<4:raise ValueError("Source lacks discoverable animation clips.")
        clip_plan=structured_reply("Choose the exact source-character animation-only FBX for each named state. Idle uses idle, Walk uses walking, Run uses running, Jump uses jump. Preserve the source animation set when replacing the character.",brief,json.dumps({"available":candidates}),object_schema({name:{"type":"string","enum":candidates} for name in CLIPS}),600)
        for name,word in {"Idle":"idle","Walk":"walk","Run":"run","Jump":"jump"}.items():
            if word not in Path(clip_plan[name]).stem.lower() or "strafe" in Path(clip_plan[name]).stem.lower():
                raise ValueError("Selected animation is incompatible with "+name)
        result.update(plan=plan,clip_plan=clip_plan,output_folder=folder)
        inputs=existing+[plan["source"],plan["replacement"],*clip_plan.values()]
        deps=run_editor_eval(project,"var paths=new string[]{"+",".join(json.dumps(p) for p in inputs)+"};\nreturn new{dependencies=UnityEditor.AssetDatabase.GetDependencies(paths,true)};",30)["dependencies"]
        fingerprints=asset_fingerprints(project,inputs+[p for p in deps if p.startswith("Assets/")])
        result["source_fingerprints"]=fingerprints
        save("humanoid_import")
        imported=run_editor_eval(project,code({"sourceModel":plan["source"],"replacementModel":plan["replacement"],
            "outputFolder":folder,"clipPaths":json.dumps(clip_plan)},"unity_rig_import.cs"),180)
        result["imported"]=imported
        if not isinstance(imported,dict) or not imported.get("verified"):raise ValueError("Humanoid import verification failed.")
        controller=imported["controllerPath"]
        for label,source_scene,output,model in [
            ("source",existing[0],plan["source_scene"],imported["source"]),
            ("replacement",plan["source_scene"],plan["replacement_scene"],imported["candidate"])]:
            values={"sourceScene":source_scene,"outputScene":output,"modelPath":model,"controllerPath":controller,"targetName":plan["target"]}
            save(label+"_assembly")
            result[label+"_assembly"]=run_editor_eval(project,code(values,"unity_rig_assemble.cs"),60)
            if not result[label+"_assembly"].get("verified"):raise ValueError("Rig scene assembly failed.")
            result[label+"_saved"]=run_editor_eval(project,code(values,"unity_rig_verify.cs"),45)
            if not result[label+"_saved"].get("verified"):raise ValueError("Rig scene saved compatibility failed.")
            # Preserve all existing gameplay references; the known locomotion animator is remapped to the new Avatar.
            if label=="replacement":
                first=result["source_saved"];second=result["replacement_saved"]
                for key in ("types","position","capsuleHeight","capsuleRadius"):
                    if first[key]!=second[key]:raise ValueError("Gameplay state changed: "+key)
                if [r for r in first["refs"] if not r.startswith("HumanoidLocomotionAnimator.animator=")]!=[r for r in second["refs"] if not r.startswith("HumanoidLocomotionAnimator.animator=")]:
                    raise ValueError("Gameplay reference mapping changed.")
            save(label+"_animation")
            folder_ev=evidence/label;folder_ev.mkdir()
            variables=f"var targetName={json.dumps(plan['target'])};\nvar renderPath={json.dumps(str(folder_ev/'character.png'))};\n"
            result[label+"_animation"]=play_probe(project,output,evidence.name+"-"+label,folder_ev,probe="unity_rig_play_probe.cs",variables=variables,receipt_timeout=45)
            if not result[label+"_animation"].get("passed"):raise ValueError("Actual humanoid animation failed: "+json.dumps(result[label+"_animation"]))
            save(label+"_visual")
            result[label+"_visual"]=review_rig_poses(folder_ev)
            if not result[label+"_visual"]["passed"]:raise ValueError("Local rig pose review failed: "+json.dumps(result[label+"_visual"]))
        save("gameplay")
        gameplay=evidence/"gameplay";gameplay.mkdir()
        result["gameplay"]=play_probe(project,plan["replacement_scene"],evidence.name+"-game",gameplay,probe="unity_m4_play_probe.cs",variables="var twoD=false;\n",receipt_timeout=60)
        if not result["gameplay"].get("passed") or not {"Idle","Run","Jump"}<=set(result["gameplay"].get("rigStates",[])):
            raise ValueError("Final gameplay and locomotion animation verification failed: "+json.dumps(result["gameplay"]))
        verify_fingerprints(project,fingerprints)
        result.update(verified=True,sourcePreserved=True,residents=residency(),scene=plan["replacement_scene"]);save("complete")
    except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.SubprocessError) as error:
        result["reason"]=str(error);save(result["stage"])
    finally:
        for key,value in previous.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    return result
