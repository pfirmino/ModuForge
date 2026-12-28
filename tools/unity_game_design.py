"""Mandatory game-design decisions and evidence-based acceptance checks."""
import json
from pathlib import Path
import re


DESIGN_QUESTIONS = {
    "player": "Player: who or what does the player control, and what is their role?",
    "goal": "Goal: what is the overarching purpose of the game?",
    "objectives": "Objectives: what concrete tasks and interaction objects lead to that goal?",
    "interactions": "Interactions: list each action and its input/target, as Action -> input and target; ...",
    "feedback": "Feedback: for every action above, list Action -> visible, audible or other response, including blocked actions; ...",
    "rules": "Rules: what constraints, challenges, costs and meaningful decisions govern play?",
    "outcomes": "Outcomes: how does the player succeed, fail, restart, or end a session?",
    "progression": "Progression: what changes, rewards, or mastery motivate play? Describe why if progression is unnecessary.",
    "buffs": "Buffs: what positive modifiers exist, with triggers, effects, duration and feedback? Say none and explain if inapplicable.",
    "debuffs": "Debuffs: what negative modifiers exist, with triggers, effects, duration and feedback? Say none and explain if inapplicable.",
    "juice": "Juice: how should the important actions feel responsive, readable and satisfying through timing, animation, VFX, sound or UI?",
    "accessibility": "Accessibility: what input, legibility, accessibility and feedback alternatives must the prototype support?",
}

# Explicit labeled decisions are reliable across models and can be resumed
# without guessing the player's intended mechanics.
DESIGN_LABELS = {
    "player": "player(?: role| avatar)?",
    "goal": "goal|game goal",
    "objectives": "objectives?|interaction objects",
    "interactions": "interactions?|player actions?|actions",
    "feedback": "feedback|action feedback",
    "rules": "rules|rules and challenge",
    "outcomes": "outcomes?|win and lose|success and failure",
    "progression": "progression|rewards",
    "buffs": "buffs?",
    "debuffs": "debuffs?",
    "juice": "juice|game feel",
    "accessibility": "accessibility|controls and accessibility",
}


def read_design_answers(source):
    answers = {}
    for key, label in DESIGN_LABELS.items():
        matches = re.findall(rf"^\s*(?:[-*]\s*)?(?:{label})\s*:\s*(\S[^\n]*)", source, re.I | re.M)
        if matches:
            answers[key] = matches[-1].strip()
    return answers


def action_map(value):
    if not isinstance(value, str):
        return {}
    actions = {}
    for entry in value.split(";"):
        entry = entry.strip()
        if "->" not in entry:
            return {}
        name, detail = (item.strip() for item in entry.split("->", 1))
        key = name.casefold()
        if not name or not detail or key in actions:
            return {}
        actions[key] = detail
    return actions


def missing_design(answers):
    missing = {}
    for key, question in DESIGN_QUESTIONS.items():
        value = answers.get(key)
        if not isinstance(value, str) or not value.strip() or value.strip().casefold() in {"tbd", "unknown", "n/a", "?", "none"}:
            missing[key] = question
    interactions = action_map(answers.get("interactions", ""))
    feedback = action_map(answers.get("feedback", ""))
    if not interactions:
        missing["interactions"] = DESIGN_QUESTIONS["interactions"]
    if not feedback:
        missing["feedback"] = DESIGN_QUESTIONS["feedback"]
    elif interactions.keys() != feedback.keys():
        absent = sorted(interactions.keys() - feedback.keys())
        extra = sorted(feedback.keys() - interactions.keys())
        missing["feedback"] = f"Match feedback to every declared action. Missing: {', '.join(absent) or 'none'}; unmatched: {', '.join(extra) or 'none'}."
    return missing


