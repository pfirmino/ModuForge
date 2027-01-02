#!/usr/bin/env python3
"""Compare local source authoring and reusable behavior in the existing Unity project."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from unity_command_error import run_editor_eval
from unity_comparative_benchmark import (ROOT, MODEL, ResourceSampler, asset_path, baseline_config,
    digest, direct_usage, prepare_wiring, read_usage, run, unity, write_json)
from unity_m6_workflow import warm_model, switch_model
from unity_scene_tools import scene_code
from unity_slice_workflow import play_probe
from unity_source_guard import await_live_import, enable_background_compilation, live_import_snapshot

CODER = "ollama/qwen3-coder:latest"


def source_brief(script):
    """The same requirements for every source-authoring arm, with unique output paths."""
    return (f"Only create the new Unity C# script {script} with public MonoBehaviour class {Path(script).stem} "
            "in the global namespace. It needs a serialized GameObject target, serialized float speed default 2, "
            "and serialized float stoppingDistance default 0.75. In Play Mode it follows the target toward its "
            "current position at speed units per second, stops at the specified separation without overshooting "
            "even on a large timestep, and does nothing if no target is assigned or already within the stopping "
            "distance. Expose both tunable floats in the Inspector. Use the current Unity API and write only this "
            "script. Confirm the resulting source. No scene edits or new dependencies.")


def configure_programmer(folder, skills):
    config = baseline_config(folder, skills)
    profile = config / "agents/comparison.md"
    profile.write_text('''---
description: Conventional local C# source authoring benchmark
mode: primary
model: ollama/qwen3-coder:latest
steps: 18
permissions:
  - { action: "*", resource: "*", effect: deny }
  - { action: glob, resource: "*", effect: allow }
  - { action: grep, resource: "*", effect: allow }
  - { action: read, resource: "*", effect: allow }
  - { action: edit, resource: "Assets/*.cs", effect: allow }
  - { action: edit, resource: "Assets/**/*.cs", effect: allow }
''' + ('  - { action: skill, resource: "unity-cli", effect: allow }\n' if skills else '') + '''---
Write only the requested standalone Unity C# component under Assets in the current source candidate directory. Read ProjectSettings/ProjectVersion.txt, use supported runtime APIs, and check the completed source. Compilation and scene integration are performed by the benchmark verifier in the existing Unity project. Do not run editor operations or create other files in this candidate directory.
''' + ('Consult the installed Unity CLI skill for version-appropriate Unity guidance if needed.\n' if skills else ''))
    return config


def editor_eval(project, code):
    return run_editor_eval(project, code, 30)


def publish_source(project, relative, candidate, folder):
    """Publish one model-authored candidate and verify compilation, reverting only that new file on failure."""
    destination = project / relative
    meta = Path(str(destination) + ".meta")
    if destination.exists() or meta.exists() or not destination.resolve().is_relative_to(project / "Assets"):
        raise ValueError("The new script path is unavailable.")
    source = candidate.read_text()
    if re.search(r"\b(?:UnityEditor|System\.IO|System\.Net|System\.Diagnostics|DllImport)\b|\.velocity\b", source):
        raise ValueError("Candidate violates the standalone runtime source guard.")
    before = live_import_snapshot(editor_eval, project, [relative])
    if before["busy"] or before["playing"] or before["failed"] is not False:
        raise ValueError("Unity must be ready and error-free before publishing source.")
    enable_background_compilation(project, folder / "unity-auto-tick.json")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source)
    try:
        result = await_live_import(editor_eval, project, [relative], before, folder / "unity-live-import.json")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        result = {"success": False, "error": str(error)}
    if not result.get("success") and destination.is_file() and destination.read_text() == source:
        destination.unlink()
        if meta.is_file():
            meta.unlink()
        # The rejected candidate remains archived outside the Unity project.
        run_editor_eval(project, "UnityEditor.AssetDatabase.Refresh(); return true;", 15)
    return result


def baseline_author(project, script, brief, arm, folder):
    sandbox = shutil.which("bwrap")
    if not sandbox:
        raise ValueError("Bubblewrap is required for source-only candidate isolation.")
    write_json(folder / "model-residency.json", warm_model("qwen3-coder:latest"))
    with tempfile.TemporaryDirectory(prefix="moduforge-comparison-source-") as temporary:
        directory = Path(temporary)
        staging = directory / "candidate"
        (staging / Path(script).parent).mkdir(parents=True)
        (staging / "ProjectSettings").mkdir()
        shutil.copy2(project / "ProjectSettings/ProjectVersion.txt", staging / "ProjectSettings/ProjectVersion.txt")
        config = configure_programmer(directory / "config", arm == "B")
        shutil.copy2(config / "agents/comparison.md", folder / "agent-profile.md")
        env = {**os.environ, "XDG_CONFIG_HOME": str(config.parent), "MODUFORGE_USAGE_JSONL": str(folder / "direct-model-usage.jsonl")}
        command = [sandbox, "--die-with-parent", "--bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
                   "--ro-bind", str(project), str(project), "--chdir", str(staging), "--", "opencode", "run",
                   "--standalone", "--auto", "--agent", "comparison", "--model", CODER, "--format", "json", "--title", "Unity source authoring", brief]
        result = run(command, staging, folder / "opencode.jsonl", env, timeout=300,
                     diagnostics=folder / "opencode-stderr.log")
        files = sorted(path.relative_to(staging).as_posix() for path in (staging / "Assets").rglob("*.cs"))
        candidate = staging / script
        if candidate.is_file() and candidate.resolve().is_relative_to(staging / "Assets"):
            shutil.copy2(candidate, folder / "candidate.cs")
        if result["exit_code"] != 0 or files != [script]:
            return result, {"success": False, "error": "Expected one completed source candidate", "created": files}
        return result, publish_source(project, script, candidate, folder)


def verify_behavior(project, scene, prefab, script, component_type, folder, key):
    """Outside the model's inputs, apply the same evaluator fixture to the authored behavior."""
    unity(project, "scene", "create", "--path", scene, "--additive", "true", "--template", "empty")
    _, spec, operation, plan = prepare_wiring(project, scene, prefab, script, component_type, folder)
    write_json(folder / "contract.json", spec)
    attached = run_editor_eval(project, scene_code(*operation, project, asset_path), 30)
    write_json(folder / "verification-attachment.json", attached)
    verification = run([str(ROOT / "tools/unity-verify"), str(folder / "contract.json"), "--project", str(project)],
                       project, folder / "verification.json", timeout=60)
    if verification["exit_code"] != 0:
        return {"passed": False, "saved": verification}
    started = time.monotonic()
    header = f"var planJson = {json.dumps(json.dumps(plan))};\n"
    runtime = play_probe(project, scene, key, folder, probe="unity_m6_follow_probe.cs", variables=header, receipt_timeout=25)
    runtime["verification_seconds"] = round(time.monotonic() - started, 3)
    write_json(folder / "runtime-verification.json", runtime)
    edges = verify_edges(project, scene, plan, folder, key) if runtime.get("passed") else None
    return {"passed": bool(runtime.get("passed") and edges and edges.get("passed")), "saved": verification, "runtime": runtime, "edge_cases": edges}


