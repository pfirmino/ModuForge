"""Sequential local geometry-to-lit-environment handoff."""
import json
from pathlib import Path
import re
import time

from unity_environment_scene import run_environment_scene, SCENE
from unity_sculta_import import PREFAB
from unity_sculta_workflow import run_sculta_workflow,supported
from unity_workflow_state import atomic_json,new_evidence,asset_fingerprints,verify_fingerprints


def run_sculta_composite(project,brief):
    # Explicit ordered natural-language phases preserve the original task constraints.
    split=re.split(r"\bthen\b",brief,maxsplit=1,flags=re.I)
    if len(split)!=2 or not supported(split[0]) or not SCENE.search(split[1]) or not re.search(r"\b(?:create|assemble|build)\b.*\bscene\b",split[1],re.I|re.S):
        return None
    generated=list(dict.fromkeys(PREFAB.findall(split[0])))
    scenes=list(dict.fromkeys(SCENE.findall(split[1])))
    if len(generated)!=1 or len(scenes)!=1:
        return {"route":"sculta_composite","verified":False,"stage":"preflight","reason":"Specify one generated prefab and one new environment scene."}
    prefab,scene=generated[0],scenes[0]
    if Path(prefab).stem.casefold() not in split[1].casefold():
        return {"route":"sculta_composite","verified":False,"stage":"preflight","reason":"The scene phase must name the verified generated prefab as an input."}
    evidence=new_evidence()
    result={"route":"sculta_composite","verified":False,"stage":"preflight","brief":brief,"prefab":prefab,"scene":scene,"evidence":str(evidence),"stages":[]}
    start=time.monotonic()
    def save():
        result["elapsed_seconds"]=round(time.monotonic()-start,3)
        result["observed_tokens"]=sum(item.get("observed_tokens",0) for item in result["stages"])
        result["observed_tool_calls"]=sum(item.get("observed_tool_calls",0) for item in result["stages"])
        atomic_json(evidence/"result.json",result)
    try:
        for path in (prefab,scene):
            file=project/path
            if ".." in Path(path).parts or not file.resolve().is_relative_to(project/"Assets") or file.exists() or not file.parent.is_dir():
                raise ValueError("Both new outputs must be unoccupied and under Assets.")
        result["stage"]="modeling"
        save()
        geometry=run_sculta_workflow(split[0].strip(' "\n'))
        result["stages"].append(geometry)
        if not geometry.get("verified") or geometry.get("unity",{}).get("prefab")!=prefab:
            raise ValueError("Modeling/import handoff failed: "+str(geometry.get("reason")))
        fingerprint=asset_fingerprints(project,[prefab])
        result["stage"]="scene_assembly"
        save()
        environment=run_environment_scene(project,split[1].strip(' "\n'))
        if environment is None:
            raise ValueError("The scene phase must request a supported URP environment scene.")
        result["stages"].append(environment)
        if not environment.get("verified"):
            raise ValueError("Environment handoff failed: "+str(environment.get("reason")))
        verify_fingerprints(project,fingerprint)
        result.update(verified=True,stage="complete",generatedPrefabPreserved=True)
    except (ValueError,KeyError,TypeError,OSError) as error:
        result["reason"]=str(error)
    finally:
        save()
    return result
