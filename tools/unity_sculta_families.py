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
FAMILY = object_schema({"family":{"type":"string","enum":["seating","cylindrical_vessel","small_building","four_wheel_vehicle","arched_opening","open_shelving","hollow_planter","freeform"]}})
PARAMETERS = {
    "hollow_planter": object_schema({
        "base_width":SCALE,"wall_thickness":SCALE,"base_thickness":SCALE,"body_color":COLOR,
    }),
    "arched_opening": object_schema({
        "opening_width":SCALE,"spring_height":SCALE,"edge_bevel":SCALE,
        "body_color":COLOR,
    }),
    "open_shelving": object_schema({
        "shelf_count":{"type":"integer","enum":[2,3,4]},
        "panel_thickness":SCALE,"edge_bevel":SCALE,
        "frame_color":COLOR,"shelf_color":COLOR,
    }),
    "small_building": object_schema({
        "roof_style":{"type":"string","enum":["gable","gable_front","flat"]},
        "roof_height":SCALE,"door_size":SCALE,"window_size":SCALE,
        "wall_color":COLOR,"roof_color":COLOR,"door_color":COLOR,"window_color":COLOR,
        "side_windows":{"type":"boolean"},
    }),
    "four_wheel_vehicle": object_schema({
        "wheel_diameter":SCALE,"wheel_width":SCALE,"cabin_length":SCALE,
        "body_height":SCALE,"body_color":COLOR,"cabin_color":COLOR,
        "wheel_color":COLOR,"headlight_color":COLOR,"taillight_color":COLOR,
        "bevel":SCALE,
    }),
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
    "hollow_planter":{"base_width":(.48,.65,.8),"wall_thickness":(.035,.055,.075),"base_thickness":(.08,.12,.16)},
    "arched_opening":{"opening_width":(.48,.60,.70),"spring_height":(.32,.40,.48),"edge_bevel":(0,.025,.05)},
    "open_shelving":{"panel_thickness":(.045,.06,.08),"edge_bevel":(.025,.045,.065)},
    "small_building":{"roof_height":(.22,.30,.38),"door_size":(.16,.22,.27),"window_size":(.13,.19,.23)},
    "four_wheel_vehicle":{"wheel_diameter":(.30,.36,.42),"wheel_width":(.12,.16,.20),
        "cabin_length":(.38,.48,.58),"body_height":(.30,.36,.42),"bevel":(.09,.13,.18)},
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
    checks=[]
    if family == "hollow_planter":
        taper=config["base_width"]; wall=config["wall_thickness"]; base=config["base_thickness"]
        part("Vessel","cone",[1,1,1],[.5,.5,.5],config["body_color"])
        parts[-1]["taper"]=taper
        parts[-1]["smooth"]=True
        inner_top=1-2*wall
        inner_base=taper+(1-taper)*base-2*wall
        parts[-1]["cutters"]=[{"shape":"cone","size":[inner_top,inner_top,1.04-base],
            "center":[0,0,(1.04+base)/2-.5],"taper":inner_base/inner_top}]
        checks=[{"mode":"above","x":0,"z":0,"y":.1,"occupied":False},
                {"mode":"below","x":0,"z":0,"y":.1,"occupied":True},
                {"mode":"above","x":.5-wall*.5,"z":0,"y":.1,"occupied":True}]
    elif family == "arched_opening":
        opening=config["opening_width"]
        radius=opening*dimensions[0]/(2*dimensions[2])
        spring=min(config["spring_height"],.85-radius)
        if spring<.18 or radius<.08:
            raise ValueError("The requested opening cannot fit the arch envelope.")
        # One continuous block, open from both faces and the ground.
        part("Arch","box",[1,1,1],[.5,.5,.5],config["body_color"],config["edge_bevel"])
        # Lower rectangle meets a circular cutter with positive overlap.
        parts[-1]["cutters"]=[
            {"shape":"box","size":[opening,1.2,spring+.08],"center":[0,0,(spring-.08)/2-.5]},
            {"shape":"cylinder_y","size":[opening,1.2,radius*2],"center":[0,0,spring-.5]}]
        checks=[{"x":0,"y":spring*.45-.5,"occupied":False},
                {"x":0,"y":spring+radius*.65-.5,"occupied":False},
                {"x":opening*.46,"y":spring+radius*.65-.5,"occupied":True},
                {"x":-.45,"y":spring*.45-.5,"occupied":True},
                {"x":.45,"y":spring*.45-.5,"occupied":True},
                {"x":0,"y":.47,"occupied":True}]
    elif family == "open_shelving":
        thickness=config["panel_thickness"]
        count=config["shelf_count"]
        bevel=config["edge_bevel"]
        for x in (thickness/2,1-thickness/2):
            part("Upright"+str(len(parts)),"box",[thickness,1,1],[x,.5,.5],config["frame_color"],bevel)
        levels=[thickness/2+(1-thickness)*index/(count-1) for index in range(count)]
        for level in levels:
            part("Shelf"+str(len(parts)),"box",[1-thickness*1.8,1,thickness],[.5,.5,level],config["shelf_color"],bevel)
            checks.append({"x":0,"y":level-.5,"occupied":True})
        for low,high in zip(levels,levels[1:]):
            checks.append({"x":0,"y":(low+high)/2-.5,"occupied":False})
        checks.extend([{"x":-.5+thickness/2,"y":0,"occupied":True},{"x":.5-thickness/2,"y":0,"occupied":True}])
    elif family == "small_building":
        roof=config["roof_height"] if config["roof_style"]!="flat" else .09
        wall_height=1-roof+.015
        part("Walls","box",[.9,.9,wall_height],[.5,.5,wall_height/2],config["wall_color"],.025)
        part("Roof",config["roof_style"] if config["roof_style"]!="flat" else "box",
             [1,1,roof],[.5,.5,1-roof/2],config["roof_color"])
        door=config["door_size"]
        door_height=wall_height*.65
        part("Door","box",[door,.045,door_height],[.5,.047,door_height/2],config["door_color"],.04)
        w=config["window_size"]
        for x in (.23,.77):
            part("FrontWindow"+str(len(parts)),"box",[w,.035,wall_height*.29],[x,.048,wall_height*.60],config["window_color"],.025)
        if config["side_windows"]:
            for x in (.048,.952):
                for y in (.27,.73):
                    part("SideWindow"+str(len(parts)),"box",[.035,w,wall_height*.29],[x,y,wall_height*.60],config["window_color"],.025)
    elif family == "four_wheel_vehicle":
        wheel_z=config["wheel_diameter"]
        wheel_y=min(.26,wheel_z*dimensions[2]/dimensions[1])
        wheel_width=config["wheel_width"]
        bottom=wheel_z*.34
        body_height=config["body_height"]
        top=bottom+body_height
        body_width=1-wheel_width
        part("Body","box",[body_width,.94,body_height],[.5,.5,bottom+body_height/2],config["body_color"],config["bevel"])
        for x in (wheel_width/2,1-wheel_width/2):
            for y in (.22,.78):
                part("Wheel"+str(len(parts)),"cylinder_x",[wheel_width,wheel_y,wheel_z],[x,y,wheel_z/2],config["wheel_color"])
        cabin_height=1-top+.018
        part("Cabin","box",[body_width*.86,config["cabin_length"],cabin_height],[.5,.54,1-cabin_height/2],
             config["cabin_color"],config["bevel"])
        for x in (.5-body_width*.31,.5+body_width*.31):
            part("Headlight"+str(len(parts)),"box",[body_width*.19,.055,body_height*.21],[x,.0275,top-body_height*.30],config["headlight_color"],.1)
            part("Taillight"+str(len(parts)),"box",[body_width*.15,.055,body_height*.19],[x,.9725,top-body_height*.30],config["taillight_color"],.1)
    elif family == "seating":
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
    return {"dimensions_m":dimensions,"parts":parts,**({"functional_checks":checks} if checks else {})}


ROLE_TERMS = {
    "hollow_planter":{"body_color":"body|planter|pot|vessel|bowl"},
    "arched_opening":{"body_color":"arch|body|stone|masonry|portal"},
    "open_shelving":{"frame_color":"frame|uprights?|sides?","shelf_color":"shelves|shelf|panels?"},
    "small_building":{"wall_color":"walls?|facade","roof_color":"roof","door_color":"doors?","window_color":"windows?"},
    "four_wheel_vehicle":{"body_color":"body","cabin_color":"cabin|windows?","wheel_color":"wheels?|tires?","headlight_color":"headlights?","taillight_color":"taillights?"},

    "seating": {"wood": "wood|seat|backrest", "frame": "frame|supports?|legs?"},
    "cylindrical_vessel": {"body_color": "body|vessel", "base_color": "base", "cap_color": "cap|lid"},
}


def palette_schema(family, brief):
    """Constrain explicitly named role colors from the user's own brief."""
    schema = deepcopy(PARAMETERS[family])
    if family == "small_building":
        schema["properties"]["roof_style"] = {"type":"string","enum":["gable","flat"]}
        if re.search(r"\bfront-facing gabl(?:e|ed)\b",brief,re.I):
            schema["properties"]["roof_style"] = {"type":"string","enum":["gable_front"]}
        elif re.search(r"\bgabl(?:e|ed)\b",brief,re.I):
            schema["properties"]["roof_style"] = {"type":"string","enum":["gable"]}
        elif re.search(r"\bflat roof\b",brief,re.I):
            schema["properties"]["roof_style"] = {"type":"string","enum":["flat"]}
    if family=="open_shelving":
        count=re.search(r"\b(two|three|four|2|3|4)\s+(?:horizontal )?shelves\b",brief,re.I)
        if count:
            schema["properties"]["shelf_count"]={"type":"integer","enum":[{"two":2,"three":3,"four":4,"2":2,"3":3,"4":4}[count[1].lower()]]}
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
