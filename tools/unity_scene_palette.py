"""Guarded Unity scene-to-scene material palette transfer."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from unity_command_error import run_editor_eval

PALETTE_REQUEST = re.compile(
    r'^\s*["\x27]?(?:please\s+)?copy the (?:sprite )?(?:color )?palette from '
    r'(Assets/[\w ./-]+?\.unity) to (Assets/[\w ./-]+?\.unity)'
    r'(?: as mesh materials)?[.!]?["\x27]?\s*$',
    re.IGNORECASE,
)
EDITOR_SCRIPT = Path(__file__).with_suffix(".cs")


def run_scene_palette(project, brief):
    match = PALETTE_REQUEST.fullmatch(brief)
    if not match:
        return None
    source, target = match.groups()
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-scene-palette-"))
    result = {"route": "scene_palette", "source": source, "target": target,
              "stage": "preflight", "verified": False, "evidence": str(evidence)}

    try:
        for path in (source, target):
            if (".." in Path(path).parts or not (project / path).resolve().is_relative_to(project / "Assets")
                    or not (project / path).is_file()):
                raise ValueError(f"Choose an existing scene under Assets: {path}")
        if (project / source).samefile(project / target):
            raise ValueError("Choose two different scene assets.")
        before = hashlib.sha256((project / source).read_bytes()).hexdigest()
        folder = Path(target).with_suffix("").as_posix() + "-Palette"
        header = "".join(f"var {name} = {json.dumps(value)};\n" for name, value in
                         (("source", source), ("target", target), ("folder", folder)))
        script = EDITOR_SCRIPT.with_name("unity_urp_surface_material.cs").read_text() + EDITOR_SCRIPT.read_text()
        result["stage"] = "transfer"
        result.update(run_editor_eval(project, header + "var apply = true;\n" + script, timeout=60))
        result["stage"] = "saved_verification"
        verified = run_editor_eval(project, header + "var apply = false;\n" + script, timeout=30)
        if result["assigned"] != len(verified["verified"]):
            raise ValueError("Unity verified a different number of saved assignments.")
        if hashlib.sha256((project / source).read_bytes()).hexdigest() != before:
            raise ValueError("The source scene file changed during transfer.")
        result.update(stage="complete", verified=True, colors=verified["verified"], materials=folder)
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    (evidence / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
