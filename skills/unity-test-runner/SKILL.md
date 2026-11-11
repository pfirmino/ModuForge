---
name: unity-test-runner
description: Execute and report automated Unity tests. Use when working on Unity game development tasks involving unity test runner.
---

# unity-test-runner

## Procedure

Discover available Unity CLI test commands and project test assemblies.
- Run targeted EditMode tests after code changes and PlayMode tests after scene/gameplay changes.
- Use deterministic setup/teardown, timeouts and explicit assertions.
- Include tests for scene instantiation, control flow, core mechanics and required object references.
- Capture test identifiers, counts, failures, stack traces, editor version and run timestamps.
- Distinguish NOT_RUN, BLOCKED, FAILED and PASSED; never infer success from absent output.
- Save machine-readable test results and cite exact result files in milestone evidence.
- If testing requires visual review, mark NEEDS_REVIEW instead of PASSED.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
