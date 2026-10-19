---
name: unity-assembly-repair
description: Diagnose and autonomously repair Unity C# compilation errors caused by assembly definitions, missing namespaces, inaccessible runtime types, invalid assembly references, editor-only code, and test assembly configuration. Use when Unity tests or builds fail to compile or when restructuring Unity assemblies.
---

# Unity Assembly Repair

## Objective

Diagnose and fix Unity compilation and assembly-reference problems at their
root cause. Make the smallest coherent architectural changes, validate them,
and continue repairing newly exposed errors.

Do not stop at reporting an error if a safe, repository-level fix is possible.

Do not claim the project is fixed until the relevant compilation, test, and
build checks have passed.

## Safety and autonomy
Never touch `*.asmdef` files outside the `Assets` folder, they are package dependencies that must be managed only by unity-cli. All `*.asmdef` inside Library folder must NOT be updated at any reason, they are packages managed by unity engine and must be treated as readonly.

## 1. Inspect before changing files

Before editing:

1. Read `BRIEF.md`, project instructions, and relevant `AGENTS.md` files.
2. Inspect Git status and existing user changes. Preserve unrelated work.
3. Locate all assembly definitions:

   `find Assets -name '*.asmdef' -print`

4. Locate C# scripts and editor-only folders:

   `find Assets -name '*.cs' -print`

5. Inspect the failing source files, test files, namespaces, and compiler
   diagnostics.
6. Read every relevant `.asmdef` as JSON. Record its name, references,
   platform restrictions, root namespace, and override-reference settings.
7. Inspect `Packages/manifest.json`, relevant package documentation already
   in the project, and any referenced custom assemblies.
8. Identify which assembly each affected script should belong to.

Never create an assembly definition merely because a compiler error mentions
a missing type. First establish why that type cannot be resolved.

## 2. Diagnose namespaces and type visibility

For each missing type:

1. Search for its actual declaration across `Assets`.
2. Verify the class or interface name, spelling, accessibility, and namespace.
3. Inspect the consuming script's `using` directives and namespace.
4. Verify that the declaring source file compiles and belongs to an assembly
   visible to the consumer.
5. Check for conditional compilation symbols, platform restrictions,
   duplicate definitions, and earlier compiler errors.

Apply the smallest correct fix:

- Add a missing `using` directive when appropriate.
- Correct a genuinely inconsistent namespace when supported by project
  conventions.
- Do not move a class into another namespace solely to silence an error.
- Do not create placeholder classes to hide missing production code.
- Do not remove tests or weaken assertions to obtain a passing build.

## 3. Understand Unity assembly boundaries

Unity scripts without an `.asmdef` generally compile into predefined
assemblies such as `Assembly-CSharp` and `Assembly-CSharp-Editor`.

A custom assembly defined by an `.asmdef` cannot use a reference to
`Assembly-CSharp` to access scripts in that predefined assembly. If a test
assembly needs production types currently compiled into `Assembly-CSharp`,
evaluate introducing a named runtime assembly.

Do not assume every project needs a new runtime assembly. Check the existing
assembly layout first.

### When a runtime assembly is appropriate

If production scripts are in `Assets/Scripts`, have no existing runtime
assembly definition, and a custom test assembly needs to reference them:

1. Inspect all scripts under `Assets/Scripts`, including nested folders.
2. Identify editor-only tools, editor tests, runtime diagnostic components,
   generated input code, and scripts dependent on other custom assemblies.
3. Check whether introducing an assembly boundary will change visibility or
   dependency direction.
4. Confirm which package and custom assembly references are needed.
5. Create a runtime `.asmdef` only after the dependency review.
6. Give the runtime assembly a clear project-specific name, such as
   `ShadowClimber.Runtime`.
7. Update consumer `.asmdef` files to reference the new assembly.
8. Remove invalid references to `Assembly-CSharp` from custom assembly
   definitions.
9. Preserve the test assembly's platform restrictions and test-framework
   references.

Example runtime definition, only when inspection confirms these settings
are appropriate:

{
    "name": "ShadowClimber.Runtime",
    "rootNamespace": "TubbyNinjaGame",
    "references": [],
    "includePlatforms": [],
    "excludePlatforms": [],
    "allowUnsafeCode": false,
    "overrideReferences": false,
    "precompiledReferences": [],
    "autoReferenced": true
}

then you can reference it in other .asmdef assembly like so:

"references": [
    "UnityEngine.TestRunner",
    "UnityEditor.TestRunner",
    "nunit",
    "ShadowClimber.Runtime"
]

those are applicable in a folder hierarchy such as:

Assets/
├── Scripts/
│   ├── ShadowClimber.Runtime.asmdef
│   ├── GameManager.cs
│   ├── HealthSystem.cs
│   ├── CollectibleItem.cs
│   ├── EnemyPatrol.cs
│   ├── PlayerController.cs
│   ├── Input/
│   │   └── InputSystem_Actions.cs
│   └── ...
└── Tests/
    └── ShadowClimber.Tests.Editor.asmdef

