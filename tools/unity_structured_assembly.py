"""Local structured-output fallback for an assembly phase that made no tool call."""

import json
from pathlib import Path
from urllib.request import Request, urlopen

from unity_request_route import record_usage


def select_arguments(brief, context, schema, tool_name):
    single = tool_name in {"unity_scene_create_scene", "unity_scene_create_primitive",
                           "unity_prefab_ensure_component", "unity_scene_assign_color_material"}
    limit = 1 if single or "Return exactly one call." in brief else 8
    if tool_name == "unity_scene_create_primitive":
        brief += "\nThis operation adds only the floor. The default scene template already created the camera and light."
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps({
            "model": "qwen3:latest", "stream": False, "think": False,
            "options": {"temperature": 0, "seed": 42, "num_predict": 1800},
            "format": {
                "type": "object", "required": ["calls"], "additionalProperties": False,
                "properties": {"calls": {"type": "array", "minItems": 1, "maxItems": limit, "items": schema}},
            },
            "messages": [
                {"role": "system", "content": (
                    "Select arguments for the one named Unity operation. Return a calls array of argument objects "
                    "only. Use enough distinct calls to fulfill this operation in the brief. Use literal project "
                    "paths and observed hierarchy names, and preserve the other objects and assets. "
                    "Use only the exact prefab candidates listed in the observed data. Use root hierarchy paths with a leading slash. "
                    "Return arguments only for the operation named here, never source code. Operation: " + tool_name
                    + "\nArguments schema: " + json.dumps(schema)
                )},
                {"role": "user", "content": brief + "\n\nObserved project data:\n" + json.dumps(context)},
            ],
        }).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=90) as response:
        envelope = json.load(response)
    record_usage("structured assembly", envelope)
    calls = json.loads(envelope["message"]["content"])["calls"]
    if not isinstance(calls, list) or not 1 <= len(calls) <= limit or not all(isinstance(item, dict) for item in calls):
        raise ValueError("Structured Unity selection returned an invalid number of argument objects.")
    return calls, {
        "input_tokens": envelope.get("prompt_eval_count"),
        "output_tokens": envelope.get("eval_count"),
    }


def run_structured_phase(brief, phase_tools, catalog, context, execute, evidence):
    receipts = []
    audit_path = Path(evidence) / "structured-calls.jsonl"
    with audit_path.open("w") as audit:
        for name in phase_tools:
            selected = context.get("required_values", {}).get(name)
            requests = [(None, None)] if not selected else [(selected["key"], value) for value in selected["values"]]
            for key, value in requests:
                schema = catalog[name]
                instruction = brief
                if key is not None:
                    schema = {**schema, "properties": {**schema["properties"], key: {"type": "string", "enum": [value]}}}
                    instruction += f"\nThis individual call must use {key} = {value}. Return exactly one call."
                calls, usage = select_arguments(instruction, {**context, "phase_receipts": receipts}, schema, name)
                if key is not None and (len(calls) != 1 or calls[0].get(key) != value):
                    raise ValueError(f"Expected one {name} call for {value}.")
                print(json.dumps({"tool": name, "arguments": calls, "usage": usage}), file=audit, flush=True)
                for arguments in calls:
                    try:
                        result = execute(name, arguments, receipts)
                    except ValueError as error:
                        spatial_rejection = name == "unity_scene_instantiate_prefab" and any(
                            reason in str(error) for reason in (
                                "placement extends beyond the support", "position overlaps the obstacle",
                            )
                        )
                        if not spatial_rejection:
                            raise
                        correction = (instruction + "\nUnity rejected the first position and rolled back the edit. "
                                      "Keep the same instance name and prefab. Choose a different valid position. "
                                      "Return exactly one call. " + str(error).split("\n", 1)[0])
                        corrected, retry_usage = select_arguments(
                            correction, {**context, "phase_receipts": receipts}, schema, name
                        )
                        if len(corrected) != 1 or any(corrected[0].get(k) != arguments.get(k)
                                                      for k in ("scene", "name", "prefab")):
                            raise ValueError("Placement retry must preserve the scene, name and prefab.") from error
                        print(json.dumps({"tool": name, "retry": corrected[0], "usage": retry_usage}), file=audit, flush=True)
                        result = execute(name, corrected[0], receipts)
                    if result.get("verified") is not True:
                        raise ValueError(f"Unity did not verify {name}. Evidence: {audit_path}")
                    receipt = {"tool": name, **{
                        key: value for key, value in result.items() if key not in {"changed", "verified"}
                    }}
                    print(json.dumps({"receipt": receipt}), file=audit, flush=True)
                    if receipt not in receipts:
                        receipts.append(receipt)
    return {"evidence": str(evidence), "receipts": receipts}
