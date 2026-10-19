---
name: unity-test-build
description: Run available Unity tests and builds, diagnose failures, and verify fixes.
---

# Unity Test and Build

1. Discover supported test/build commands from the installed `unity-skills` help and existing project scripts. The harness scripts are wrappers; their optional Unity CLI command templates must be configured by the user.
2. Run checks in this order when available:
   - fast/static checks
   - Unity EditMode tests
   - Unity PlayMode tests
   - configured player build
3. Capture stdout/stderr, exit code, duration, and artifact paths in `artifacts/runs/`.
4. On failure, read the full relevant error context; distinguish compile errors, test assertions, missing modules, license/editor problems, and environment issues.
5. Fix the root cause, not the test output. Do not weaken or delete tests merely to get green.
6. Rerun the failed check and relevant regression checks after each fix.
7. Maximum 5 repair iterations by default. If the same failure repeats twice without new evidence, stop and report the blocker.
8. A skipped command is not a pass. A build is successful only if the build command exits zero and the expected artifact exists.
