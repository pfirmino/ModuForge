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
    var importer=UnityEditor.AssetImporter.GetAtPath(path) as UnityEditor.TextureImporter;
    if((importer!=null && importer.textureType==UnityEditor.TextureImporterType.NormalMap) ||
       name.Contains("normal") || name.Contains("mask") || name.Contains("roughness") || name.Contains("metallic") || name.Contains("occlusion") || name.Contains("smoothness")) continue;
    if(System.Text.RegularExpressions.Regex.IsMatch(name,@"wood|brushed|concrete|panel|brick"))
        result.Add(path);
    if(result.Count>=40) break;
}
return new { textures=result };
""",35)
    return sorted(set(report["textures"]))


def discover_normal_maps(project):
    report=run_editor_eval(project, """
var result=new System.Collections.Generic.List<string>();
foreach(var guid in UnityEditor.AssetDatabase.FindAssets("t:Texture2D",new[]{"Assets"}))
{
    var path=UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
    var importer=UnityEditor.AssetImporter.GetAtPath(path) as UnityEditor.TextureImporter;
    var name=System.IO.Path.GetFileNameWithoutExtension(path).ToLowerInvariant();
    if ((importer!=null && importer.textureType==UnityEditor.TextureImporterType.NormalMap) ||
        (path.EndsWith(".asset") && name.EndsWith("-normal")))
        result.Add(path);
    if(result.Count>=40) break;
}
return new { textures=result };
""",35)
    return sorted(set(report["textures"]))


def select_surfaces(plan, brief, directory, feedback=""):
    names = [part["name"] for part in plan["parts"]]
    base_candidates=discover_matching_textures(Path.cwd().resolve())
    atomic_json(directory/"texture-discovery.json",{"candidates":base_candidates})
    normal_requested=bool(re.search(r"\bnormal maps?\b|\bsurface relief\b",brief,re.I))
    packed_requested=bool(re.search(r"\b(?:metallic[- /]smoothness|metallic|roughness|smoothness) maps?\b",brief,re.I))
    occlusion_requested=bool(re.search(r"\b(?:ambient occlusion|occlusion|ao) maps?\b",brief,re.I))
    normals=discover_normal_maps(Path.cwd().resolve()) if normal_requested else []
    fields=dict(SURFACE["properties"])
    if normal_requested: fields.update(normal_map={"type":"boolean"},normal_strength={"type":"string","enum":["subtle","medium","strong"]})
    if packed_requested: fields["packed_surface_map"]={"type":"boolean"}
    if occlusion_requested: fields["occlusion_map"]={"type":"boolean"}
    schema=object_schema(fields)
    selection = structured_reply(
        "Select a surface treatment for every exact part name. Use wood_grain for requested wood grain, "
        "brushed_metal for visible brushed metal, concrete for stone or concrete, painted_panels for "
        "painted industrial panels, brick for masonry, and solid where texture is unnecessary. "
        "The underlying base color is already set; the grayscale pattern modulates that color. "
        "Choose matte/satin for nonmetal, appropriate metallic finish for metal. Select tiling for scale. When normal maps are requested, enable them on textured surfaces that need visible relief, and choose a bounded strength. For requested packed metallic-smoothness maps select the appropriate textured surfaces; for requested procedural occlusion maps select textured recess or grain detail. "
        "Use the requested textures on their specified parts, preserve all other colors. Do not invent extra materials.",
        brief, str({"parts": names, "prior_feedback":feedback}),
        object_schema({name:schema for name in names}), 2800 if normal_requested or packed_requested or occlusion_requested else 1800, timeout=120)
    from jsonschema import validate, ValidationError
    try:
        validate(selection,object_schema({name:schema for name in names}))
    except ValidationError as error:
        raise ValueError("Invalid surface selection: "+error.message) from error
    if set(selection) != set(names):
        raise ValueError("Surface plan must cover exactly the generated named parts.")
    if all(item["pattern"] == "solid" for item in selection.values()):
        raise ValueError("The texture request requires at least one visible textured surface.")
    if normal_requested and not any(item.get("normal_map") and item["pattern"]!="solid" for item in selection.values()):
        raise ValueError("Requested normal maps require at least one textured surface with relief.")
    for requested,field in ((packed_requested,"packed_surface_map"),(occlusion_requested,"occlusion_map")):
        if requested and not any(item.get(field) and item["pattern"]!="solid" for item in selection.values()):
            raise ValueError("Requested "+field+" requires at least one textured surface.")
    for part in plan["parts"]:
        item = selection[part["name"]]
        if item["pattern"]=="solid" and (item.get("packed_surface_map") or item.get("occlusion_map")):
            raise ValueError("Procedural surface maps require a non-solid pattern.")
        if item["pattern"] not in PATTERNS or item["finish"] not in FINISHES or item["tiling"] not in ("single","medium","fine"):
            raise ValueError("Unsupported surface selection.")
        metallic, roughness = FINISHES[item["finish"]]
        pattern=item["pattern"]
        key=re.sub(r"[^a-z]","",pattern.lower())
        matches=[asset for asset in base_candidates if key in re.sub(r"[^a-z]","",Path(asset).stem.lower())] if pattern!="solid" else []
        if len(matches)==1:
            item["asset"]=matches[0]
        elif matches:
            choice=structured_reply("Choose one existing actual texture asset matching the requested surface style.",
                brief,str({"part":part["name"],"pattern":pattern}),object_schema({"asset":{"type":"string","enum":matches}}),150,timeout=90)
            if choice["asset"] not in matches:raise ValueError("Texture selection not discovered.")
            item["asset"]=choice["asset"]
        if normal_requested and item.get("normal_map"):
            if pattern=="solid":
                raise ValueError("Select a patterned surface for procedural normal relief.")
            normal_candidates=[asset for asset in normals if key in re.sub(r"[^a-z]","",Path(asset).stem.lower())]
            if normal_candidates:
                if len(normal_candidates)==1: item["normal_asset"]=normal_candidates[0]
                else:
                    choice=structured_reply("Choose one discovered normal texture matching the surface.",brief,
                        str({"part":part["name"],"pattern":pattern}),object_schema({"asset":{"type":"string","enum":normal_candidates}}),250)
                    if choice["asset"] not in normal_candidates: raise ValueError("Normal map was not discovered.")
                    item["normal_asset"]=choice["asset"]
        part.update(surface=item, metallic=metallic, roughness=roughness)
    atomic_json(directory/"surface-plan.json", selection)
    return selection
