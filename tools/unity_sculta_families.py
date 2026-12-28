"""General parameterized prop families for compact local-model design choices."""
from unity_request_route import object_schema
import re
from copy import deepcopy

PALETTE = {
    "natural_wood": [.62,.32,.12], "warm_wood": [.72,.36,.12], "dark_wood": [.38,.19,.08],
    "charcoal": [.12,.14,.16], "black": [.06,.06,.07], "silver": [.67,.69,.72],
    "teal": [.06,.57,.52], "blue": [.08,.35,.75], "green": [.19,.53,.24],
    "red": [.75,.11,.08], "yellow": [.92,.67,.10], "white": [.86,.86,.82],
    "gray": [.42,.44,.46], "brown": [.48,.26,.12],
}
COLOR = {"type":"string","enum":list(PALETTE)}
SCALE = {"type":"string","enum":["small","medium","large"]}
FAMILY = object_schema({"family":{"type":"string","enum":["seating","cylindrical_vessel","freeform"]}})
PARAMETERS = {
    "seating": object_schema({
        "seat_height":SCALE,"panel_thickness":SCALE,"leg_width":SCALE,"leg_depth":SCALE,
        "backrest":{"type":"boolean"},"backrest_height":SCALE,"backrest_depth":SCALE,
        "wood":COLOR,"frame":COLOR,"bevel":SCALE,"leg_shape":{"type":"string","enum":["box","cylinder"]},
    }),
    "cylindrical_vessel": object_schema({
        "base_height":SCALE,"body_diameter":SCALE,"cap_height":SCALE,"cap_diameter":SCALE,
        "body_color":COLOR,"base_color":COLOR,"cap_color":COLOR,
        "base_shape":{"type":"string","enum":["box","cylinder"]},
        "cap_shape":{"type":"string","enum":["box","cylinder"]},
    }),
}
RANGES = {
    "seating": {"seat_height":(.46,.51,.56),"panel_thickness":(.035,.055,.075),
        "leg_width":(.035,.045,.065),"leg_depth":(.075,.10,.14),
        "backrest_height":(.24,.32,.40),"backrest_depth":(.045,.065,.09),
        "bevel":(.06,.10,.15)},
    "cylindrical_vessel":{"base_height":(.05,.08,.12),"body_diameter":(.8,.9,.98),
        "cap_height":(.04,.06,.09),"cap_diameter":(.22,.32,.42)},
}


def resolve_parameters(family, selections):
    config = {}
    for key, schema in PARAMETERS[family]["properties"].items():
        value = selections[key]
        if "enum" in schema and value not in schema["enum"]:
            raise ValueError(f"Unsupported selection for {key}: {value}")
        if key in RANGES[family]:
            value = RANGES[family][key][("small","medium","large").index(value)]
        elif schema == COLOR:
            value = PALETTE[value]
        config[key] = value
    return config


def compile_family(family, config, dimensions):
    """Derive connected geometry from semantic proportions; no fixture-specific coordinates."""
    config = resolve_parameters(family, config)
    parts = []
    def part(name, shape, size, center, color, bevel=0):
        parts.append({"name":name,"shape":shape,"size":size,
            "center":[v-.5 for v in center],"color":color,
            "bevel":bevel if shape=="box" else 0,"edges":"all","cutters":[]})
    if family == "seating":
        h,t,w,d = (config[k] for k in ("seat_height","panel_thickness","leg_width","leg_depth"))
        wood,frame=config["wood"],config["frame"]
        part("Seat","box",[1,1,t],[.5,.5,h-t/2],wood,config["bevel"])
        leg_height=h-t*.6
        for x in (w/2+.06,1-w/2-.06):
            for y in (d/2+.06,1-d/2-.06):
                part("Leg"+str(len(parts)),config["leg_shape"],[w,d,leg_height],
                     [x,y,leg_height/2],frame,config["bevel"])
        if config["backrest"]:
            b=config["backrest_height"]
            dep=config["backrest_depth"]
            bottom=1-b
            upright_height=1-h+t*.4-b*.1
            for x in (w/2+.06,1-w/2-.06):
                part("BackSupport"+str(len(parts)),"box",[w,dep*.65,upright_height],
                     [x,1-dep*.325,h-t*.4+upright_height/2],frame,config["bevel"])
            part("Backrest","box",[1,dep,b],[.5,1-dep*.95,bottom+b/2],wood,config["bevel"])
        elif h != 1:
            raise ValueError("Seating without backrest must use a height-normalized seating layout.")
    elif family == "cylindrical_vessel":
        base,cap,diam,cap_diam=(config[k] for k in ("base_height","cap_height","body_diameter","cap_diameter"))
        # Round footprints measured in physical units.
        diameter=min(dimensions[:2])
        body_xy=[diameter*diam/d for d in dimensions[:2]]
        cap_xy=[diameter*cap_diam/d for d in dimensions[:2]]
        body_height=1-base-cap+.02
        part("Base",config["base_shape"],[1,1,base],[.5,.5,base/2],config["base_color"],.08)
        part("VesselBody","cylinder",body_xy+[body_height],[.5,.5,base-.01+body_height/2],config["body_color"])
        part("InspectionCap",config["cap_shape"],cap_xy+[cap],[.5,.5,1-cap/2],config["cap_color"],.08)
    else:
        raise ValueError("Unsupported parametric family.")
    return {"dimensions_m":dimensions,"parts":parts}


ROLE_TERMS = {
    "seating": {"wood": "wood|seat|backrest", "frame": "frame|supports?|legs?"},
    "cylindrical_vessel": {"body_color": "body|vessel", "base_color": "base", "cap_color": "cap|lid"},
}


def palette_schema(family, brief):
    """Constrain explicitly named role colors from the user's own brief."""
    schema = deepcopy(PARAMETERS[family])
    aliases = {"orange-brown": "warm_wood", "orange brown": "warm_wood",
               **{name: name for name in PALETTE if "_" not in name}}
    pattern = "|".join(re.escape(name) for name in sorted(aliases, key=len, reverse=True))
    for field, roles in ROLE_TERMS[family].items():
        matches = re.findall(r"\b(" + pattern + r")\b(?:[ -]+(?!(?:and|or|with|" + pattern + r")\b)[a-z]+){0,3}[ -]+(?:" + roles + r")\b",
                             brief, re.I)
        values = {aliases[color.lower()] for color in matches}
        if len(values) == 1:
            schema["properties"][field] = {**schema["properties"][field], "enum": sorted(values)}
    return schema


def validate_selection(schema, config):
    for key, field in schema["properties"].items():
        if "enum" in field and config.get(key) not in field["enum"]:
            raise ValueError(f"Selection {key} must be one of {field['enum']}; got {config.get(key)}.")
