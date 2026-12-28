# Agent entry point

- Codex model selection and delegation use the selected GPT model. ModuForge acceptance tests may launch OpenCode as the system under test with its configured local Ollama/Qwen models. Start each brief once and let the OpenCode orchestrator and harness complete it unattended.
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

- Keep every reusable ModuForge Unity component within the single `packages/com.moduforge.prototyping` package, using module category folders. Do not introduce additional Unity package manifests for ModuForge components. Preserve existing asset GUIDs and assembly identities.

- Find the requested assets by path with a bounded filename search. Unity can serialize scenes and prefabs as binary. Inspect loaded scenes, hierarchy, transforms, and prefab links through the live Editor via Unity CLI. If a file reader reports binary data, switch to the Editor tools.
- Confirm the Unity project and Editor are ready, then continue with command discovery. Editor status alone only confirms connectivity.
- Use the installed CLI as the syntax reference. In the Unity project directory, `unity command --query <term>` searches the live command list by capability. `unity command <group> <name> --help` shows the selected command's parameters. Use the returned command names, accepted path or object handles, and argument formats. For command errors, inspect current help before retrying.
- Before editing, inspect the target scene and check whether it already satisfies the request. Preserve existing prefab links and reuse existing assets. When a change is needed, choose the Editor operations for the requested scope, save the target scene, and verify the resulting objects and transforms through the Editor. Stop and report the missing capability if the CLI cannot perform or verify the operation.


## M4 reference boundaries

TubbyNinja is a disposable test playground. Do not use its project-owned
scripts, prefabs, scenes, design, or architecture as a reference, template,
or source for reusable ModuForge modules. The framework and module library
are developed from scratch. CharacterEditorPackage and JMO Assets are the
only approved reference packages from this playground. Consult their
relevant parts when needed and follow their license terms before reuse or
redistribution. TubbyNinja benchmark evidence remains evidence about the
harness and its test fixtures.

For character player recipes, use capsule-shaped collision. Use a
CapsuleCollider2D for 2D and the built-in capsule of CharacterController
for 3D, or a CapsuleCollider for a 3D Rigidbody-based player.

## Mandatory game design foundation

For every complete game or playable game prototype, apply
[GAME_DESIGN_REQUIREMENTS.md](documentation/GAME_DESIGN_REQUIREMENTS.md)
before implementation. Use the local Qwen3 game-design specialist to
resolve the player, goal, objectives, actions and feedback for each action,
rules, outcomes, progression, applicable buffs and debuffs, juice and
accessibility. Record observable acceptance criteria and verify the
actual delivered gameplay through independent tests and human review.
For isolated technical or asset tasks, preserve the existing game design
and focus on the requested acceptance criteria.


## M7 prototype modeling and 3D material policy

- Adapt reusable parametric modeling, semantic assembly, geometry refinement,
  texturing, shading, lighting, baking, post-processing and iterative visual
  verification practices from the Blender Toolbox research reference into
  ModuForge's local Unity/Sculta prototype skills. Keep OpenCode, Qwen3 and
  Qwen-VL local, with no ComfyUI or paid 3D generators.
- Every newly created ordinary 3D mesh or skinned-mesh surface material in an
  active URP project must use the exact shader `Universal Render Pipeline/Lit`.
  Check the shader is supported before saving and verify its saved renderer
  binding. Preserve existing source materials. Explicit custom effects,
  particle and 2D sprite materials have their own specialized shaders.
