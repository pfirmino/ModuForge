"""Evaluate historical local visual-model judgments against labeled evidence."""
import argparse
import json
from pathlib import Path


def read_verdict(receipt, selector):
    if selector == "blind":
        if receipt.get("route")!="visual_calibration" or receipt.get("verified") is not True or type(receipt.get("accepted")) is not bool:
            raise ValueError("Blind calibration requires a completed local visual judgment.")
        return receipt["accepted"],None
    if selector == "asset":
        reviews = [asset["review"] for asset in receipt["assets"] if "review" in asset]
        if len(reviews) != 1:
            raise ValueError("Each asset calibration case must identify a single review.")
        return all(reviews[0].get(key) is True for key in ("silhouette", "proportions", "palette")), None
    record = receipt["initial_attempt"] if selector == "initial" else receipt
    verdict = record["review"]["matches"]
    metrics = record.get("metrics")
    if type(verdict) is not bool:
        raise ValueError("Visual receipt must contain a boolean judgment.")
    gate = metrics.get("passed") if isinstance(metrics, dict) else None
    return verdict, gate if type(gate) is bool else None


def confusion(rows, key):
    counts = {"true_positive": 0, "true_negative": 0, "false_positive": 0, "false_negative": 0}
    for row in rows:
        actual, expected = row[key], row["expected_acceptable"]
        if actual is None:
            continue
        counts[("true_" if actual == expected else "false_")+("positive" if actual else "negative")] += 1
    total = sum(counts.values())
    return {**counts, "total":total,
            "accuracy":(counts["true_positive"]+counts["true_negative"])/total if total else None}


def evaluate(manifest_path):
    manifest_path = Path(manifest_path).resolve()
    manifest = json.loads(manifest_path.read_text())
    if manifest["schema_version"] != 1:
        raise ValueError("Unsupported calibration manifest schema.")
    rows = []
    seen = set()
    for case in manifest["cases"]:
        if case["id"] in seen or type(case["expected_acceptable"]) is not bool:
            raise ValueError("Calibration labels must be unique and boolean.")
        seen.add(case["id"])
        receipt = json.loads((manifest_path.parent / case["receipt"]).read_text())
        visual, gate = read_verdict(receipt, case["selector"])
        details={}
        if case.get("geometry_receipt"):
            from unity_sculta_functional import evaluate_openings
            geometry_path=(manifest_path.parent/case["geometry_receipt"]).resolve()
            geometry_result=json.loads(geometry_path.read_text())
            successful=next(attempt for attempt in reversed(geometry_result["attempts"]) if attempt.get("status")=="passed")
            geometry=successful["geometry"]
            mesh=geometry_path.parent/f'attempt-{successful["attempt"]}'/"model.glb"
            details=evaluate_openings(mesh,geometry,{"dimensions_m":geometry["dimensions_m"],"functional_checks":case["functional_checks"]})
            gate=details["verified"]
        rows.append({**case,"visual_model_accepted":visual,"objective_gate_accepted":gate,
                     "combined_accepted":visual and gate if gate is not None else None,
                     **({"objective_details":details} if details else {})})
    comparable = [row for row in rows if row["objective_gate_accepted"] is not None]
    return {"scope":manifest["scope"],"cases":rows,
            "visual_model":confusion(rows,"visual_model_accepted"),
            "visual_model_on_comparable_cases":confusion(comparable,"visual_model_accepted"),
            "combined_on_comparable_cases":confusion(comparable,"combined_accepted")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(args.manifest)
    payload = json.dumps(result,indent=2)+"\n"
    if args.output:
        args.output.write_text(payload)
    else:
        print(payload,end="")


def run_visual_calibration_review(project, brief):
    """Admit a blind visual review of an existing prefab, with no mutation."""
    import os
    import re
    import time
    from unity_command_error import run_editor_eval
    from unity_sculta_workflow import visual_review
    from unity_m6_workflow import switch_model
    from unity_workflow_state import new_evidence, atomic_json, enter_child_budget, child_budget_usage, restore_scope
    match=re.search(r"\breview visual calibration prefab (Assets/[\w./-]+\.prefab) against target (.+)",brief,re.I|re.S)
    if not match: return None
    evidence=new_evidence()
    started=time.monotonic()
    previous,tokens,calls=enter_child_budget({"MODUFORGE_USAGE_JSONL":str(evidence/"usage.jsonl"),
        "MODUFORGE_TOOL_LEDGER":str(evidence/"tools.jsonl"),"MODUFORGE_WORKFLOW_DEADLINE":str(started+300),
        "MODUFORGE_WORKFLOW_TOKENS":"15000","MODUFORGE_WORKFLOW_TOOLS":"30"})
    result={"route":"visual_calibration","verified":False,"stage":"input","evidence":str(evidence),
            "brief":brief,"prefab":match[1],"criterion":match[2].strip('"')}
    try:
        path=(project/match[1]).resolve()
        if not path.is_relative_to(project/"Assets") or not path.is_file():
            raise ValueError("Calibration prefab must exist in the designated project.")
        names=[f"view-{index}.png" for index in range(4)]
        header="var prefabPath = "+json.dumps(match[1])+";\nvar renderPaths = new string[] {"+", ".join(json.dumps(str(evidence/name)) for name in names)+"};\n"
        code=Path(__file__).with_name("unity_prototype_render.cs").read_text().replace(
            "new UnityEngine.Color(0.22f,0.29f,0.36f)","new UnityEngine.Color(0.93f,0.91f,0.82f)")
        result["stage"]="render"
        run_editor_eval(project,header+code,90)
        result["stage"]="review"
        # Only the visual acceptance target and actual images reach Qwen-VL.
        # The prefab path, ground-truth label and objective geometry are withheld.
        review=visual_review(evidence,result["criterion"],tuple(names))
        result.update(verified=True,stage="complete",accepted=review["passed"],review=review)
    except (ValueError,OSError,TypeError,KeyError) as error:
        result["reason"]=str(error)
    finally:
        try:
            with restore_scope():
                switch_model("qwen3:latest")
        except (OSError,ValueError) as error:
            result.update(verified=False,reason=str(error))
        result["elapsed_seconds"]=round(time.monotonic()-started,3)
        result["observed_tokens"],result["observed_tool_calls"]=child_budget_usage(tokens,calls)
        atomic_json(evidence/"result.json",result)
        for key,value in previous.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
    return result
