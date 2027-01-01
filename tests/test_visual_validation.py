"""Targeted M8.5 functional and surface-routing regression checks."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from unity_visual_calibration import evaluate
from unity_sculta_surfaces import select_surfaces
from unity_sculta_families import compile_family

ROOT=Path(__file__).resolve().parents[1]
BENCHMARK=ROOT/"documentation/benchmarks/m8-broader-modeling-2026-12-31"


class VisualValidationTests(unittest.TestCase):
    def test_blind_geometry_accepts_and_rejects_independently(self):
        result=evaluate(BENCHMARK/"held-out-cases.json")
        self.assertEqual(result["combined_on_comparable_cases"]["true_positive"],3)
        self.assertEqual(result["combined_on_comparable_cases"]["true_negative"],3)
        self.assertEqual(result["combined_on_comparable_cases"]["false_positive"],0)
        self.assertTrue(all(row["objective_gate_accepted"]==row["expected_acceptable"] for row in result["cases"]))

    def test_normal_discovery_does_not_replace_base_color_candidates(self):
        plan={"parts":[{"name":"First"},{"name":"Second"}]}
        base="Assets/wood_grain-Texture.asset"
        normal="Assets/wood_grain-Normal.asset"
        treatment={"pattern":"wood_grain","finish":"matte","tiling":"medium","normal_map":True,"normal_strength":"medium"}
        with tempfile.TemporaryDirectory() as directory, patch("unity_sculta_surfaces.discover_matching_textures",return_value=[base]), patch("unity_sculta_surfaces.discover_normal_maps",return_value=[normal]), patch("unity_sculta_surfaces.structured_reply",return_value={"First":dict(treatment),"Second":dict(treatment)}):
            result=select_surfaces(plan,"Use wood grain and normal maps.",Path(directory))
        for surface in result.values():
            self.assertEqual(surface["asset"],base)
            self.assertEqual(surface["normal_asset"],normal)

    def test_shelving_count_and_declared_clearances(self):
        parameters={"shelf_count":3,"panel_thickness":"medium","edge_bevel":"small","frame_color":"charcoal","shelf_color":"warm_wood"}
        plan=compile_family("open_shelving",parameters,[2,.7,2.2])
        self.assertEqual(sum(p["name"].startswith("Shelf") for p in plan["parts"]),3)
        self.assertEqual(sum(not p["occupied"] for p in plan["functional_checks"]),2)

    def test_visual_verdict_normalizes_only_unambiguous_no_defect_text(self):
        from unity_sculta_workflow import normalize_visual_review, REVIEW_KEYS
        base={key:True for key in REVIEW_KEYS}
        base.update(proportions_correct=True,observations=["Visible arch."],identified_object="arch")
        accepted=normalize_visual_review({**base,"defects":["No material defects observed in the geometry or rendering."]})
        self.assertTrue(accepted["passed"])
        self.assertEqual(accepted["defects"],[])
        self.assertEqual(len(accepted["raw_defects"]),1)
        rejected=normalize_visual_review({**base,"defects":["No defects observed.","The opening is blocked."]})
        self.assertFalse(rejected["passed"])
        self.assertEqual(len(rejected["defects"]),2)
        rejected=normalize_visual_review({**base,"features_visible":False,"defects":[]})
        self.assertFalse(rejected["passed"])

    def test_visual_review_retries_truncated_and_incomplete_verdicts(self):
        from unity_sculta_workflow import visual_review, normalize_visual_review, REVIEW_KEYS
        complete={key:True for key in REVIEW_KEYS}
        complete.update(proportions_correct=True,observations=["Visible arch."],identified_object="arch",defects=[])
        with self.assertRaises(ValueError):
            normalize_visual_review({**complete,"recognizable":"true"})
        with self.assertRaises(ValueError):
            normalize_visual_review({**complete,"defects":"none"})
        with tempfile.TemporaryDirectory() as directory:
            with patch("unity_sculta_workflow._visual_review_once",side_effect=[json.JSONDecodeError("truncated","{",1),normalize_visual_review(complete)]) as inference:
                result=visual_review(Path(directory),"Review an arch.")
            self.assertTrue(result["passed"])
            self.assertEqual(inference.call_count,2)
            self.assertTrue((Path(directory)/"review-invalid-preview.json").is_file())
            with patch("unity_sculta_workflow._visual_review_once",side_effect=ValueError("invalid schema")) as inference:
                with self.assertRaises(ValueError):
                    visual_review(Path(directory),"Review an arch.")
                self.assertEqual(inference.call_count,2)

    def test_environment_discovery_ignores_generic_layout_words(self):
        from unity_environment_scene import explicit_prefab_matches
        paths=["Assets/Ground.prefab","Assets/Floor.prefab","Assets/Platform.prefab","Assets/M85Arch.prefab","Assets/M85Shelf.prefab"]
        self.assertEqual(set(explicit_prefab_matches(paths,"Arrange M85Arch and M85Shelf grounded on a stone floor with a ground platform.")),{"Assets/M85Arch.prefab","Assets/M85Shelf.prefab"})
        self.assertEqual(explicit_prefab_matches(paths,"Use the Ground prefab."),["Assets/Ground.prefab"])
        self.assertEqual(explicit_prefab_matches(paths,"Use Assets/Floor.prefab and a ground platform."),["Assets/Floor.prefab"])
        with self.assertRaises(ValueError):
            explicit_prefab_matches(paths,"Use Assets/Missing.prefab.")

    def test_expected_grounded_glb_coordinate_checks(self):
        from unity_sculta_functional import evaluate_openings
        # Replay an independently accepted exported arch and a solid-wall reject
        # with the same normalized functional target, without model inference.
        for name,expected in (("arch-normal-repeat",True),("solid-wall-fixture",False)):
            root=BENCHMARK/name
            receipt=json.loads((root/"result.json").read_text())
            attempt=next(row for row in receipt["attempts"] if row["status"]=="passed")
            plan={"dimensions_m":attempt["geometry"]["dimensions_m"],"functional_checks":[
                {"x":0,"y":-.25,"occupied":False},{"x":-.43,"y":-.25,"occupied":True},
                {"x":.43,"y":-.25,"occupied":True}]}
            self.assertEqual(evaluate_openings(root/f"attempt-{attempt['attempt']}"/"model.glb",attempt["geometry"],plan)["verified"],expected)
