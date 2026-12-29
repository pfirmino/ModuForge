"""Bounded local model-selected prototype surface treatments."""
from pathlib import Path
import re
from unity_command_error import run_editor_eval
from unity_request_route import object_schema, structured_reply
from unity_workflow_state import atomic_json

PATTERNS = ("solid", "wood_grain", "brushed_metal", "concrete", "painted_panels", "brick")
FINISHES = {"matte": (0.0, .85), "satin": (0.0, .5), "painted_metal": (.15, .48),
            "brushed_metal": (.8, .38), "polished_metal": (.9, .20)}
SURFACE = object_schema({"pattern": {"type": "string","enum":list(PATTERNS)},
                         "finish": {"type": "string","enum":list(FINISHES)},
                         "tiling": {"type":"string","enum":["single","medium","fine"]}})


def discover_matching_textures(project):
    report=run_editor_eval(project, """
var result=new System.Collections.Generic.List<string>();
foreach(var guid in UnityEditor.AssetDatabase.FindAssets("t:Texture2D",new[]{"Assets"}))
{
    var path=UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
    var name=System.IO.Path.GetFileNameWithoutExtension(path).ToLowerInvariant();
    if(name.Contains("normal") || name.Contains("mask") || name.Contains("roughness") || name.Contains("metallic")) continue;
    if(System.Text.RegularExpressions.Regex.IsMatch(name,@"wood|brushed|concrete|panel|brick"))
        result.Add(path);
    if(result.Count>=40) break;
}
return new { textures=result };
""",35)
    return sorted(set(report["textures"]))


def select_surfaces(plan, brief, directory, feedback=""):
    names = [part["name"] for part in plan["parts"]]
    candidates=discover_matching_textures(Path.cwd().resolve())
    atomic_json(directory/"texture-discovery.json",{"candidates":candidates})
    selection = structured_reply(
        "Select a surface treatment for every exact part name. Use wood_grain for requested wood grain, "
        "brushed_metal for visible brushed metal, concrete for stone or concrete, painted_panels for "
        "painted industrial panels, brick for masonry, and solid where texture is unnecessary. "
        "The underlying base color is already set; the grayscale pattern modulates that color. "
        "Choose matte/satin for nonmetal, appropriate metallic finish for metal. Select tiling for scale. "
        "Use the requested textures on their specified parts, preserve all other colors. Do not invent extra materials.",
        brief, str({"parts": names, "prior_feedback":feedback}),
        object_schema({name:SURFACE for name in names}), 1800, timeout=120)
    if set(selection) != set(names):
        raise ValueError("Surface plan must cover exactly the generated named parts.")
    if all(item["pattern"] == "solid" for item in selection.values()):
        raise ValueError("The texture request requires at least one visible textured surface.")
    for part in plan["parts"]:
        item = selection[part["name"]]
        if item["pattern"] not in PATTERNS or item["finish"] not in FINISHES or item["tiling"] not in ("single","medium","fine"):
            raise ValueError("Unsupported surface selection.")
        metallic, roughness = FINISHES[item["finish"]]
        pattern=item["pattern"]
        key=re.sub(r"[^a-z]","",pattern.lower())
        matches=[asset for asset in candidates if key in re.sub(r"[^a-z]","",Path(asset).stem.lower())] if pattern!="solid" else []
        if len(matches)==1:
            item["asset"]=matches[0]
        elif matches:
            choice=structured_reply("Choose one existing actual texture asset matching the requested surface style.",
                brief,str({"part":part["name"],"pattern":pattern}),object_schema({"asset":{"type":"string","enum":matches}}),150,timeout=90)
            if choice["asset"] not in matches:raise ValueError("Texture selection not discovered.")
            item["asset"]=choice["asset"]
        part.update(surface=item, metallic=metallic, roughness=roughness)
    atomic_json(directory/"surface-plan.json", selection)
    return selection
