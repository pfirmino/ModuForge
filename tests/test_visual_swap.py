"""Regression checks for explicit material-map routing."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from unity_visual_swap import requested_property, supports_visual_swap


class VisualSwapTests(unittest.TestCase):
    def test_requested_normal_map_beats_preservation_clause(self):
        self.assertEqual(requested_property("Replace the normal-map texture. Preserve the base color map."),
                         "_BumpMap")

    def test_base_color_cannot_be_confused_with_normal_map_preservation(self):
        self.assertEqual(requested_property("Replace the base color texture. Keep the normal map."),
                         "_BaseMap")

    def test_data_maps_resolve_to_exact_urp_property(self):
        for text, expected in [("metallic map","_MetallicGlossMap"),
                               ("occlusion map","_OcclusionMap"),
                               ("emission map","_EmissionMap")]:
            self.assertEqual(requested_property("Replace the "+text), expected)

    def test_mesh_brief_with_preservation_clause_keeps_mesh_route(self):
        self.assertFalse(supports_visual_swap("Replace the visual model with a GLB. Preserve texture maps."))
        self.assertTrue(supports_visual_swap("Replace the base color texture with the imported texture."))
        self.assertTrue(supports_visual_swap("Replace visual geometry using the verified replacement variant."))

    def test_multiple_maps_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "one texture map"):
            requested_property("Replace the normal map and emission map.")
