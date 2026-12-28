"""Game design gate regression tests, independent of Unity and model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from unity_game_design import check_design, DESIGN_QUESTIONS
from unity_project_kickoff import kickoff


ANSWER_TEXT = """Dimension: 2D
Perspective: side-view
Core loop: Platform puzzle; reach the switch and return.
Variants: single player keyboard.
Player: a courier
Goal: restore power
Objectives: activate the terminal to open the exit
Interactions: Move -> arrow keys and floor; Activate -> E and terminal
Feedback: Move -> avatar movement and footsteps; Activate -> switch glow or blocked cue
Rules: obstacles and limited energy create a route challenge
Outcomes: exit after activation; restart on energy depletion
Progression: checkpoints unlock new routes
Buffs: speed boost for 3 seconds, blue trail, no stacking
Debuffs: slow zone while inside, purple indicator, clears on exit
Juice: brief terminal flash and impact animation
Accessibility: remappable input and non-color-only status icons
"""


class DesignTests(unittest.TestCase):
    def test_new_game_requires_design(self):
        answer = kickoff("Create a new 2D platformer game", "")
        self.assertFalse(answer["ready"])
        self.assertIn("player", answer["questions"])
        self.assertIn("juice", answer["questions"])

    def test_complete_foundation(self):
        answer = kickoff("Create a new game\n" + ANSWER_TEXT, "")
        self.assertTrue(answer["ready"], answer["questions"])

    def test_feedback_for_every_action(self):
        answer = kickoff("Create a new game\n" + ANSWER_TEXT.replace("; Activate -> switch glow or blocked cue", ""), "")
        self.assertFalse(answer["ready"])
        self.assertIn("activate", answer["questions"]["feedback"])

    def test_pending_game_does_not_bypass_gate(self):
        answer = kickoff("Go ahead and implement it", "Project kickoff pending\nPlayer: courier")
        self.assertFalse(answer["ready"])
        self.assertIn("goal", answer["questions"])

    def test_independent_asset_task_unaffected(self):
        self.assertIsNone(kickoff("Add a car prefab to Assets/Scenes/Test.unity", ""))
        self.assertIsNone(kickoff("Create a controller for a 2D game", ""))
        self.assertIsNone(kickoff("Create a new game object", ""))

    def test_design_structure_and_receipt_coverage(self):
        answers = kickoff("Create a new game\n" + ANSWER_TEXT, "")["answers"]
        requirements = []
        for category in DESIGN_QUESTIONS:
            actions = ["Move", "Activate"] if category in {"interactions", "feedback"} else [None]
            for action in actions:
                row = {"id": f"{category}-{action or 'base'}", "category": category,
                       "criterion": "Observe the approved measurable response",
                       "method": "runtime", "checks": [{"pointer": "/runtime/response", "equals": True}]}
                if action:
                    row["action"] = action
                requirements.append(row)
        design = {"answers": answers, "scene": "Assets/Game.unity", "requirements": requirements}
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            self.assertTrue(check_design(project, design)["design_complete"])
            self.assertFalse(check_design(project, design)["implementation_verified"])
            receipt = project / "verified.json"
            evidence = {row["id"]: receipt.name for row in requirements}
            receipt.write_text(json.dumps({"scene": design["scene"], "verified": True, "runtime": {"response": False}}))
            self.assertFalse(check_design(project, design, evidence)["implementation_verified"])
            receipt.write_text(json.dumps({"scene": design["scene"], "verified": True, "runtime": {"response": True}}))
            self.assertTrue(check_design(project, design, evidence)["implementation_verified"])
            design["requirements"] = [row for row in requirements if row["id"] != "feedback-Move"]
            self.assertFalse(check_design(project, design, evidence)["design_complete"])


if __name__ == "__main__":
    unittest.main()
