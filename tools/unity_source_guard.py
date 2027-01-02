"""Stage Unity source changes and validate them without interactive API updates."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import time
from unity_workflow_state import record_tool, WorkflowBudgetExceeded, remaining_time


def source_only_config(root, directory):
    """An isolated OpenCode profile for the existing programmer specialist, without scene tools."""
    configuration = directory / "opencode"
    (configuration / "agents").mkdir(parents=True)
    installed = json.loads((root / "opencode.json").read_text())
    provider_config = {key: installed[key] for key in ("$schema", "providers", "policies", "enabled_providers")}
    (configuration / "opencode.json").write_text(json.dumps(provider_config, indent=2) + "\n")
    shutil.copy2(root / "agents/unity-programmer.md", configuration / "agents/unity-programmer.md")
    return directory


def serialized_gameobject_fields(source):
    """Locate actual serialized GameObject declarations in ordinary standalone source candidates."""
    source = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.S)
    declaration = re.compile(r"(?P<attributes>(?:\[[^\]]*\]\s*)*)"
                             r"(?P<access>public|private|protected|internal)?\s*"
                             r"(?:UnityEngine\.)?GameObject\s+(?P<name>[A-Za-z_]\w*)\s*(?:=[^;]*?)?;", re.M)
    return sorted({match["name"] for match in declaration.finditer(source)
                   if match["access"] == "public" or re.search(r"\bSerializeField\b", match["attributes"])})


def source_snapshot(project):
    assets = project / "Assets"
    return {
        path.relative_to(project): path.read_bytes()
        for path in assets.rglob("*.cs")
        if path.is_file() and path.resolve().is_relative_to(assets)
    }


def stage_project(project, staging):
    for name in ("Assets", "Packages", "ProjectSettings"):
        source = project / name
        # Linked directories and external packages would break fixture isolation.
        if source.is_symlink() or any(path.is_symlink() for path in source.rglob("*")):
            raise ValueError(f"Cannot stage linked files under {name}")
        shutil.copytree(source, staging / name)
    for name, entries_key in (("manifest.json", "dependencies"), ("packages-lock.json", "dependencies")):
        manifest = staging / "Packages" / name
        if not manifest.exists():
            continue
        for entry in json.loads(manifest.read_text()).get(entries_key, {}).values():
            version = entry["version"] if isinstance(entry, dict) else entry
            if version.startswith("file:"):
                location = (staging / "Packages" / version[5:]).resolve()
                if not location.is_relative_to(staging / "Packages") or not location.is_dir():
                    raise ValueError(f"Cannot isolate Unity package dependency {version}")
    return source_snapshot(staging)


def installed_editor(project):
    settings = (project / "ProjectSettings" / "ProjectVersion.txt").read_text()
    version = re.search(r"^m_EditorVersion:\s*(\S+)", settings, re.MULTILINE)
    if version is None:
        raise ValueError("Cannot determine the project’s Unity version")
    output = subprocess.check_output(
        ["unity", "editors", "--installed", "--format", "json"],
        text=True, timeout=15,
    )
    for editor in json.loads(output)["data"]["items"]:
        if editor["version"] == version[1]:
            return editor["location"]
    raise ValueError(f"Install Unity {version[1]} to run the C# guard")


def compile_candidate(editor, staging, log, changed_paths, timeout=300):
    # Batch Mode suppresses modals. Omitting -accept-apiupdate declines API rewrites.
    result = subprocess.run(
        [editor, "-batchmode", "-nographics", "-quit", "-projectPath", str(staging),
         "-logFile", str(log)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
        timeout=timeout,
    )
    lines = log.read_text(errors="replace").splitlines() if log.exists() else []
    obsolete = []
    for line in lines:
        issue = re.match(r"^(.+?)\(\d+(?:,\d+)?\): warning (CS\d+):", line)
        if issue and issue[2] in {"CS0612", "CS0618", "CS0672"}:
            location = (staging / issue[1]).resolve()
            changed = location.is_relative_to(staging) and location.relative_to(staging) in changed_paths
            if changed or "(UnityUpgradable)" in line:
                obsolete.append(line)
    failures = [line for line in lines if re.search(r"\berror CS\d+\b", line)]
    if obsolete or failures or result.returncode or not lines:
        detail = "\n".join(dict.fromkeys(obsolete + failures))[:2500]
        raise ValueError(f"Unity source validation failed (exit {result.returncode}). "
                         f"{detail}\nBatch log: {log}")


def publish_candidate(project, staging, baseline, editor, log, before_publish):
    candidate = source_snapshot(staging)
    if baseline.keys() - candidate.keys():
        raise ValueError("The programming guard does not publish source deletions")
    changes = {path: data for path, data in candidate.items() if baseline.get(path) != data}
    if not changes:
        return []
    compile_candidate(editor, staging, log, changes)
    for path in changes:
        target = project / path
        if (not target.resolve().is_relative_to(project / "Assets") or target.is_symlink()
                or target.exists() != (path in baseline)
                or (target.exists() and target.read_bytes() != baseline[path])):
            raise ValueError(f"Live source changed while the candidate was staged: {path}")
    paths = sorted(str(path) for path in changes)
    before_publish(paths)
    for path, data in changes.items():
        target = project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return paths

def live_import_snapshot(evaluate, project, paths):
    literals = ", ".join(map(json.dumps, paths))
    code = (
        f"var paths = new string[] {{ {literals} }};\n"
        + r"""