This example is not universal. Add required assembly references discovered
during inspection. Do not add references speculatively.

### Update assembly consumers

For each test or other custom assembly that uses the production types:

- Add the runtime assembly reference.
- Preserve required Unity test-runner and NUnit references.
- Preserve Editor-only restrictions for Editor test assemblies.
- Check whether assembly references should use names or GUID-based references
  consistent with the project's existing configuration.
- Validate that references do not create circular dependencies.

Never make the runtime assembly reference an Editor-only assembly.

## 4. Separate editor code, tests, and runtime components

Inspect scripts that import `UnityEditor` or use Editor-only APIs.

Classify each file by purpose rather than filename alone:

- Runtime gameplay or diagnostic component:
  should normally live in a runtime assembly and must not depend on
  unconditional Editor-only APIs.
- Editor tooling:
  should live in an appropriate `Editor` folder or Editor-only assembly.
- Automated Unity tests:
  should live in the project's test assembly and use the test framework
  intentionally.
- Generated source:
  should be handled according to its generator and package conventions.

A class named `GameStateTest` is not automatically an automated test. If it
inherits from `MonoBehaviour` and runs during gameplay, inspect its purpose
before moving it. It may be a runtime diagnostic component.

When a runtime diagnostic component imports `UnityEditor` unnecessarily,
remove that import. If Editor functionality is genuinely needed, isolate it
behind an appropriate Editor-only implementation and compilation guards, or
move it to an Editor-only assembly when that matches its purpose.

Do not move scripts that are referenced by scenes or prefabs without checking
the consequences. Preserve `.meta` files and GUIDs when moving assets.
Prefer Unity-aware asset operations where available.

Do not move or rewrite project files solely to make the directory layout look
cleaner.

## 5. Account for the full runtime dependency graph

Before adding a runtime `.asmdef`, inspect every script in the proposed
assembly, including nested directories.

Check for:

- References to other custom assemblies.
- Package APIs requiring explicit assembly references.
- Editor-only namespaces or types.
- Generated input-system code and package-specific setup.
- `InternalsVisibleTo` requirements and internal-type access.
- Assembly-level attributes or references.
- Existing assembly definitions nested under the proposed folder.
- Conditional compilation and platform-specific source files.
- Types currently shared with other scripts or assemblies.

An `.asmdef` applies to scripts in its folder and eligible subfolders unless
another assembly definition establishes a boundary. Understand that scope
before creating it.

If moving a script changes which assembly can access it, repair the
architecture rather than making everything public indiscriminately.

## 6. Make minimal, reversible edits

Before editing:

- Record the current Git status.
- Preserve unrelated user changes.
- Identify scene and prefab references affected by script moves.
- Keep filenames, class names, and GUIDs stable whenever possible.

After editing:

- Check the Git diff.
- Verify every modified `.asmdef` is valid JSON.
- Confirm that references point to actual assembly names or valid GUIDs.
- Check that no stale `Assembly-CSharp` reference remains in the affected
  custom assemblies.
- Do not delete `.meta` files or regenerate asset GUIDs unnecessarily.

Do not overwrite entire source files when a targeted edit is sufficient.

## 7. Validate iteratively

Use the project's configured Unity CLI, test commands, and build commands.
Do not invent unsupported CLI arguments.

Validation sequence:

1. Run static checks and inspect the resulting errors.
2. Trigger Unity compilation using the project's established workflow.
3. Fix the earliest genuine compiler error.
4. Recompile and inspect the next errors.
5. Run EditMode tests.
6. Run relevant scene-integrity tests.
7. Run PlayMode tests.
8. Build the configured target.
9. Verify that the expected build artifact exists.
10. Review the final Git diff for accidental changes.

Use the existing harness configuration and respect its iteration and time
limits. Do not bypass mandatory checks to report success.

When a command fails, inspect its complete log or relevant artifact rather
than relying exclusively on a short terminal tail.

## 8. Avoid repeated failed approaches

Track the current root cause, attempted fix, and validation result.

If the same compiler error persists:

1. Compare the current files and assembly graph with the previous attempt.
2. Verify that Unity has recompiled the changed files.
3. Check whether the failure is actually a namespace, assembly-reference,
   platform-constraint, package-reference, or earlier compilation problem.
4. Change the diagnosis before repeating the same edit.
5. Do not keep applying identical changes without new evidence.

If a project-level fix cannot be made safely, explain the precise blocker,
the evidence, and the smallest decision needed from the user.

## 9. Report honestly

When finished, summarize:

- The root cause.
- Files changed and why.
- Assembly references added or removed.
- Compiler, test, and build results.
- Any unresolved errors or checks that could not run.

Distinguish between checks that passed, failed, and were not executed.

Never claim success based only on a successful edit or a valid JSON file.
