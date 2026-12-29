"""Guard the supplied character roles against unrelated model substitution."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from unity_rig_replace import named_model


class RigRoleTests(unittest.TestCase):
    def test_character_name_variant(self):
        self.assertTrue(named_model("Assets/Characters/WarrockCharacter/Warrok W Kurniawan.fbx",
                                    "Replace Vampire with Warock"))

    def test_unrequested_generated_model_is_rejected(self):
        self.assertFalse(named_model("Assets/Scenes/M8WarrockRig-Rig/ReplacementHumanoid.fbx",
                                     "Replace Vampire with the non-rigged car model"))
