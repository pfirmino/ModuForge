"""Model-authored spatial layouts expressed as explicit axis intervals."""
from unity_request_route import object_schema

INTERVAL = object_schema({"min": {"type":"integer","minimum":0,"maximum":100},
                          "max": {"type":"integer","minimum":0,"maximum":100}})
COLOR = {"type":"array","minItems":3,"maxItems":3,"items":{"type":"number","minimum":0,"maximum":1}}
LAYOUT_PART = object_schema({
    "name":{"type":"string"}, "shape":{"type":"string","enum":["box","cylinder","sphere"]},
    "width":INTERVAL,"depth":INTERVAL,"height":INTERVAL,"color":COLOR,
    "bevel":{"type":"number","minimum":0,"maximum":0.2},
    "mirror":{"type":"string","enum":["none","width","depth","both"]},
})
LAYOUT = object_schema({"parts":{"type":"array","minItems":1,"maxItems":12,"items":LAYOUT_PART}})
CONTRACT = object_schema({"silhouette":{"type":"string"},
    "features":{"type":"array","minItems":2,"maxItems":8,"items":{"type":"string"}},
    "proportions":{"type":"array","minItems":2,"maxItems":8,"items":{"type":"string"}}})


def compile_layout(layout, dimensions):
    if not dimensions:
        raise ValueError("Grid layout requires explicit dimensions in metres.")
    parts = []
    for item in layout["parts"]:
        intervals = [item[key] for key in ("width","depth","height")]
        if any(not 0 <= r["min"] < r["max"] <= 100 for r in intervals):
            raise ValueError("All named axis intervals must have a positive extent within 0–100.")
        size = [(r["max"]-r["min"])/100 for r in intervals]
        center = [(r["max"]+r["min"])/200-0.5 for r in intervals]
        mirror = item["mirror"]
        flips = [(1,1)]
        if mirror in ("width","both"):
            flips.append((-1,1))
        if mirror in ("depth","both"):
            flips += [(x,-1) for x,y in flips[:]]
        for index,(x,y) in enumerate(flips):
            actual_center = [center[0]*x,center[1]*y,center[2]]
            if any(p["center"] == actual_center and p["size"] == size for p in parts):
                raise ValueError("Duplicate/coincident mirrored part: "+item["name"])
            parts.append({"name":item["name"]+(str(index+1) if len(flips)>1 else ""),
                "shape":item["shape"],"size":size,"center":actual_center,
                "color":item["color"],"bevel":item["bevel"] if item["shape"]=="box" else 0,
                "edges":"all","cutters":[]})
    if len(parts)>12:
        raise ValueError("Expanded layout exceeds twelve mesh parts.")
    for axis in range(3):
        low=min(p["center"][axis]-p["size"][axis]/2 for p in parts)
        high=max(p["center"][axis]+p["size"][axis]/2 for p in parts)
        if low > -.49 or high < .49:
            raise ValueError(f"Layout must occupy full target axis {('width','depth','height')[axis]}: {low:.3f} to {high:.3f}.")
    return {"dimensions_m":dimensions,"parts":parts}
