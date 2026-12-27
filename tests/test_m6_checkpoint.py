"""Controller regression tests; no live Unity or model calls."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import unity_m6_workflow as workflow
import unity_workflow_state as state


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.storage = tempfile.TemporaryDirectory()
        self.addCleanup(self.storage.cleanup)
        self.env = patch.dict(os.environ, {"XDG_STATE_HOME": self.storage.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.project = Path(self.storage.name) / "fixture"
        (self.project / "Assets").mkdir(parents=True)
        self.scene = "Assets/Fixture.unity"
        self.script = "Assets/Fixture.cs"
        for path in (self.scene, self.script):
            (self.project / path).write_text("test fixture")
        self.plan = {"scene": self.scene, "script": self.script}
        self.brief = "Replay the integrated follow workflow with an existing prototype and script."
        self.options = dict(asset_path=None, create_scene=None, require_ready=lambda _: None, program=None)

    def interrupted(self):
        with patch.object(workflow, "plan_workflow", return_value=self.plan), \
             patch.object(workflow, "switch_model", return_value=[]), \
             patch.object(workflow, "residency", return_value=[]), \
             patch.object(workflow, "run_editor_eval", return_value={"verified": True}), \
             patch.object(workflow, "play_probe", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                workflow.run_m6_workflow(self.project, self.brief, "", **self.options)
        return next(state.state_root().glob("m6-*"))

    def test_resume_interrupted_read_only_stage(self):
        evidence = self.interrupted()
        before = json.loads((evidence / "result.json").read_text())
        self.assertEqual(before["stages"][-1]["status"], "running")
        with patch.object(workflow, "plan_workflow", side_effect=AssertionError("replanned")), \
             patch.object(workflow, "switch_model", return_value=[]), \
             patch.object(workflow, "residency", return_value=[]), \
             patch.object(workflow, "run_editor_eval", return_value={"verified": True}), \
             patch.object(workflow, "play_probe", return_value={"passed": True}):
            result = workflow.run_m6_workflow(self.project, "Resume integrated workflow " + evidence.name,
                                              "", **self.options)
        self.assertTrue(result["verified"])
        self.assertEqual(result["resume_count"], 1)
        self.assertEqual(result["history"][0]["status"], "running")

    def test_resume_rejects_changed_source(self):
        evidence = self.interrupted()
        (self.project / self.script).write_text("changed")
        result = workflow.run_m6_workflow(self.project, "Resume integrated workflow " + evidence.name,
                                          "", **self.options)
        self.assertFalse(result["verified"])
        self.assertIn("Checkpoint asset changed", result["reason"])

    def test_shared_execution_lock(self):
        with state.workflow_lock():
            result = subprocess.run([sys.executable, "-c",
                                     "from unity_workflow_state import workflow_lock\nwith workflow_lock(): pass"],
                                    env={**os.environ, "PYTHONPATH": str(Path(workflow.__file__).parent)},
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("owns the local execution lock", result.stderr)

    def test_tool_budget_and_cleanup(self):
        ledger = Path(self.storage.name) / "tools.jsonl"
        with patch.dict(os.environ, {"MODUFORGE_TOOL_LEDGER": str(ledger), "MODUFORGE_WORKFLOW_TOOLS": "1"}):
            state.record_tool("test")
            with self.assertRaisesRegex(ValueError, "tool-call budget exhausted"):
                state.record_tool("blocked")
            with state.restore_scope():
                state.record_tool("restore")
            self.assertEqual(state.tool_total(), 2)
            self.assertTrue(json.loads(ledger.read_text().splitlines()[-1])["restore"])

    def test_measured_budget(self):
        usage = Path(self.storage.name) / "usage.jsonl"
        usage.write_text('{"input": 6, "output": 4}\n')
        with patch.dict(os.environ, {"MODUFORGE_USAGE_JSONL": str(usage), "MODUFORGE_WORKFLOW_TOKENS": "10"}):
            with self.assertRaisesRegex(ValueError, "token budget exhausted"):
                state.check_token_budget()


if __name__ == "__main__":
    unittest.main()
