"""Bounded scene-instance and shared-prefab sprite/texture operations."""
import json
import os
from pathlib import Path
import re
import time
import subprocess

from unity_command_error import run_editor_eval
from unity_m6_workflow import switch_model
from unity_request_route import object_schema, structured_reply
from unity_slice_workflow import play_probe
from unity_workflow_state import (asset_fingerprints, verify_fingerprints, atomic_json,
    new_evidence, enter_child_budget, child_budget_usage, restore_scope)

PATH=re.compile(r"\bAssets/[\w./-]+?\.(?:unity|prefab|png|jpg|asset)\b",re.I)
TOOLS=Path(__file__).parent
MAPS=["_BaseMap","_BumpMap","_MetallicGlossMap","_OcclusionMap","_EmissionMap"]
MAP_PATTERNS={"_BaseMap":r"\b(?:base[ -]colou?r|albedo|diffuse)\b","_BumpMap":r"\bnormal[ -]map\b",
              "_MetallicGlossMap":r"\b(?:metallic|smoothness|roughness)[ -]map\b",
              "_OcclusionMap":r"\bocclusion[ -]map\b","_EmissionMap":r"\bemission[ -]map\b"}


def requested_property(brief):
    # Only the requested action, before preservation constraints, defines the map.
    action=re.split(r"\b(?:preserve|retain|keep|without changing)\b",brief,maxsplit=1,flags=re.I)[0]
    values=[key for key,pattern in MAP_PATTERNS.items() if re.search(pattern,action,re.I)]
    if len(values)>1:raise ValueError("Specify one texture map per replacement.")
    return values[0] if values else None


def supports_visual_swap(brief):
    match=re.search(r"\breplace\b",brief,re.I)
    if not match:return False
    action=re.split(r"\b(?:with|using|preserve|keep|retain)\b",brief[match.end():],maxsplit=1,flags=re.I)[0]
    return bool(re.search(r"\b(?:sprite|texture|material map)\b",action,re.I) or
                re.search(r"\bverified replacement variant\b",brief,re.I))


