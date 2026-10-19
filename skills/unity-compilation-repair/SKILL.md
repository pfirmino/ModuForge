---
name: unity-compilation-repair
description: Diagnose and autonomously fix Unity C# compilation errors, namespace mismatches, assembly definition references, missing types, and test assembly visibility problems. Use when Unity tests or builds fail to compile.
---

# Unity Compilation Repair

## Objective

Autonomously diagnose and repair Unity C# compilation failures. Do not stop after reporting an error when a repository-level fix is possible.

## Workflow

### 1. Gather evidence

- Read the complete Unity Editor/build log, not just the final error summary.
- Identify the first meaningful compiler error and distinguish root causes from cascading errors.
- Inspect the affected source files, `.asmdef` files, `.csproj` files if relevant, package dependencies, and test configuration.
- Check the current Git diff before editing. Preserve unrelated user changes.

### 2. Diagnose namespaces

For every unresolved type:

- Locate its class declaration using repository search.
- Check its declared namespace and whether the consuming file imports the correct namespace.
- Check whether the class is public and whether the filename and class declaration are appropriate for Unity.
- Check for inconsistent namespaces between related production classes.
- Do not add arbitrary `using` directives without verifying the actual declaration.

### 3. Diagnose assembly definitions

When tests cannot resolve production classes:

- Inspect every relevant `.asmdef` and its `references` array.
- Determine which assembly contains the production scripts and which assembly contains the tests.
- Remember that scripts without an applicable `.asmdef` normally compile into a predefined assembly such as `Assembly-CSharp`.
- Do not assume a test assembly defined by an `.asmdef` can reference `Assembly-CSharp`.
- If the production code is in a predefined assembly and an assembly-definition test needs to reference it, evaluate adding a runtime `.asmdef` to the production scripts and referencing that assembly from the test `.asmdef`.
- Before creating an assembly definition, inspect folder boundaries, existing assembly definitions, package dependencies, Unity test assemblies, and potential circular references.
- Keep Editor-only code separate from runtime code.
- Add only valid, necessary assembly references. Do not move files or create assembly definitions blindly.

### 4. Repair the root cause

- Make the smallest coherent fix that addresses the underlying problem.
- If a class is in the wrong namespace, align it with the project's intended namespace and update its callers.
- If an assembly reference is missing, correct the assembly structure and references.
- Preserve public APIs and serialized Unity references where possible.
- Do not delete tests, suppress compiler errors, remove required features, or weaken acceptance criteria just to get a green build.

### 5. Validate iteratively

- Run the relevant Unity compilation or test command.
- Read the new log after every repair.
- Fix newly exposed errors, including errors that were previously hidden by earlier compilation failures.
- Run EditMode tests, PlayMode tests, scene validation, and the configured build checks as applicable.
- Inspect the resulting Git diff for unintended changes.

### 6. Continue until resolved or genuinely blocked

- A compiler error is a repair task, not a reason to stop.
- If the same failure persists, compare the latest logs and previous changes. Change the diagnosis or repair strategy rather than repeating the same fix.
- Continue within the harness's configured iteration and timeout limits.
- If a required tool or external dependency is unavailable, explain the precise blocker and evidence.
- Never claim a build or test passed unless it actually ran successfully.

## Completion criteria

Report completion only when the relevant compiler errors are resolved and all mandatory harness acceptance gates pass. Update the task-status artifact with actual results and log paths. If the repair budget is exhausted, report the remaining errors and evidence honestly.