def json_pointer(document, pointer):
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ValueError("Evidence check requires an explicit JSON pointer.")
    value = document
    for token in pointer[1:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def check_design(project, design, evidence=None, evidence_roots=()):
    """Check design completeness and independently supplied verifier receipts.

    The same approved contract and expected values must be used before and
    after implementation. This checker never manufactures gameplay evidence.
    """
    answers = design.get("answers", {})
    if not isinstance(answers, dict):
        raise ValueError("Design answers must be an object.")
    missing = missing_design(answers)
    requirements = design.get("requirements", [])
    errors = []
    results = []
    categories = set()
    ids = set()
    feedback_actions = set()
    interaction_actions = set()
    if not isinstance(requirements, list):
        raise ValueError("Requirements must be an array.")
    for requirement in requirements:
        identifier = requirement["id"]
        category = requirement["category"]
        if not isinstance(identifier, str) or not identifier or identifier in ids or category not in DESIGN_QUESTIONS:
            raise ValueError("Each requirement needs a unique ID and a known design category.")
        ids.add(identifier)
        categories.add(category)
        if category == "feedback":
            feedback_actions.add(requirement.get("action", "").casefold())
        if category == "interactions":
            interaction_actions.add(requirement.get("action", "").casefold())
        method = requirement.get("method")
        checks = requirement.get("checks", [])
        if not isinstance(requirement.get("criterion"), str) or not requirement["criterion"].strip() or method not in {"saved", "runtime", "visual", "human"}:
            errors.append(f"{identifier}: specify an observable criterion and verification method.")
        if category in {"interactions", "feedback", "outcomes"} and method not in {"runtime", "human"}:
            errors.append(f"{identifier}: behavior requires runtime or human play evidence.")
        if method != "human" and (not isinstance(checks, list) or not checks):
            errors.append(f"{identifier}: define expected receipt checks before implementation.")
        elif method != "human":
            for check in checks:
                if set(check) != {"pointer", "equals"} or not isinstance(check["pointer"], str) or not check["pointer"].startswith("/"):
                    errors.append(f"{identifier}: each check requires a JSON pointer and expected value.")
    for key in DESIGN_QUESTIONS.keys() - categories:
        errors.append(f"Missing acceptance requirement for {key}.")
    actions = action_map(answers.get("interactions", ""))
    for category, covered in (("interaction", interaction_actions), ("feedback", feedback_actions)):
        if set(actions) != covered:
            errors.append(f"Require {category} acceptance for each action: {', '.join(sorted(set(actions) - covered)) or 'unmatched actions'}.")
    complete = not missing and not errors
    if evidence is not None and not isinstance(evidence, dict):
        raise ValueError("Evidence must map requirement IDs to receipt paths.")
    if evidence is not None and (not isinstance(design.get("scene"), str) or not re.fullmatch(r"Assets/[\w ./-]+\.unity", design["scene"])):
        errors.append("Declare the specific game scene before evaluating implementation evidence.")
        complete = False
    if evidence is not None and complete:
        allowed = [project.resolve(), *(Path(root).resolve() for root in evidence_roots)]
        scene = design.get("scene")
        for requirement in requirements:
            identifier = requirement["id"]
            method = requirement["method"]
            row = {"id": identifier, "method": method, "status": "pending"}
            results.append(row)
            if method == "human":
                row["status"] = "human_review_required"
                continue
            supplied = evidence.get(identifier)
            if not supplied:
                continue
            try:
                path = (project / supplied).resolve()
                if not path.is_file() or path.suffix != ".json" or not any(path.is_relative_to(root) for root in allowed):
                    raise ValueError("Receipt must be an existing JSON file within the project or harness evidence root.")
                receipt = json.loads(path.read_text())
                if not isinstance(receipt, dict) or not any(receipt.get(key) is True for key in ("verified", "passed", "success")):
                    raise ValueError("Receipt does not report a successful independent verification.")
                if scene and scene not in (receipt.get("scene"), receipt.get("asset"), receipt.get("target"), receipt.get("plan", {}).get("scene")):
                    raise ValueError("Receipt does not identify the declared game scene.")
                matches = all(json_pointer(receipt, check["pointer"]) == check["equals"] for check in requirement["checks"])
                row.update(status="passed" if matches else "failed", receipt=str(path))
            except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError) as error:
                row.update(status="failed", reason=str(error))
    return {"design_complete": complete, "missing": missing, "errors": errors,
            "implementation_verified": bool(complete and results and all(row["status"] == "passed" for row in results)),
            "requirements": results}
