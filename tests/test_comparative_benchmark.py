"""Regression checks for comparative benchmark instrumentation."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from unity_comparative_benchmark import read_usage, run


class ComparativeBenchmarkTests(unittest.TestCase):
    def test_subprocess_project_context(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            result = run([sys.executable, "-c", "import os; print(os.getcwd()); print(os.environ['PWD'])"],
                         project, project / "trace", {"PWD": "/invalid"})
            self.assertEqual(result["exit_code"], 0)
            self.assertEqual((project / "trace").read_text().splitlines(), [directory, directory])

    def test_observed_tokens_and_unknown_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace"
            path.write_text(json.dumps({"type": "text", "part": {}}))
            self.assertIsNone(read_usage(path)["total"])
            events = [{"type": "tool_use"}, {"type": "step_finish", "part": {"tokens": {
                "input": 12, "output": 5, "reasoning": 3, "cache": {"read": 7, "write": 2}}}}]
            path.write_text("\n".join(map(json.dumps, events)))
            result = read_usage(path)
            self.assertEqual(result["total"], 29)
            self.assertEqual(result["tool_calls"], 1)

    def test_baseline_profiles_keep_skill_treatment_separate(self):
        from unity_comparative_benchmark import baseline_config
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            conventional = baseline_config(root / 'a', False)
            skilled = baseline_config(root / 'b', True)
            a = (conventional / 'agents/comparison.md').read_text()
            b = (skilled / 'agents/comparison.md').read_text()
            self.assertNotIn('action: skill', a)
            self.assertIn('resource: "unity-cli"', b)
            self.assertIn('unity command --query <term>', a)
            self.assertIn('unity command --query <term>', b)
            self.assertTrue((skilled / 'skills/unity-cli/SKILL.md').is_file())
            self.assertFalse((conventional / 'skills').exists())
            for profile in (conventional, skilled):
                config = json.loads((profile / 'opencode.json').read_text())
                self.assertNotIn('plugins', config)
                self.assertNotIn('mcp', config)

    def test_diagnostics_do_not_contaminate_json_trace(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            result = run([sys.executable, '-c', 'import sys; print("event"); print("diagnostic", file=sys.stderr)'],
                         project, project / 'trace', diagnostics=project / 'stderr')
            self.assertEqual(result['exit_code'], 0)
            self.assertEqual((project / 'trace').read_text().strip(), 'event')
            self.assertEqual((project / 'stderr').read_text().strip(), 'diagnostic')

    def test_named_attachment_discovery_is_scoped(self):
        import io
        import runpy
        from unittest.mock import patch
        with patch('sys.stdin', io.StringIO('')):
            server = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'tools/unity-prefab-mcp'))
        resolve = server['named_attachment_script']
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            scripts = project / 'Assets/Scripts'
            scripts.mkdir(parents=True)
            (scripts / 'Mover.cs').write_text('class Mover {}')
            brief = 'Find Mover.cs, attach it to Runner and wire Marker into its target field. Do not create scripts.'
            self.assertEqual(resolve(project, brief), 'Assets/Scripts/Mover.cs')
            self.assertIsNone(resolve(project, 'Create a scene and ' + brief))
            self.assertIsNone(resolve(project, 'Do not attach Mover.cs. Wire Marker.'))
            self.assertIsNone(resolve(project, 'Attach Mover.cs and Other.cs and wire Marker.'))
            duplicate = project / 'Assets/Other'
            duplicate.mkdir()
            (duplicate / 'Mover.cs').write_text('class Mover {}')
            with self.assertRaises(ValueError):
                resolve(project, brief)
            self.assertEqual(resolve(project, brief.replace('Mover.cs', 'Assets/Scripts/Mover.cs')),
                             'Assets/Scripts/Mover.cs')
