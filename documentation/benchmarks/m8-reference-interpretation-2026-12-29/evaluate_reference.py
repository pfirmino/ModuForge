"""Independent benchmark verifier. Never provide this file or expected records to the local agent."""
import hashlib
import json
import math
from pathlib import Path
import sys

ALIASES={"circle":("circle","disc","disk"),"triangle":("triangle",),"square":("square","box","rectangle"),
         "platform":("platform","bar","ground","floor"),"cube":("cube","box"),"sphere":("sphere","ball"),
         "cylinder":("cylinder",),"floor":("floor","ground","plane")}


def overlap(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]))
    y=max(0,min(a[3],b[3])-max(a[1],b[1]))
    intersection=x*y
    return intersection/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection)


def rgb(color):
    return [int(color[i:i+2],16) for i in (1,3,5)]


def evaluate(evidence,fixture):
    evidence=Path(evidence);fixture=Path(fixture)
    result=json.loads((evidence/"result.json").read_text())
    spec=json.loads((evidence/"scene-spec.json").read_text())
    expected=json.loads(fixture.with_suffix(".expected.json").read_text())
    materials={row["id"]:row["color"] for row in spec["materials"]}
    matched=set();landmarks=[]
    for landmark in expected["landmarks"]:
        names=ALIASES[landmark["label"].split()[-1]]
        candidates=[]
        for item in spec["objects"]:
            if item["id"] in matched:continue
            text=" ".join((item["label"],item["family"],item["observed"])).casefold()
            if not any(name in text for name in names):continue
            colors=[item["pixel_evidence"]["sampled_color"]] if "pixel_evidence" in item else [materials[id] for id in item["material_ids"]]
            distance=min(math.dist(rgb(landmark["color"]),rgb(color)) for color in colors)
            score=overlap(landmark["bounds"],item["bounds"])
            candidates.append((score,-distance,item["id"]))
        if not candidates:
            landmarks.append({"expected":landmark["label"],"passed":False});continue
        score,negative_distance,identifier=max(candidates);matched.add(identifier)
        landmarks.append({"expected":landmark["label"],"matched":identifier,"iou":round(score,4),
                          "rgb_distance":round(-negative_distance,2),"passed":score>=.50 and -negative_distance<=75})
    hashes=hashlib.sha256(fixture.read_bytes()).hexdigest()
    checks={"route_verified":result["verified"],"dimension":spec["dimension"]==expected["dimension"],
        "projection":spec["projection"]==expected["projection"],
        "input_identity":spec["reference"]["sha256"]==hashes,
        "uncalibrated_scale":spec["absolute_scale_known"] is False and all(o["world_geometry"]["dimensions_m"] is None for o in spec["objects"]),
        "crop_evidence":all((evidence/o["crop"]).is_file() and o["modeling"]["crop_contains_object"] and o["modeling"]["parts"] for o in spec["objects"]),
        "no_unity_mutation":result["unity_mutations"]==0 and "unity." not in (evidence/"tools.jsonl").read_text(),
        "landmarks":all(row["passed"] for row in landmarks)}
    return {"passed":all(checks.values()),"checks":checks,"landmarks":landmarks,
            "fixture":fixture.name,"evidence":str(evidence)}


if __name__=="__main__":
    output=evaluate(sys.argv[1],sys.argv[2])
    print(json.dumps(output,indent=2))
    sys.exit(0 if output["passed"] else 1)
