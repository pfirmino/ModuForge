"""Collect the decisions that affect a new Unity game's implementation."""

import re
from unity_game_design import read_design_answers, missing_design

START = re.compile(
    r"\b(?:start|begin|bootstrap|build|create|implement|make|develop|design|set up)\b\s+(?:(?:me|us|developing|creating|building|designing)\s+)?"
    r"\b(?:a (?:(?!(?:for|in|on|of|with|to|object|prefab|scene|asset|script|component|controller|menu|camera|level)\b)[\w.-]+\s+){0,5}game(?!\s+(?:object|objects|scene|asset|controller|component|script|menu|camera))|"
    r"a new (?:(?:unity|2\.5d|2d|3d) ){0,2}(?:game|project|prototype)(?!\s+(?:object|scene|asset|controller))|"
    r"a (?:(?:simple|small|complete|playable|2\.5d|2d|3d) ){0,2}game(?!\s+(?:object|scene|asset|controller))|a (?:platformer|puzzle|racing|adventure|strategy|simulation|shooter|role.playing) game|(?:a |our |my )?(?:new )?game prototype|"
    r"(?:the|this|our|my) (?:unity )?(?:game|project) from scratch)\b"
    r"|^\s*(?:new game|new unity project|project kickoff)\b(?!\s+(?:object|scene|asset|controller))",
    re.I | re.M,
)
DIMENSION = r"\b(?:2\.5D|2D|3D)\b"
PERSPECTIVE = (
    r"\b(?:top[ -]?(?:down|view)|first[ -]person|third[ -]person|"
    r"side[ -]?(?:scroller|scrolling|view)|isometric)\b"
)
LOOP = re.compile(r"^\s*(?:genre(?:\s*(?:/|and)\s*core loop)?|core loop|gameplay)\s*:\s*(\S[^\n]*)", re.I | re.M)
VARIANT = re.compile(r"^\s*(?:variants?|game modes?)\s*:\s*(\S[^\n]*)", re.I | re.M)
QUESTIONS = {
    "dimension": "Is the game 2D, 3D, or 2.5D?",
    "perspective": "What perspective and controller should it use? Examples include top-down, side-scrolling, first-person, third-person, and isometric.",
    "core_loop": "What genre is it, and what does the player do repeatedly?",
    "variants": "Which variants matter for the first playable version, such as single-player or multiplayer, fixed levels or procedural runs, or touch versus keyboard? Say none if no variant needs to be decided yet.",
}


def kickoff(brief, context):
    brief = brief.strip().removeprefix('"').removesuffix('"')
    if START.search(brief):
        source = brief
    elif "Project kickoff confirmed" in context and not (read_design_answers(brief) or LOOP.search(brief) or VARIANT.search(brief)):
        return None
    elif "Project kickoff pending" in context:
        source = context + "\n" + brief
    elif (START.search(context) and not re.match(r"^\s*(?:add|attach|change|fix|move|place|wire)\b", brief, re.I)
          and (re.search(DIMENSION, brief, re.I) or re.search(PERSPECTIVE, brief, re.I)
               or LOOP.search(brief) or VARIANT.search(brief) or read_design_answers(brief)
               or re.match(r"^\s*(?:go ahead|proceed|continue|build it|start implementation|implement it)\b", brief, re.I))):
        source = context + "\n" + brief
    else:
        return None

    answers = {}
    for key, pattern in (("dimension", DIMENSION), ("perspective", PERSPECTIVE)):
        choices = re.findall(pattern, source, re.I)
        # Multiple alternatives in a turn are ambiguous unless the user provides a new explicit choice.
        if len(set(choice.lower().replace("-", "").replace(" ", "") for choice in choices)) == 1:
            answers[key] = choices[-1]
        explicit = re.findall(rf"^\s*{key}\s*:\s*({pattern})\s*[.!]?\s*$", source, re.I | re.M)
        if explicit:
            answers[key] = explicit[-1]
    for key, pattern in (("core_loop", LOOP), ("variants", VARIANT)):
        matches = pattern.findall(source)
        if matches:
            answers[key] = matches[-1].strip()

    if answers.get("core_loop", "").casefold() in {"none", "n/a", "tbd", "unknown"}:
        answers.pop("core_loop", None)
    answers.update(read_design_answers(source))
    questions = {key: question for key, question in QUESTIONS.items() if key not in answers}
    questions.update(missing_design(answers))
    return {"route": "kickoff", "executed": False, "answers": answers, "questions": questions, "required_render_pipeline": "URP",
            "ready": not questions, "game_design_required": True}
