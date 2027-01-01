"""Convert verified native Sculta GLB exports into Unity prefab assets."""
import json
import math
from pathlib import Path
import re
import struct

from unity_command_error import run_editor_eval
from unity_workflow_state import atomic_json

PREFAB = re.compile(r"\b(Assets/[\w./-]+?\.prefab)\b", re.I)


def target_path(brief):
    paths = set(PREFAB.findall(brief))
    if len(paths) > 1:
        raise ValueError("Specify one new output prefab path.")
    return next(iter(paths), None)


def mesh_payload(glb, geometry, surfaces=None):
    data = glb.read_bytes()
    magic, version, length, json_size, json_type = struct.unpack_from("<4sIIII", data)
    if (magic, version, length, json_type) != (b"glTF", 2, len(data), 0x4E4F534A):
        raise ValueError("Expected native GLB 2.0.")
    doc = json.loads(data[20:20 + json_size])
    offset = 20 + json_size
    size, kind = struct.unpack_from("<II", data, offset)
    binary = data[offset + 8:offset + 8 + size]
    if kind != 0x004E4942 or len(binary) != size or doc["asset"]["extras"].get("sculta_yup") is not True:
        raise ValueError("Expected a native Sculta Y-up binary mesh.")
    def accessor(index, expected_type, allowed):
        item = doc["accessors"][index]
        view = doc["bufferViews"][item["bufferView"]]
        component = item["componentType"]
        if item["type"] != expected_type or component not in allowed or view["buffer"] != 0 or "sparse" in item:
            raise ValueError("Unsupported native Sculta accessor.")
        fmt = {5126: "f", 5123: "H", 5125: "I"}[component]
        width = {"VEC2":2,"VEC3":3,"VEC4":4,"SCALAR":1}[expected_type]
        stride = struct.calcsize("<" + fmt * width)
        start = view.get("byteOffset", 0) + item.get("byteOffset", 0)
        end = start + item["count"] * stride
        if view.get("byteStride", stride) != stride or start < 0 or end > len(binary) or end > view.get("byteOffset", 0) + view["byteLength"]:
            raise ValueError("Unsupported or invalid buffer range.")
        return list(struct.iter_unpack("<" + fmt * width, binary[start:end]))
    parts = []
    for node in doc["nodes"]:
        if any(key in node for key in ("matrix", "translation", "rotation", "scale", "children")):
            raise ValueError("Expected flat baked Sculta part nodes.")
        mesh = doc["meshes"][node["mesh"]]
        if len(mesh["primitives"]) != 1:
            raise ValueError("Expected one primitive per Sculta part.")
        primitive = mesh["primitives"][0]
        if primitive.get("mode", 4) != 4:
            raise ValueError("Expected triangle mesh.")
        vertices = accessor(primitive["attributes"]["POSITION"], "VEC3", {5126})
        normals = accessor(primitive["attributes"]["NORMAL"], "VEC3", {5126})
        indices = [i[0] for i in accessor(primitive["indices"], "SCALAR", {5123, 5125})]
        material = doc["materials"][primitive["material"]]["pbrMetallicRoughness"]
        if len(vertices) != len(normals) or len(indices) % 3 or max(indices) >= len(vertices):
            raise ValueError("Invalid native mesh topology.")
        if any(not math.isfinite(v) for rows in (vertices, normals) for row in rows for v in row):
            raise ValueError("Nonfinite native mesh data.")
        uvs = accessor(primitive["attributes"]["TEXCOORD_0"], "VEC2", {5126}) if "TEXCOORD_0" in primitive["attributes"] else []
        tangents = accessor(primitive["attributes"]["TANGENT"], "VEC4", {5126}) if "TANGENT" in primitive["attributes"] else []
        if surfaces and (len(uvs) != len(vertices) or len(tangents) != len(vertices)):
            raise ValueError("Textured mesh export lacks complete UVs or tangents.")
        if uvs and (len(uvs) != len(vertices) or any(not math.isfinite(v) or not -.001 <= v <= 1.001 for uv in uvs for v in uv)):
            raise ValueError("Invalid exported UV channel.")
        if tangents and (len(tangents) != len(vertices) or any(not math.isfinite(v) for tangent in tangents for v in tangent)):
            raise ValueError("Invalid exported tangent channel.")
        if uvs:
            for i in range(0,len(indices),3):
                a,b,c = [uvs[index] for index in indices[i:i+3]]
                area = abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
                if area <= 1e-12:
                    raise ValueError("Degenerate UV triangle in native Sculta export.")
        # GLB already uses Y-up. Reflect Z and reverse winding for Unity handedness.
        # Flip texture V from glTF top-left to Unity bottom-left. Both reflections
        # cancel for tangent handedness.
        parts.append({"name": node["name"], "vertices": [[x,y,-z] for x,y,z in vertices],
                      "normals": [[x,y,-z] for x,y,z in normals],
                      "uvs": [[u,1-v] for u,v in uvs], "tangents": [[x,y,-z,w] for x,y,z,w in tangents],
                      "surface": (surfaces or {}).get(node["name"]),
                      "indices": [v for i in range(0, len(indices), 3) for v in (indices[i],indices[i+2],indices[i+1])],
                      "color": material["baseColorFactor"], "roughness": material.get("roughnessFactor", 1),
                      "metallic": material.get("metallicFactor", 0)})
    if sorted(p["name"] for p in parts) != geometry["parts"] or sum(len(p["indices"])//3 for p in parts) != geometry["triangles"]:
        raise ValueError("Mesh payload differs from verified export.")
    # Ground-aligned pivot.
    bottom = min(v[1] for p in parts for v in p["vertices"])
    for part in parts:
        for vertex in part["vertices"]:
            vertex[1] -= bottom
    return parts


def import_prefab(project, prefab, directory, geometry, *, require_urp=False, surfaces=None, functional_openings=False):
    if not all((project / folder).is_dir() for folder in ("Assets", "Packages", "ProjectSettings")):
        raise ValueError("Start OpenCode in the designated Unity project.")
    path = Path(prefab)
    folder = path.with_suffix("").as_posix() + "-Geometry"
    if ".." in path.parts or not (project / path).resolve().is_relative_to(project / "Assets"):
        raise ValueError("Output prefab must be inside Assets.")
    if not (project / path.parent).is_dir() or (project / path).exists() or (project / folder).exists():
        raise ValueError("Choose a new prefab in an existing asset folder; existing assets are protected.")
    payload = directory / "unity-mesh.json"
    atomic_json(payload, mesh_payload(directory / "model.glb", geometry, surfaces))
    header = "".join(f"var {key} = {json.dumps(value)};\n" for key, value in
                     (("prefabPath", prefab), ("folder", folder), ("payloadPath", str(payload))))
    code = Path(__file__).with_suffix(".cs").read_text()
    if require_urp:
        active = run_editor_eval(project, 'return new { urp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline != null && UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline.GetType().Name.Contains("UniversalRenderPipeline") };', 30)
        if active.get("urp") is not True:
            raise ValueError("The requested URP import requires an active Universal Render Pipeline.")
    build = run_editor_eval(project, header + "var build = true;\n" + code, 90)
    atomic_json(directory / "unity-build.json", build)
    verified = run_editor_eval(project, header + "var build = false;\n" + code, 60)
    atomic_json(directory / "unity-verification.json", verified)
    if (directory / "fitted-plan.json").is_file():
        atomic_json(project / folder / "ScultaAuthoring.json", {
            "prefab":prefab,"project":str(project),"plan":json.loads((directory/"fitted-plan.json").read_text()),
            "source":(directory/"model.sculta").read_text()})
        run_editor_eval(project, f'UnityEditor.AssetDatabase.ImportAsset({json.dumps(folder+"/ScultaAuthoring.json")}); return true;',30)
    expected = [geometry["dimensions_m"][i] for i in (0,2,1)]
    if verified.get("verified") is not True or any(abs(a-b) > 0.001 for a,b in zip(verified["dimensions"], expected)):
        raise ValueError("Unity saved prefab bounds or mesh verification failed.")
    renders=render_prefab_views(project,prefab,directory,background=(.93,.91,.82) if functional_openings else None)
    return {"prefab":prefab,"verification":verified,"renders":renders}


def render_prefab_views(project,prefab,directory,*,prefix="unity",background=None):
    """Capture the saved prefab in an isolated scene with controlled contrast."""
    renders=[directory/f"{prefix}-{i}.png" for i in range(4)]
    render_header=f"var prefabPath = {json.dumps(prefab)};\nvar renderPaths = new string[] {{ "+", ".join(json.dumps(str(p)) for p in renders)+" };\n"
    render_code=Path(__file__).with_name("unity_prototype_render.cs").read_text()
    if background is not None:
        color=", ".join(f"{float(channel):.6f}f" for channel in background)
        render_code=render_code.replace("new UnityEngine.Color(0.22f,0.29f,0.36f)",f"new UnityEngine.Color({color})")
    run_editor_eval(project,render_header+render_code,90)
    if not all(p.is_file() and p.stat().st_size>0 for p in renders):
        raise ValueError("Unity preview renders missing.")
    return [str(p) for p in renders]
