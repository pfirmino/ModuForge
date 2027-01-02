#!/usr/bin/env python3
"""Compare a complete installed prototype recipe in the existing Unity project."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from unity_comparative_benchmark import (ROOT, MODEL, ResourceSampler, baseline_config,
    digest, direct_usage, read_usage, run, write_json)
from unity_m4_workflow import run_m4, recipe_preflight
from unity_m6_workflow import warm_model, residency
from unity_prototype_visual import ollama
from unity_source_guard import source_snapshot
from unity_command_error import run_editor_eval


def fixture_fingerprints(project):
    """Protect existing gameplay source, installed library and project package settings."""
    snapshot = {str(path): hashlib.sha256(data).hexdigest() for path, data in source_snapshot(project).items()}
    package = run_editor_eval(project, '''var info=UnityEditor.PackageManager.PackageInfo.FindForAssetPath("Packages/com.moduforge.prototyping/package.json");
return info == null ? "" : info.resolvedPath;''', 15)
    if not package:
        raise ValueError("ModuForge package unavailable.")
    base = Path(package).resolve()
    for path in base.rglob("*"):
        if path.is_file() and path.suffix in {".cs", ".json", ".prefab", ".asmdef", ".uxml", ".uss", ".meta"}:
            snapshot["package/" + path.relative_to(base).as_posix()] = digest(path)
    snapshot["Packages/manifest.json"] = digest(project / "Packages/manifest.json")
    return snapshot


def archive_receipt(folder, result, name):
    write_json(folder / (name + ".json"), result)
    source = Path(result["evidence"])
    target = folder / name
    target.mkdir(exist_ok=True)
    for filename in ("recipe.json", "expected.json", "saved.json", "runtime.json", "restore.json", "result.json"):
        if (source / filename).is_file():
            shutil.copy2(source / filename, target / filename)


def locate_receipt(scene, started_at):
    state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "opencode/moduforge/workflows"
    for candidate in sorted(state.glob("m6-*/result.json"), key=lambda path: path.stat().st_mtime, reverse=True):
        if candidate.stat().st_mtime < started_at:
            break
        try:
            result = json.loads(candidate.read_text())
            if result.get("route") == "m4_prototype" and result.get("target") == scene and not result.get("replay"):
                return result
        except (OSError, ValueError):
            continue
    return None


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--dimension", choices=("2d side-view", "3d third-person"), default="2d side-view")
    parser.add_argument("--arms", nargs="+", choices=list("ABCD"), default=list("ABCD"))
    parser.add_argument("--cold", action="store_true", help="Start each AI trial from an unloaded local model for cold-load measurement")
    args=parser.parse_args()
    project=args.project.resolve()
    if not all((project / name).is_dir() for name in ("Assets","Packages","ProjectSettings")) or not args.run_id.isalnum():
        raise ValueError("Specify the existing Unity project and an alphanumeric run ID.")
    output=args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    recipe=recipe_preflight(project,args.dimension)
    write_json(output/"recipe.json",recipe)
    fingerprints=fixture_fingerprints(project)
    write_json(output/"fixture-fingerprints.json",fingerprints)
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    rows=[]
    for arm in args.arms:
        folder=output/arm
        folder.mkdir()
        scene=f"Assets/Scenes/M86{args.run_id}{arm}.unity"
        if (project/scene).exists():
            raise ValueError("New isolated scene is required.")
        brief=f"Build a {args.dimension} prototype at {scene} using the reusable ModuForge packages."
        # The named installed recipe is the shared observable acceptance specification.
        (folder/"brief.txt").write_text(brief+"\n")
        started_at=time.time()
        started=time.monotonic()
        execution={"exit_code":0,"timed_out":False}
        receipt=None
        with ResourceSampler() as sampler:
            try:
                if arm=="C":
                    receipt=run_m4(project,brief)
                    archive_receipt(folder,receipt,"execution-receipt")
                    execution["seconds"]=round(time.monotonic()-started,3)
                else:
                    if args.cold:
                        before = residency()
                        for model in before:
                            ollama("generate", {"model": model["name"], "keep_alive": 0})
                        write_json(folder/"cold-precondition.json", {"previous": before, "after_unload": residency()})
                        if residency():
                            raise ValueError("Cold model precondition was not reached.")
                    write_json(folder/"model-residency.json",warm_model("qwen3:latest"))
                    with tempfile.TemporaryDirectory(prefix="moduforge-gameplay-comparison-") as temporary:
                        env={**os.environ,"MODUFORGE_USAGE_JSONL":str(folder/"direct-model-usage.jsonl")}
                        agent="unity-orchestrator"
                        if arm in "AB":
                            config=baseline_config(Path(temporary),arm=="B")
                            env["XDG_CONFIG_HOME"]=str(config.parent)
                            agent="comparison"
                            profile=config/"agents/comparison.md"
                            profile.write_text(profile.read_text()+"\nThe installed reusable prototype recipe defines the requested gameplay and named scene contract. Discover the recipe through the installed package and relevant existing files. Create the requested new scene and its required companion UI panel asset; reuse compiled components and preserve existing files.\n")
                            shutil.copy2(profile,folder/"agent-profile.md")
                        execution=run(["opencode","run","--standalone","--auto","--agent",agent,"--model",MODEL,"--format","json","--title","Unity prototype comparison",brief],project,folder/"opencode.jsonl",env,timeout=360,diagnostics=folder/"opencode-stderr.log")
                    if arm=="D":
                        receipt=locate_receipt(scene,started_at)
                        if receipt:
                            archive_receipt(folder,receipt,"execution-receipt")
            except (ValueError,OSError,subprocess.SubprocessError) as error:
                execution["error"]=str(error)
        elapsed=round(time.monotonic()-started,3)
        write_json(folder/"resource-samples.json",sampler.samples)
        # The independent verifier reopens the already saved result and does not assemble missing content.
        verifier_started=time.monotonic()
        independent=run_m4(project,f"Replay the {args.dimension} prototype at {scene}.")
        archive_receipt(folder,independent,"independent-verification")
        elapsed_verify=round(time.monotonic()-verifier_started,3)
        current=fixture_fingerprints(project)
        unchanged=current==fingerprints
        if not unchanged:
            write_json(folder/"unexpected-source-changes.json",{"changed":[key for key in sorted(set(fingerprints)|set(current)) if fingerprints.get(key)!=current.get(key)]})
        events=read_usage(folder/"opencode.jsonl") if (folder/"opencode.jsonl").exists() else None
        ledger=direct_usage(folder/"direct-model-usage.jsonl") if arm!="C" else 0
        row={"arm":arm,"scene":scene,"execution":execution,"elapsed_seconds":elapsed,"independent_verification_seconds":elapsed_verify,"verification":independent,"source_preserved":unchanged,"passed":bool(independent.get("verified") and unchanged),"local_tokens":ledger if ledger is not None else (events or {}).get("total"),"direct_model_tokens":ledger,"opencode_usage":events,"operator_interventions":0,"framework_revision":revision,"runner_sha256":digest(Path(__file__)),**sampler.metrics()}
        rows.append(row)
        write_json(output/"summary.json",{"scenario":"complete reusable prototype","dimension":args.dimension,"project":str(project),"runs":rows})
        print(json.dumps(row),flush=True)
        if execution.get("timed_out") or not unchanged:
            break

if __name__=="__main__":
    main()