def verify_edges(project, scene, plan, folder, key):
    started = time.monotonic()
    header = f"var planJson = {json.dumps(json.dumps(plan))};\n"
    previous_capture = run_editor_eval(project, "return UnityEngine.Time.captureDeltaTime;", 15)
    try:
        receipt = play_probe(project, scene, key + "-edges", folder, probe="unity_m86_follow_edge_probe.cs",
                             variables=header, receipt_timeout=25)
    finally:
        run_editor_eval(project, f"UnityEngine.Time.captureDeltaTime = {float(previous_capture)}f; return true;", 15)
    receipt["verification_seconds"] = round(time.monotonic() - started, 3)
    write_json(folder / "edge-verification.json", receipt)
    return receipt


def collect_programming_evidence(folder, script, started_at):
    state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "opencode/moduforge/workflows"
    for candidate in sorted(state.glob("m6-*/result.json"), key=lambda path: path.stat().st_mtime, reverse=True):
        if candidate.stat().st_mtime < started_at:
            break
        try:
            receipt = json.loads(candidate.read_text())
            if receipt.get("route") != "live_programming" or receipt.get("script") != script:
                continue
            write_json(folder / "programming-receipt.json", receipt)
            for name in ("trace.jsonl", "stderr.log", "candidate.cs", "unity-live-import.json", "unity-auto-tick.json", "agent-profile.md", "model-residency.json"):
                source = candidate.parent / "programmer" / name
                if source.is_file():
                    shutil.copy2(source, folder / ("programmer-" + name))
            return receipt
        except (OSError, ValueError, TypeError):
            continue
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--prefab", required=True)
    parser.add_argument("--reuse-script", required=True)
    parser.add_argument("--reuse-type", required=True)
    parser.add_argument("--arms", nargs="+", choices=list("ABCD"), default=list("ABCD"))
    args = parser.parse_args()
    project = args.project.resolve()
    if not all((project / name).is_dir() for name in ("Assets", "Packages", "ProjectSettings")) or not args.run_id.isalnum():
        raise ValueError("Specify the existing Unity project and an alphanumeric run ID.")
    prefab = asset_path(project, args.prefab, ".prefab")
    reuse = asset_path(project, args.reuse_script, ".cs")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rows = []
    for arm in args.arms:
        folder = output / arm
        folder.mkdir()
        scene = f"Assets/Scenes/M86{args.run_id}{arm}.unity"
        type_name = args.reuse_type if arm == "C" else f"M86{args.run_id}{arm}"
        script = reuse if arm == "C" else f"Assets/Scripts/M86/{type_name}.cs"
        if (project / scene).exists() or (arm != "C" and (project / script).exists()):
            raise ValueError("The independent trial output already exists.")
        brief = source_brief(script) if arm != "C" else "Reuse the existing verified follow behavior for equivalent gameplay acceptance."
        (folder / "brief.txt").write_text(brief + "\n")
        started_at = time.time()
        started = time.monotonic()
        execution = {"exit_code": 0, "timed_out": False}
        compilation = {"success": False}
        with ResourceSampler() as sampler:
            try:
                if arm == "C":
                    observed = live_import_snapshot(editor_eval, project, [script])
                    write_json(folder / "reuse-compiled-type.json", observed)
                    compilation = {"success": not observed["busy"] and observed["failed"] is False and observed["sources"][script]["type"] == type_name,
                                   "scope": "Existing compiled component reuse; no new source generated"}
                elif arm == "D":
                    switch_model("qwen3:latest")
                    env = {**os.environ, "MODUFORGE_USAGE_JSONL": str(folder / "direct-model-usage.jsonl")}
                    execution = run(["opencode", "run", "--standalone", "--auto", "--agent", "unity-orchestrator",
                                     "--model", MODEL, "--format", "json", "--title", "Unity programming benchmark", brief], project, folder / "opencode.jsonl", env,
                                    timeout=720, diagnostics=folder / "opencode-stderr.log")
                    receipt = collect_programming_evidence(folder, script, started_at)
                    if (project / script).is_file() and not execution["timed_out"]:
                        observed = live_import_snapshot(editor_eval, project, [script])
                        write_json(folder / "compiled-type.json", observed)
                        shutil.copy2(project / script, folder / "candidate.cs")
                        compilation = {"success": not observed["busy"] and observed["failed"] is False and observed["sources"][script]["type"] == type_name, "programmer_receipt": receipt}
                    elif receipt:
                        compilation = {"success": False, "programmer_receipt": receipt, "error": receipt.get("reason", "No compiled source published.")}
                else:
                    execution, compilation = baseline_author(project, script, brief, arm, folder)
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                compilation = {"success": False, "error": str(error)}
        elapsed = round(time.monotonic() - started, 3)
        write_json(folder / "compilation.json", compilation)
        write_json(folder / "resource-samples.json", sampler.samples)
        verification = {"passed": False, "reason": "Compilation or source acceptance did not pass."}
        if compilation.get("success"):
            try:
                verification = verify_behavior(project, scene, prefab, script, type_name, folder, f"M86-{args.run_id}-{arm}")
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                verification = {"passed": False, "error": str(error)}
        ledger = direct_usage(folder / "direct-model-usage.jsonl") if arm != "C" else 0
        events = read_usage(folder / "opencode.jsonl") if (folder / "opencode.jsonl").exists() else None
        child_trace = folder / "programmer-trace.jsonl"
        child_usage = read_usage(child_trace) if child_trace.is_file() else None
        if ledger is None and child_usage and child_usage.get("total") is not None:
            observed_tokens = child_usage["total"] + ((events or {}).get("total") or 0)
        else:
            observed_tokens = ledger if ledger is not None else (events or {}).get("total")
        row = {"arm": arm, "scene": scene, "script": script, "model": None if arm == "C" else CODER,
               "new_source_required": arm != "C", "execution": execution, "authoring_and_compilation_seconds": elapsed,
               "compilation": compilation, "verification": verification, "passed": bool(verification.get("passed")),
               "local_tokens": observed_tokens, "direct_model_tokens": ledger,
               "opencode_usage": events, "programmer_observed_usage": child_usage, "operator_interventions": 0, "framework_revision": revision,
               "runner_sha256": digest(Path(__file__)), "source_prefab_sha256": digest(project / prefab), **sampler.metrics()}
        rows.append(row)
        write_json(output / "summary.json", {"scenario": "programming", "project": str(project), "runs": rows})
        print(json.dumps(row), flush=True)
        if execution.get("timed_out"):
            break


if __name__ == "__main__":
    main()
