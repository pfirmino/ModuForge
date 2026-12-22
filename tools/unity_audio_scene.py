"""Local sound-design plan for a new interactive 3D audio demonstration.

The model selects existing clips, object labels, geometry, colors and levels.
The shared package supplies the click cue; Unity owns scene serialization.
"""
import json
from pathlib import Path
import re
import subprocess
import tempfile

from unity_command_error import run_editor_eval
from unity_request_route import object_schema, structured_reply
from unity_slice_workflow import pipeline, play_probe, wait_state

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "packages/com.moduforge.prototyping"
TYPE = "ModuForge.Prototyping.PointerAudioCue, ModuForge.Prototyping.Audio"
MIXER_ASSET = "Packages/com.moduforge.prototyping/Runtime/Audio/ModuForgeMixer.mixer"
EXTENSIONS = {".wav", ".ogg", ".mp3", ".aiff", ".aif"}

def supported(brief):
    return (re.search(r"\b(?:create|build|make)\b", brief, re.I)
            and re.search(r"\b(?:new|test) scene\b", brief, re.I)
            and re.search(r"\b(?:click|clicking|clickable)\b", brief, re.I)
            and re.search(r"\b(?:music|soundtrack)\b", brief, re.I)
            and re.search(r"\b(?:sound effects?|sfx)\b", brief, re.I))

def discover(project):
    # Bounded filesystem discovery of actual clip filenames, grouped by folder.
    folders = {}
    for index, path in enumerate((project / "Assets").rglob("*")):
        if index >= 30000:
            raise ValueError("Audio search exceeded its file budget.")
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            relative = path.relative_to(project).as_posix()
            folders.setdefault(str(Path(relative).parent), []).append(relative)
    if not folders:
        raise ValueError("No existing audio assets were found.")
    return {folder: sorted(paths) for folder, paths in sorted(folders.items())}

MUSIC_GROUP_NAMES = ("music", "bgm", "soundtrack")
SFX_GROUP_NAMES = ("sfx", "sound effects", "effects")

def find_group(groups, aliases):
    for alias in aliases:
        matches = [group for group in groups if group.casefold() == alias]
        if len(matches) == 1:
            return matches[0]
    return None

def independent_groups(mixer):
    return (find_group(mixer["groups"], MUSIC_GROUP_NAMES) is not None
            and find_group(mixer["groups"], SFX_GROUP_NAMES) is not None)

def requires_independent_groups(brief):
    return bool(re.search(r"\b(?:separate|independent|distinct|dedicated)\b[^.!?\n]{0,70}\b(?:mixer|buses|groups)\b", brief, re.I)
                or re.search(r"\b(?:music|bgm)\s+and\s+(?:sfx|sound effects?)\s+(?:mixer\s+)?(?:buses|groups)\b", brief, re.I))

def select_plan(brief, folders, mixers):
    # Explicit asset paths take priority over the default shared mixer.
    explicit = [mixer for mixer in mixers if mixer["path"] in brief]
    if explicit:
        mixers = explicit
    # Prefer an existing mixer that can independently route music and effects.
    complete = [mixer for mixer in mixers if independent_groups(mixer)]
    if complete:
        controlled = [mixer for mixer in complete if mixer.get("independentVolumeControls")]
        mixers = controlled or complete
    elif requires_independent_groups(brief):
        raise ValueError("No existing mixer has distinct Music and SFX groups. Create them in Unity Audio Mixer before retrying.")
    # First identify only relevant folders, then select from real clip paths.
    names = list(folders)
    if len(names) > 150:
        raise ValueError("Too many audio folders; specify the source folders.")
    selections = structured_reply(
        "You are the sound designer. Pick the folders containing suitable existing music and sound effects. "
        "Use only listed folder names and respect any requested package. Never invent names.",
        brief, json.dumps(names), object_schema({
            "music_folder": {"type": "string", "enum": names},
            "effect_folder": {"type": "string", "enum": names}
        }), 250)
    music = folders[selections["music_folder"]]
    effects = folders[selections["effect_folder"]]
    if len(music) > 150 or len(effects) > 150:
        raise ValueError("Selected audio folder exceeds the clip-selection budget.")
    item = object_schema({
        "name": {"type": "string"},
        "shape": {"type": "string", "enum": ["Cube", "Sphere", "Capsule", "Cylinder"]},
        "clip": {"type": "string", "enum": effects},
        "color": {"type": "string"},
        "volume": {"type": "number", "minimum": 0.1, "maximum": 0.8},
    })
    plan = structured_reply(
        "You are the sound designer and assembly planner. From the brief, select the exact scene path, "
        "music clip, and distinct effects for the requested number of clickable primitive objects. "
        "Place the objects in one readable row. Choose distinct colors (#RRGGBB). "
        "Music volume 0.2–0.4; effects should be clearly audible over it, without clipping. "
         "Select an existing mixer asset. The harness resolves its actual Music and SFX groups. "
        "Choose an Assets/Scenes/*.unity destination when specified. Return the plan only.",
        brief, json.dumps({"music": music, "effects": effects, "mixers": mixers}), object_schema({
            "scene": {"type": "string"},
            "music": {"type": "string", "enum": music},
            "music_volume": {"type": "number", "minimum": 0.1, "maximum": 0.5},
            "mixer": {"type": "string", "enum": [row["path"] for row in mixers]},
            "objects": {"type": "array", "minItems": 1, "maxItems": 6, "items": item},
        }), 1800)
    groups = next(row["groups"] for row in mixers if row["path"] == plan["mixer"])
    plan["music_group"] = find_group(groups, (*MUSIC_GROUP_NAMES, "master"))
    plan["effect_group"] = find_group(groups, (*SFX_GROUP_NAMES, "master"))
    if not plan["music_group"] or not plan["effect_group"]:
        raise ValueError("The mixer has no suitable existing group or Master fallback.")
    objects = plan["objects"]
    if not 1 <= len(objects) <= 6 or len({item["name"] for item in objects}) != len(objects):
        raise ValueError("Expected unique names for one to six click targets.")
    if len({item["clip"] for item in objects}) != len(objects):
        raise ValueError("Each target must use a distinct effect clip.")
    if any(not re.fullmatch(r"[A-Za-z0-9 _-]{1,60}", item["name"]) or
           not re.fullmatch(r"#[0-9A-Fa-f]{6}", item["color"]) for item in objects):
        raise ValueError("Invalid object name or color.")
    if len({item["color"].lower() for item in objects}) != len(objects):
        raise ValueError("Click targets must have distinct colors.")
    if not re.fullmatch(r"Assets/[\w /-]+\.unity", plan["scene"]):
        raise ValueError("Invalid scene destination.")
    return plan