def run_visual_swap(project,brief,require_ready):
    mesh_scope=bool(re.search(r"\breplace\b.*\bverified replacement variant\b",brief,re.I|re.S))
    if not supports_visual_swap(brief):return None
    evidence=new_evidence()
    started=time.monotonic()
    result={"route":"visual_swap","verified":False,"stage":"preflight","project":str(project),"brief":brief,"evidence":str(evidence)}
    previous,tokens,calls=enter_child_budget({
        "MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),"MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),
        "MODUFORGE_WORKFLOW_DEADLINE":str(started+600),"MODUFORGE_WORKFLOW_TOKENS":"20000","MODUFORGE_WORKFLOW_TOOLS":"100"})
    def save(stage):
        result["stage"]=stage
        result["elapsed_seconds"]=round(time.monotonic()-started,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json",result)
    backup=None
    try:
        paths=list(dict.fromkeys(PATH.findall(brief)))
        if any(not (project/p).resolve().is_relative_to(project/"Assets") for p in paths):
            raise ValueError("Paths must be inside Assets.")
        scenes=[p for p in paths if p.endswith(".unity") and (project/p).is_file()]
        outputs=[p for p in paths if p.endswith(".unity") and not (project/p).exists()]
        prefabs=[p for p in paths if p.endswith(".prefab") and (project/p).is_file()]
        replacements=[p for p in paths if p.endswith((".png",".jpg",".asset")) and (project/p).is_file()]
        shared=bool(re.search(r"\bshared prefab\b",brief,re.I))
        if mesh_scope:
            if len(prefabs)!=(2 if shared else 1) or replacements:
                raise ValueError("Provide the verified replacement variant and, for shared scope, its destination prefab.")
            # The scope model is resolved from the actual scene prefab links below.
            replacements=[prefabs[-1]]
        if len(scenes)!=1 or len(replacements)!=1 or (shared and (len(prefabs)!=(2 if mesh_scope else 1) or outputs)) or (not shared and (len(outputs)!=1 or len(prefabs)!=(1 if mesh_scope else 0))):
            raise ValueError("Provide one existing fixture scene and replacement asset; choose an unused scene copy or explicitly authorize an existing shared prefab.")
        scene=scenes[0];replacement=replacements[0];prefab=prefabs[0] if shared else ""
        output=scene if shared else outputs[0]
        scope="shared" if shared else "instance"
        folder=str(Path(prefab if shared else output).with_suffix(""))+"-Visual"+("-"+evidence.name if shared else "")
        if (project/folder).exists() or (project/(folder+".meta")).exists():raise ValueError("Replacement output folder occupied.")
        if not shared and (project/(output+".meta")).exists():raise ValueError("Output scene path already reserved.")
        require_ready(project)
        # Discover the real root names and prefab relationships from the saved scene.
        read=f"var path={json.dumps(scene)};\n"+"""
var current=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var scene=UnityEngine.SceneManagement.SceneManager.GetSceneByPath(path);
bool opened=!scene.isLoaded;
if(opened)scene=UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path,UnityEditor.SceneManagement.OpenSceneMode.Additive);
try {
if(scene.isDirty)throw new System.InvalidOperationException("Fixture scene needs to be saved.");
return new {roots=System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(scene.GetRootGameObjects(),g=>new {name=g.name,prefab=UnityEditor.PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(g),sprite=g.GetComponent<UnityEngine.SpriteRenderer>()!=null,legacyAnimation=g.GetComponent<UnityEngine.Animation>()!=null,mesh=g.GetComponentInChildren<UnityEngine.MeshRenderer>()!=null}))};
}finally{if(opened)UnityEditor.SceneManagement.EditorSceneManager.CloseScene(scene,true);if(current.isLoaded)UnityEditor.SceneManagement.EditorSceneManager.SetActiveScene(current);}
"""
        roots=run_editor_eval(project,read,30)["roots"]
        if mesh_scope and shared:
            linked={row["prefab"] for row in roots}
            matching=[p for p in prefabs if p in linked]
            if len(matching)!=1:raise ValueError("Shared mesh destination must be a unique linked prefab in the fixture.")
            prefab=matching[0];replacement=next(p for p in prefabs if p!=prefab)
            folder=str(Path(prefab).with_suffix(""))+"-Visual-"+evidence.name
        operation="mesh" if mesh_scope else "sprite" if re.search(r"\bsprite(?: sheet)?\b",brief,re.I) else "texture"
        candidates=[row["name"] for row in roots if row["sprite" if operation=="sprite" else "mesh"] and (not shared or row["prefab"]==prefab)]
        if not candidates:raise ValueError("No compatible renderer candidate in requested scope.")
        save("planning");switch_model("qwen3:latest")
        expected_property=requested_property(brief) if operation=="texture" else "_BaseMap"
        properties=[expected_property] if expected_property else MAPS
        plan=structured_reply("Select the requested exact target renderer root and texture property. Preserve the user scope and the property determined from the explicit replacement action.",brief,json.dumps({"roots":candidates,"scope":scope,"replacement":replacement,"required_property":expected_property}),
            object_schema({"target":{"type":"string","enum":candidates},"property":{"type":"string","enum":properties}}),500)
        if plan["property"] not in properties:raise ValueError("Model selected a different texture map from the explicit request.")
        if plan["target"] not in candidates or plan["property"] not in MAPS:raise ValueError("Invalid target selection.")
        if operation=="sprite" and any(row["legacyAnimation"] for row in roots if row["name"]==plan["target"] or (shared and row["prefab"]==prefab)):
            raise ValueError("Legacy sprite-reference playback is unsupported; use a compatible Sprite Animator controller.")
        if operation=="texture":
            source_info=run_editor_eval(project,f"""var importer=UnityEditor.AssetImporter.GetAtPath({json.dumps(replacement)}) as UnityEditor.TextureImporter;
return new {{ available=importer!=null,normal=importer!=null && importer.textureType==UnityEditor.TextureImporterType.NormalMap,srgb=importer!=null && importer.sRGBTexture }};""",30)
            result["texture_import"]=source_info
            prop=plan["property"]
            if not source_info["available"] or (prop=="_BumpMap")!=source_info["normal"] or (prop in {"_BaseMap","_EmissionMap"} and not source_info["srgb"]) or (prop in {"_MetallicGlossMap","_OcclusionMap"} and source_info["srgb"]):
                raise ValueError("Replacement texture import settings do not match the requested material property.")
        targets=candidates if shared else [plan["target"]]
        target=Path(prefab).stem if shared else plan["target"]
        result.update(plan=plan,scope=scope,operation=operation,output=output,replacement=replacement,runtime_targets=targets)
        dependency_paths=[scene,replacement]+([prefab] if shared else [])
        code="var paths=new string[]{"+",".join(json.dumps(p) for p in dependency_paths)+"};\nreturn new {dependencies=UnityEditor.AssetDatabase.GetDependencies(paths,true)};"
        dependencies=run_editor_eval(project,code,30)["dependencies"]
        fingerprints=asset_fingerprints(project,dependency_paths+[p for p in dependencies if p.startswith("Assets/")])
        result["source_fingerprints"]=fingerprints
        if shared:
            backup=(evidence/"prefab-before.bin")
            backup.write_bytes((project/prefab).read_bytes())
        header="".join(f"var {k}={json.dumps(v)};\n" for k,v in {"scope":scope,"sourceScene":scene,"outputPath":output,"prefabPath":prefab,
            "targetName":target,"replacementPath":replacement,"textureProperty":plan["property"],"operation":operation,"outputFolder":folder}.items())
        source=(TOOLS/"unity_urp_surface_material.cs").read_text()+(TOOLS/"unity_visual_swap.cs").read_text()
        save("replacement")
        result["edit"]=run_editor_eval(project,header+"var verifyOnly=false;\n"+source,60)
        if not result["edit"].get("verified"):raise ValueError("Replacement failed saved mapping.")
        save("saved_verification")
        saved=run_editor_eval(project,header+"var verifyOnly=true;\n"+source,45)
        result["saved"]=saved
        if not saved.get("verified"):raise ValueError("Saved replacement verification failed.")
        before={r["name"]:r for r in result["edit"]["before"]}
        after={r["name"]:r for r in saved["after"]}
        if set(before)!=set(after):raise ValueError("Root set changed.")
        allowed={"sprite","clip","animatorController"} if operation=="sprite" else {"meshVisual"} if operation=="mesh" else {"material","texture"}
        for name,row in before.items():
            for key,value in row.items():
                if name==target and key in allowed:continue
                if name==target and key=="maps" and operation=="texture":
                    expected={k:v for k,v in value.items() if k!=plan["property"]}
                    actual={k:v for k,v in after[name][key].items() if k!=plan["property"]}
                    if actual!=expected:raise ValueError("Unrequested material map changed.")
                    continue
                if after[name][key]!=value:raise ValueError(f"Unrequested saved change: {name}.{key}")
        save("runtime")
        names="new string[]{"+",".join(json.dumps(p) for p in targets)+"}"
        variables=header+f"var runtimeTargets={names};\nvar requiredFrames={2 if saved.get('frames') else 1};\nvar renderPath={json.dumps(str(evidence/'render.png'))};\n"
        result["runtime"]=play_probe(project,output,evidence.name,evidence,probe="unity_visual_swap_probe.cs",variables=variables,receipt_timeout=30)
        if not result["runtime"].get("passed"):raise ValueError("Focused Play Mode validation failed.")
        if shared:fingerprints.pop(prefab,None)
        verify_fingerprints(project,fingerprints)
        result.update(verified=True,sourcePreserved=True)
        save("complete")
    except (ValueError,TypeError,KeyError,AttributeError,OSError,subprocess.SubprocessError) as error:
        result["reason"]=str(error)
        if backup is not None and backup.is_file():
            try:
                with restore_scope():
                    restore=f"System.IO.File.Copy({json.dumps(str(backup))},{json.dumps(str(project/prefab))},true); UnityEditor.AssetDatabase.ImportAsset({json.dumps(prefab)},UnityEditor.ImportAssetOptions.ForceSynchronousImport); return true;"
                    result["rollback"]=run_editor_eval(project,restore,30)
            except (ValueError,OSError,subprocess.SubprocessError) as failure:
                result["rollback_error"]=str(failure)
        save(result["stage"])
    finally:
        for key,value in previous.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
    return result
