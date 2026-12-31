import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from unity_reference_modeling import SPEC, DEST, REQUEST, SCENE_SCHEMA, PART_SCHEMA, validate_scene, validate_parts


class ReferenceModelingTests(unittest.TestCase):
    def test_paths_survive_cli_quote_normalization(self):
        for quote in ('"', ''):
            request = f'Model the individual reference assets from {quote}/tmp/run/scene-spec.json{quote} in {quote}Assets/Reference/Side{quote}.'
            self.assertTrue(REQUEST.search(request))
            self.assertEqual((SPEC.search(request)[1] or SPEC.search(request)[2]), '/tmp/run/scene-spec.json')
            self.assertEqual(DEST.search(request)[1], 'Assets/Reference/Side')

    def test_reference_handoff_schema(self):
        folder = Path(__file__).resolve().parents[1] / 'documentation/benchmarks/m8-reference-interpretation-2026-12-29'
        for fixture in ('side-path', 'perspective-attachment'):
            spec = json.loads((folder/fixture/'scene-spec.json').read_text())
            canonical = {key: spec[key] for key in SCENE_SCHEMA['properties']}
            fields = SCENE_SCHEMA['properties']['objects']['items']['properties']
            canonical['objects'] = [{key: item[key] for key in fields} for item in spec['objects']]
            validate_scene(canonical)
            for item in spec['objects']:
                parts = dict(item['modeling'])
                fields = PART_SCHEMA['properties']['parts']['items']['properties']
                parts['parts'] = [{key: part[key] for key in fields} for part in parts['parts']]
                validate_parts(parts)
                self.assertTrue((folder/fixture/item['crop']).is_file())

    def test_projected_surface_ratio(self):
        from unity_reference_modeling import projected_surface_ratio
        directory = Path(__file__).resolve().parents[1] / "documentation/benchmarks/m8-reference-modeling-2026-12-31/table-interpretation"
        if not directory.is_dir():
            self.skipTest("Compound reference evidence not yet recorded")
        spec = json.loads((directory/"scene-spec.json").read_text())
        item = spec["objects"][0]
        surface = next(p for p in item["modeling"]["parts"] if "flat" in p["visible_detail"].lower())
        ratio = projected_surface_ratio(directory/item["crop"], surface)
        self.assertAlmostEqual(ratio, 170/230, delta=0.05)

    def test_reference_oriented_gable_preserves_legacy_orientation(self):
        from unity_sculta_families import palette_schema, compile_family
        from unity_sculta_workflow import source_for
        parameters = {
            "roof_style":"gable_front","roof_height":"medium","door_size":"medium",
            "window_size":"medium","wall_color":"warm_wood","roof_color":"red",
            "door_color":"dark_wood","window_color":"teal","side_windows":False,
        }
        schema = palette_schema("small_building","front-facing gabled roof")
        self.assertEqual(schema["properties"]["roof_style"]["enum"], ["gable_front"])
        self.assertIn('plane="xz"',source_for(compile_family("small_building",parameters,[3,2,3])))
        parameters["roof_style"] = "gable"
        self.assertIn('plane="yz"',source_for(compile_family("small_building",parameters,[3,2,3])))

    def test_scene_correction_preserves_reference_targets(self):
        from unity_reference_assembly import apply_scene_estimates, correct_scene_plan
        baseline = {"dimension":"2d","orthographic_size":2.5,
                    "objects":[{"id":"circle","center":[-1,0],"size":[1,1]}]}
        candidate = apply_scene_estimates(baseline,{"orthographic_size":4,"placement":{"circle":[.25,0]}})
        self.assertEqual(candidate["objects"],baseline["objects"])
        self.assertEqual(correct_scene_plan(candidate,baseline,"camera",{},{},"")["orthographic_size"],2.5)
        self.assertEqual(correct_scene_plan(candidate,baseline,"placement",{},{},"")["placement_offsets"],{})
        self.assertNotIn("placement_offsets",baseline)

    def test_light_and_material_correction_reuse_reference_estimates(self):
        from unity_reference_assembly import apply_scene_estimates, correct_scene_plan
        baseline = {"dimension":"3d","camera":{"elevation":30,"yaw":0,"fov":50,
                    "light_yaw":20,"light_elevation":55},"objects":[{"id":"sphere"}]}
        candidate = apply_scene_estimates(baseline,{"lighting":{"intensity":.05},"surface":{"sphere":"#00FF00"}})
        self.assertEqual(correct_scene_plan(candidate,baseline,"light",{},{},"")["camera"]["intensity"],1.15)
        self.assertEqual(correct_scene_plan(candidate,baseline,"material",{},{},"")["surface_overrides"],{})
        with self.assertRaises(ValueError):
            apply_scene_estimates(baseline,{"placement":{"missing":[.1,0]}})
