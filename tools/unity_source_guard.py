"""Stage Unity source changes and validate them without interactive API updates."""

import json
from pathlib import Path
import re
import shutil
import subprocess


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


def publish_candidate(project, staging, baseline, editor, log):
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
    for path, data in changes.items():
        target = project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return [str(path) for path in sorted(changes)]
