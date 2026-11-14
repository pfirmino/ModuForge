# Behavioral acceptance is mandatory for gameplay requirements

Structural assembly QA (objects, references, compilation) NEVER proves gameplay behavior.
If a milestone has a behavior requirement, it is NOT COMPLETE or READY until a real Unity PlayMode test proves the precise input/output contract, including a regression case that distinguishes the reported bug.

For wall-run: while airborne and contacting a vertical wall, hold FORWARD only (no Up/W input); assert sustained positive vertical movement. Also assert the test's Up/W channel is zero throughout, and that the character actually contacts the wall. A test that presses Up/W, tests only a method return, or never enters Play Mode is INVALID. Include a negative/no-wall case where forward-only does not climb.

The Unity Test Runner must produce NUnit XML with actual test-case PASS results. Never write or fabricate a PASS report or edit test results. The behavior gate reads the Unity-produced XML. Missing/unadapted tests, inconclusive tests, unreachable Editor, stale XML or mismatched test names => BLOCKED/FAIL, never PASS.

QA contract `.artifacts/qa/behavior-contract.json` names required test cases and the milestone. Add a behavior contract before implementing the requirement. Run `scripts/run-unity-playmode.sh PROJECT` (Editor must not be using same project), then `node scripts/milestone-gate.mjs PROJECT`. Tests must exercise the actual player/input implementation. The included example tests are intentionally inconclusive until adapted to the game's controller.

Only mark ASSEMBLY_READY_FOR_APPROVAL if structural and behavioral gates pass. Do not mark COMPLETE without explicit approval. For behavior tasks, never rely on Qwen's verbal judgment or code inspection alone.
