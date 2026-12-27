"""Evaluate rendered Unity prototypes with the local Qwen vision model."""

import base64
import json
import re
from urllib.request import Request, urlopen

from unity_request_route import object_schema, record_usage
from unity_workflow_state import check_token_budget, remaining_time, record_tool

MODEL = "qwen3-vl:8b-instruct-q4_K_M"
CRITERIA = ("recognizable", "landmarks_visible", "coherent_parts", "appropriate_palette")
SCHEMA = object_schema({
    **{key: {"type": "boolean"} for key in CRITERIA},
    "missing_or_unclear_landmarks": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
    "observations": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 3},
})


def ollama(path, payload):
    if path == "chat":
        check_token_budget()
    record_tool("ollama." + path)
    request = Request("http://127.0.0.1:11434/api/" + path, data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    # A cold vision model can take substantially longer to load while Unity imports shaders.
    # Keep a bounded deadline that accommodates model loading without concurrent models.
    timeout = 240 if payload.get("model") == MODEL and path == "chat" else 90
    with urlopen(request, timeout=remaining_time(timeout)) as response:
        return json.load(response)


def review_prototype(image_paths, brief):
    images = [base64.b64encode(path.read_bytes()).decode() for path in image_paths]
    if not images or any(not value for value in images):
        raise ValueError("The visual review requires readable renders.")
    known_landmarks = {"eyes": r"\beyes?\b", "ears": r"\bears?\b",
                       "muzzle": r"\bmuzzle\b", "tail": r"\btail\b", "limbs": r"\b(?:limbs|arms|legs)\b",
                       "ponytail": r"\bpony[ -]*tails?\b"}
    body_brief = re.sub(known_landmarks["ponytail"], "", brief, flags=re.I)
    required = [name for name, pattern in known_landmarks.items()
                if re.search(pattern, body_brief if name == "tail" else brief, re.I)]
    landmark_schema = object_schema({name: {"type": "string", "enum": [
        "front", "three-quarter", "rear", "missing_or_unclear",
    ]} for name in required})
    schema = object_schema({**SCHEMA["properties"], "landmark_views": landmark_schema})
    ollama("generate", {"model": "qwen3:latest", "keep_alive": 0})
    envelope = ollama("chat", {
        "model": MODEL, "stream": False, "keep_alive": 0, "think": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 12288, "num_predict": 850},
        "format": schema,
        "messages": [{"role": "user", "images": images, "content": (
            "Review an early graybox built from colored Unity primitives. The goal is a recognizable gameplay "
            "placeholder. Accept obvious primitive seams, simple blocky proportions, and flat colors. Do not grade "
            "fine anatomy, surface detail, texturing, lighting polish, or finished illustration quality. "
            "Use only visible evidence in the front, three-quarter and rear views, in that order. "
            "Consider silhouette and visible landmark cues together. Mark recognizable true if a player could "
            "identify the requested subject from the rendered form. Mark landmarks_visible true only when the "
            "subject-defining features requested in the brief can actually be seen across the views. Eyes need to "
            "contrast visibly against surrounding fur; ears need to read as distinct features. List every required "
            "landmark that is absent or uncertain under missing_or_unclear_landmarks. For each named landmark "
            "in landmark_views, select the view that supplies clear evidence or choose missing_or_unclear. "
            "Do not infer features from the brief or substitute a different body part for the requested feature. If the brief calls for a tail "
            "and you cannot see it in any view, list tail and set landmarks_visible false. A body tail must "
            "attach at the hips; a hair ponytail must attach at the back of the head. Mark the landmark "
            "unclear if its attachment height cannot be confirmed. Missing required geometry "
            "is never a minor omission. Mark coherent_parts "
            "false only for gaps, burial, or proportions that prevent the parts from reading as the intended object. Judge palette "
            "appropriateness separately. Use false when the evidence is ambiguous. Give concrete observations "
            "and say which view shows each problem. Return at most three short observations, one sentence each. "
            "The artist's intent does not count as evidence. Brief: " + brief
        )}],
    })
    record_usage("prototype visual review", envelope)
    review = json.loads(envelope["message"]["content"])
    if set(review) != {*CRITERIA, "observations", "missing_or_unclear_landmarks", "landmark_views"} or any(type(review[key]) is not bool for key in CRITERIA):
        raise ValueError("Invalid vision acceptance response.")
    if not isinstance(review["observations"], list) or not review["observations"] or not all(
        isinstance(observation, str) and observation.strip() for observation in review["observations"]
    ):
        raise ValueError("Vision review did not provide visual evidence.")
    missing = review["missing_or_unclear_landmarks"]
    if not isinstance(missing, list) or not all(isinstance(item, str) and item.strip() for item in missing):
        raise ValueError("Invalid missing-landmark list.")
    views = review["landmark_views"]
    if not isinstance(views, dict) or set(views) != set(required) or any(
        value not in ("front", "three-quarter", "rear", "missing_or_unclear") for value in views.values()
    ):
        raise ValueError("The visual review did not cover each required landmark.")
    if missing or "missing_or_unclear" in views.values():
        review["landmarks_visible"] = False
    return {"model": MODEL, "passed": all(review[key] for key in CRITERIA), **review}
