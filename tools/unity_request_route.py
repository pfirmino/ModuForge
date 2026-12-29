"""Classify direct Unity requests with a bounded, local Ollama exchange."""
import json
import os
import re
from urllib.request import Request, urlopen
from unity_workflow_state import check_token_budget, remaining_time, record_tool

PHASES = ("Programming", "Scene", "Placement", "Materials", "Wiring")
READ_ONLY = ("answer", "clarify", "discovery")
ASSEMBLY = ("assembly",)
PROGRAMMING = ("programming", "programming_then_assembly", "workflow")

ACTION = re.compile(
    r"\b(add|apply|assemble|assign|attach|bind|build|change|connect|create|edit|ensure|fix|generate|"
    r"instantiate|make|move|place|rename|replace|reset|rotate|set|update|wire|write)\b", re.I,
)
EXPLANATION = re.compile(
    r'^\s*["\x27]?(what|why|how (?:does|do|did|would|should)|should|is it|would it|explain|describe|(?:can|could|would) you (?:explain|describe))\b', re.I,
)
NO_CHANGES = re.compile(
    r"\b(?:make no changes|without (?:inspecting|changing|modifying|editing)|"
    r"(?:do not|don't) (?:inspect|change|modify|edit) (?:anything|the project)|"
    r"explain only|question only|read.only(?!\s+(?:[\w]+\s+)?(?:property|field|member|reference)\b))\b", re.I,
)
SOURCE = re.compile(r"\b(?:c#|c.sharp|code|scripts?|controller)\b|\.cs\b", re.I)

INSTRUCTIONS = """Choose the route for the latest request. Prior context only resolves references.
answer: explanation or discussion requiring no project inspection.
clarify: the requested action or target cannot be resolved.
discovery: inspect the project without edits.
assembly: change Unity assets/scenes using existing assets and existing scripts.
When a brief explicitly requests creating or saving an output, preliminary discovery
and preservation of source assets are requirements of the write workflow, not a discovery-only request.
programming: explicitly create or edit C# only.
programming_then_assembly: create or edit C#, then perform Editor changes.
workflow: complete new-scene brief with C# creation or edits, scene setup, prefab placement,
new material assignment and Inspector wiring. Attaching an existing script goes to assembly.
Return only the route. A question about how to make a change must not execute that change."""


def record_usage(source, envelope):
    path = os.environ.get("MODUFORGE_USAGE_JSONL")
    if path:
        with open(path, "a", encoding="utf-8") as audit:
            print(json.dumps({"source": source, "input": envelope.get("prompt_eval_count"),
                              "output": envelope.get("eval_count")}), file=audit)


def structured_reply(instructions, brief, context, schema, tokens, *, timeout=90, think=False, seed=42):
    check_token_budget()
    record_tool("ollama.chat")
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps({
            "model": "qwen3:latest", "stream": False, "think": think, "keep_alive": "5m",
            "options": {"temperature": 0, "seed": seed, "num_predict": tokens},
            "format": schema,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": f"Earlier context:\n{context}\n\nLatest request:\n{brief}"},
            ],
        }).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=remaining_time(timeout)) as response:
        envelope = json.load(response)
    record_usage("routing", envelope)
    return json.loads(envelope["message"]["content"])


def object_schema(properties):
    return {"type": "object", "additionalProperties": False,
            "required": list(properties), "properties": properties}


def classify_request(brief, context):
    if EXPLANATION.match(brief):
        return "answer", {}
    # Explicit source-only requests should never be misclassified as discovery
    # because their description mentions inspection, testing, or serialized references.
    if (not NO_CHANGES.search(brief)
            and re.search(r"\bAssets/[\w./-]+\.cs\b", brief, re.I)
            and not re.search(r"\bAssets/[\w./-]+\.(?:prefab|unity)\b", brief, re.I)
            and re.search(r"\bonly\s+(?:create|write|generate|implement|edit|update|modify)\b", brief,re.I)
            and re.search(r"\b(?:script|C#|source|compile)\b",brief,re.I)):
        return "programming", {}
    allowed = READ_ONLY
    if ACTION.search(brief) and not NO_CHANGES.search(brief):
        allowed += ASSEMBLY
        if SOURCE.search(brief + "\n" + context):
            allowed += PROGRAMMING
    route = structured_reply(INSTRUCTIONS, brief, context, object_schema({
        "route": {"type": "string", "enum": list(allowed)},
    }), 64)["route"]
    if route not in allowed:
        raise ValueError("The local classifier returned an unauthorized Unity route.")
    if route not in {"workflow", "programming_then_assembly"}:
        return route, {}

    names = PHASES if route == "workflow" else ("Programming", "Wiring")
    sections = structured_reply(
        "Split the latest Unity brief into the named phases. Programming covers source work only. "
        "For two phases, put all Editor work in Wiring. Preserve names, paths, values and all relevant "
        "restrictions. Infer no additional work. Prior context only resolves references. Return one string per phase.",
        brief, context, object_schema({name: {"type": "string"} for name in names}), 1500,
    )
    if set(sections) != set(names) or not all(isinstance(value, str) and value.strip() for value in sections.values()):
        raise ValueError("The local classifier did not provide the required Unity phases.")
    return route, sections
