"""Regression checks for general Sculta geometry operations."""
import unittest
import json
from pathlib import Path

from unity_request_route import classify_request, NO_CHANGES
from unity_sculta_refine import refinement_scope
from unity_sculta_import import mesh_payload

from unity_sculta_workflow import fit_envelope, require_connected, resolve_attachments
from unity_sculta_families import palette_schema, validate_selection, compile_family


class ScultaGeometryTests(unittest.TestCase):
    def test_attachment_resolves_contact_and_envelope(self):
        plan = {"parts": [
            {"name": "base", "parent": "", "face": "root", "size": [1, 1, .25],
             "center": [0, 0, 0], "cutters": []},
            {"name": "upper", "parent": "base", "face": "top", "size": [.5, .5, .75],
             "center": [.2, 0, 0], "cutters": []},
        ]}
        resolve_attachments(plan)
        fit_envelope(plan)
        parts = {
            part["name"]: {
                "bbox_min": [c-s/2 for c,s in zip(part["center"], part["size"])],
                "bbox_max": [c+s/2 for c,s in zip(part["center"], part["size"])],
            }
            for part in plan["parts"]
        }
        self.assertEqual(require_connected(parts), [["base", "upper"]])
        for axis in range(3):
            self.assertAlmostEqual(min(p["bbox_min"][axis] for p in parts.values()), -.5)
            self.assertAlmostEqual(max(p["bbox_max"][axis] for p in parts.values()), .5)

    def test_disconnected_groups_rejected(self):
        with self.assertRaisesRegex(ValueError, "Disconnected physical part groups"):
            require_connected({
                "first": {"bbox_min": [0, 0, 0], "bbox_max": [1, 1, 1]},
                "other": {"bbox_min": [0, 0, 1.1], "bbox_max": [1, 1, 2]},
            })


    def test_role_palette_independent_and_enforced(self):
        schema = palette_schema("cylindrical_vessel", "A red vessel body, black base and white lid.")
        self.assertEqual(schema["properties"]["body_color"]["enum"], ["red"])
        self.assertEqual(schema["properties"]["base_color"]["enum"], ["black"])
        self.assertEqual(schema["properties"]["cap_color"]["enum"], ["white"])
        with self.assertRaisesRegex(ValueError, "base_color"):
            validate_selection(schema, {
                "base_height": "small", "body_diameter": "large", "cap_height": "small",
                "cap_diameter": "medium", "body_color": "red", "base_color": "brown",
                "cap_color": "white", "base_shape": "box", "cap_shape": "cylinder"})

    def test_family_keeps_detail_subordinate(self):
        plan = compile_family("cylindrical_vessel", {
            "base_height": "small", "body_diameter": "large", "cap_height": "small",
            "cap_diameter": "medium", "body_color": "green", "base_color": "gray",
            "cap_color": "white", "base_shape": "cylinder", "cap_shape": "cylinder",
        }, [2, 2, 3])
        base, body, cap = plan["parts"]
        self.assertGreater(body["size"][2], base["size"][2] + cap["size"][2])
        self.assertLess(cap["size"][0], body["size"][0])
        self.assertAlmostEqual(base["center"][2] - base["size"][2]/2, -.5)
        self.assertAlmostEqual(cap["center"][2] + cap["size"][2]/2, .5)


    def test_refinement_scope_excludes_preserved_parts(self):
        parts=[{"name":"Body"},{"name":"Cabin"},{"name":"Wheel1"},{"name":"Wheel2"},{"name":"Headlight6"}]
        brief="Refine Sculta geometry from Assets/Old.prefab into Assets/New.prefab. Soften the body and cabin and smooth wheels. Keep light shapes."
        self.assertEqual(refinement_scope(brief,parts),["Body","Cabin","Wheel1","Wheel2"])

    def test_read_only_property_is_not_read_only_task(self):
        brief="Create a C# script at Assets/Scripts/Probe.cs with a read-only Body property. Only create and compile the requested script."
        self.assertIsNone(NO_CHANGES.search(brief))
        self.assertEqual(classify_request(brief,""),("programming",{}))
        self.assertIsNotNone(NO_CHANGES.search("Read-only inspection of existing scripts"))

    def test_native_uv_and_tangent_channels_are_preserved(self):
        root=Path(__file__).resolve().parents[1]/"documentation/benchmarks/m7-sculta-pipeline-2026-12-28/textured-bench"
        receipt=json.loads((root/"result.json").read_text())
        geometry=receipt["attempts"][0]["geometry"]
        surfaces=receipt["attempts"][0]["surface_plan"]
        parts=mesh_payload(root/"attempt-1/model.glb",geometry,surfaces)
        self.assertEqual(len(parts),8)
        for part in parts:
            self.assertEqual(len(part["vertices"]),len(part["uvs"]))
            self.assertEqual(len(part["vertices"]),len(part["tangents"]))

    def test_textured_import_rejects_missing_uv_channel(self):
        root=Path(__file__).resolve().parents[1]/"documentation/benchmarks/m7-sculta-urp-2026-12-28/tank-final"
        receipt=json.loads((root/"result.json").read_text())
        geometry=receipt["attempts"][0]["geometry"]
        with self.assertRaisesRegex(ValueError,"lacks complete UVs or tangents"):
            mesh_payload(root/"attempt-1/model.glb",geometry,{"Base":{"pattern":"painted_panels"}})


if __name__ == "__main__":
    unittest.main()