bool busy = UnityEditor.EditorApplication.isCompiling || UnityEditor.EditorApplication.isUpdating;
bool playing = UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode;
var failedProperty = typeof(UnityEditor.EditorUtility).GetProperty("scriptCompilationFailed",
    System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.Public |
    System.Reflection.BindingFlags.NonPublic);
bool? failed = failedProperty?.GetValue(null) as bool?;
var assemblies = new System.Collections.Generic.Dictionary<string, string>();
foreach (var assembly in System.AppDomain.CurrentDomain.GetAssemblies())
    if (!assembly.IsDynamic)
        assemblies[assembly.GetName().Name] = assembly.ManifestModule.ModuleVersionId.ToString();
var sources = new System.Collections.Generic.Dictionary<string, object>();
foreach (var path in paths)
{
    var script = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.MonoScript>(path);
    var assemblyPath = UnityEditor.Compilation.CompilationPipeline.GetAssemblyNameFromScriptPath(path);
    var assemblyName = string.IsNullOrEmpty(assemblyPath) ? null : System.IO.Path.GetFileNameWithoutExtension(assemblyPath);
    sources[path] = new { imported = script != null, assembly = assemblyName, type = script?.GetClass()?.FullName };
}
return new { verified = true, busy, playing, failed, assemblies, sources };
"""
    )
    return evaluate(project, code)


def pipeline_command(project, *args):
    record_tool("unity." + ".".join(args[:2]))
    timeout = max(1, int(remaining_time(15)))
    result = subprocess.run(
        ["unity", "command", "--project-path", str(project), "--timeout", str(timeout),
         "--result-only", *args], capture_output=True, text=True, timeout=remaining_time(18),
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[:1500]
        raise ValueError(f"Unity Pipeline command failed (exit {result.returncode}): {detail}")
    return json.loads(result.stdout)


def enable_background_compilation(project, log):
    result = pipeline_command(project, "editor", "set_auto_tick", "--enabled", "true")
    log.write_text(json.dumps(result, indent=2) + "\n")


def await_live_import(evaluate, project, paths, previous, log, timeout=120):
    deadline = time.monotonic() + timeout
    result = {"success": False, "command": "live_import", "attempts": []}
    error = "The live Editor did not load new assemblies for every published script before the deadline."
    try:
        result["recompile"] = pipeline_command(project, "script", "recompile", "--focus", "false")
    except (ValueError, OSError, subprocess.SubprocessError) as problem:
        error = f"Could not request live script compilation: {problem}"
    else:
        while time.monotonic() < deadline:
            attempt = {"elapsed_seconds": round(timeout - (deadline - time.monotonic()), 2)}
            result["attempts"].append(attempt)
            try:
                status = pipeline_command(project, "script", "recompile_status")
                attempt["pipeline"] = status
                if status.get("failed"):
                    error = "Unity Pipeline reported a live script compilation failure."
                    break
                if status.get("status") in {"completed", "up_to_date"}:
                    state = live_import_snapshot(evaluate, project, paths)
                    assemblies = state.pop("assemblies")
                    for source in state["sources"].values():
                        name = source["assembly"]
                        stamp = assemblies.get(name)
                        source["assembly_reloaded"] = bool(stamp and stamp != previous["assemblies"].get(name))
                    attempt.update(state)
                    if state["playing"]:
                        error = "Unity entered Play Mode before the imported scripts could be verified."
                        break
                    if (not state["busy"] and state["failed"] is False
                            and all(item["imported"] and item["assembly_reloaded"]
                                    for item in state["sources"].values())):
                        result["success"] = True
                        break
            except WorkflowBudgetExceeded as problem:
                error = str(problem)
                break
            except (ValueError, OSError, subprocess.SubprocessError) as problem:
                # Pipeline can briefly disconnect during a domain reload.
                attempt["probe_error"] = str(problem)[:1000]
            time.sleep(2)
    if not result["success"]:
        result["error"] = error
    log.write_text(json.dumps(result, indent=2) + "\n")
    return result
