# Agent entry point
Read documentation/PRINCIPLES.md first. Load only the relevant specification for your task. Never ingest the entire documentation or package tree.

- For model capability tests, give the local agent the task brief, fixture, and acceptance criteria. Let it discover the assets and choose and run the commands. Shared tools and skills may teach general workflows. Never give it an operator-authored task script, exact command sequence, or prepared solution. Follow the [benchmark protocol](documentation/BENCHMARKS.md).
- Default to Assembly Mode. Search actual files using bounded terminal tools; no global catalog or index.
- Read targeted module documentation, signatures and relevant source ranges. Do not invent APIs or compatibility.
- Use deterministic tools for discovery, dependency checks, assembly and tests. Never modify validated module source in Assembly Mode.
- If no supported solution is found within the search budget, stop and report the gap; ask before developing a module.
- Respect externally enforced token, time, tool-call and retry limits. Do not repeat an unchanged failed action.
- Report evidence paths, unmet requirements and actual status. Human approval closes each milestone.

This is a bootstrap instruction file, not a functioning enforcement mechanism. See documentation/EXECUTION_POLICY.md and documentation/CONTEXT_POLICY.md for proposed enforcement.

## Unity scene operations

- Find the requested assets by path with a bounded filename search. Unity can serialize scenes and prefabs as binary. Inspect loaded scenes, hierarchy, transforms, and prefab links through the live Editor via Unity CLI. If a file reader reports binary data, switch to the Editor tools.
- Confirm the Unity project and Editor are ready, then continue with command discovery. Editor status alone only confirms connectivity.
- Use the installed CLI as the syntax reference. In the Unity project directory, `unity command --query <term>` searches the live command list by capability. `unity command <group> <name> --help` shows the selected command's parameters. Use the returned command names, accepted path or object handles, and argument formats. For command errors, inspect current help before retrying.
- Before editing, inspect the target scene and check whether it already satisfies the request. Preserve existing prefab links and reuse existing assets. When a change is needed, choose the Editor operations for the requested scope, save the target scene, and verify the resulting objects and transforms through the Editor. Stop and report the missing capability if the CLI cannot perform or verify the operation.
