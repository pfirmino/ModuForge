"""Regression checks for the local reference-image contract."""
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from unity_reference_image import (read_image, refine_color_bounds,
                                  validate_bounds, validate_hierarchy, intersection_over_union)


class ReferenceImageTests(unittest.TestCase):
    def test_normalized_bounds_are_ordered(self):
        validate_bounds([10, 20, 100, 200])
        with self.assertRaises(ValueError):
            validate_bounds([100, 20, 10, 200])

    def test_hierarchy_canonicalizes_no_parent_and_rejects_cycle(self):
        nodes = [{"id": "a", "parent": "none"}, {"id": "b", "parent": "a"}]
        validate_hierarchy(nodes)
        self.assertEqual(nodes[0]["parent"], "")
        nested=[{"id":"root","parent":""},{"id":"child","parent":"root"}]
        validate_hierarchy(nested)
        self.assertEqual(nested[1]["parent"],"root")
        with self.assertRaisesRegex(ValueError, "cyclic"):
            validate_hierarchy([{"id": "a", "parent": "b"}, {"id": "b", "parent": "a"}])

    def test_pixel_bounds_refine_unique_region(self):
        image = Image.new("RGB", (100, 100), "#eeeeee")
        ImageDraw.Draw(image).rectangle((20, 30, 39, 49), fill="#c02020")
        result = refine_color_bounds(image, [150, 200, 450, 550], "#c02020")
        self.assertEqual(result["bounds"], [200, 300, 400, 500])
        self.assertGreater(intersection_over_union(result["bounds"], [200,300,400,500]), .99)

    def test_original_bytes_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"reference.png"
            Image.new("RGB",(64,64),"red").save(path)
            _,origin,data=read_image(Path(directory),f'Analyze reference image "{path}"',[])
            import hashlib
            self.assertEqual(data,path.read_bytes())
            self.assertEqual(origin["sha256"],hashlib.sha256(data).hexdigest())

    def test_invalid_image_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"bad.png"
            path.write_text("not an image")
            with self.assertRaisesRegex(ValueError, "invalid or unreadable"):
                read_image(Path(directory), f'Analyze reference image "{path}"', [])