def run_audio_scene(project, brief):
    if not supported(brief):
        return None
    evidence = Path(tempfile.mkdtemp(prefix="moduforge-audio-scene-"))
    result = {"route": "audio_scene", "stage": "discovery", "verified": False, "evidence": str(evidence)}
    try:
        folders = discover(project)
        result["stage"] = "dependencies"
        pipeline(project, "editor", "set_auto_tick", "--enabled", "true")
        ready = f'return System.Type.GetType({json.dumps(TYPE)}) != null && System.Type.GetType("ModuForge.Prototyping.AudioSignalMeter, ModuForge.Prototyping.Audio")?.GetMethod("ResetPeak") != null && !UnityEditor.EditorApplication.isCompiling;'
        if not run_editor_eval(project, ready, timeout=15):
            run_editor_eval(project, f"""
if (UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
    throw new System.InvalidOperationException("Exit Play Mode before importing the reusable audio module.");
var packages = UnityEditor.PackageManager.PackageInfo.GetAllRegisteredPackages();
if (System.Array.Exists(packages, package => package.name == "com.moduforge.prototyping"))
    UnityEditor.AssetDatabase.Refresh();
else
    UnityEditor.PackageManager.Client.Add({json.dumps("file:" + str(PACKAGE))});
return true;
""", timeout=20)
            wait_state(project, ready, timeout=120)
        result["stage"] = "discovery"
        mixers = run_editor_eval(project, """
var data = new System.Collections.Generic.List<object>();
foreach (var guid in UnityEditor.AssetDatabase.FindAssets("t:AudioMixer"))
{
    var path = UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
    var mixer = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>(path);
    if (mixer != null) data.Add(new { path, groups = System.Array.ConvertAll(mixer.FindMatchingGroups(""), group => group.name),
        independentVolumeControls = mixer.GetFloat("MusicVolume", out _) && mixer.GetFloat("SFXVolume", out _) });
}
return new { mixers = data };
""", timeout=20)["mixers"]
        if not mixers:
            raise ValueError("No existing Audio Mixer is available.")
        result["stage"] = "sound_design"
        plan = select_plan(brief, folders, mixers)
        result["plan"] = plan
        result["scene"] = plan["scene"]
        result["distinct_mixer_groups"] = plan["music_group"] != plan["effect_group"]
        (evidence / "plan.json").write_text(json.dumps(plan, indent=2))
        reused = (project / plan["scene"]).is_file()
        result["reused"] = reused
        result["stage"] = "assembly"
        header = f"var planJson = {json.dumps(json.dumps(plan))};\n"
        if reused:
            result["saved"] = {"saved": True, "scene": plan["scene"], "reused": True}
        else:
            result["saved"] = run_editor_eval(project, header + (ROOT / "tools/unity_audio_scene.cs").read_text(), timeout=40)
            if not result["saved"]["saved"]:
                raise ValueError("Unity did not save the scene.")
        result["stage"] = "play_mode"
        result["runtime"] = play_probe(project, plan["scene"], evidence.name, evidence,
            probe="unity_audio_scene_probe.cs", variables=header, receipt_timeout=45)
        if result["distinct_mixer_groups"] and not result["runtime"].get("distinctGroups"):
            raise ValueError("Music and SFX were not independently routed.")
        if requires_independent_groups(brief) and plan["mixer"] == MIXER_ASSET and not result["runtime"].get("busControlsPassed"):
            raise ValueError("Independent audio bus attenuation was not verified.")
        if not result["runtime"]["passed"]:
            raise ValueError("Interactive audio verification failed.")
        result.update(stage="complete", verified=True)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    (evidence / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
