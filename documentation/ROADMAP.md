# Development roadmap

Version: 0.1 | 2026-12-08 | Living specification

## Planning baseline
24 weeks is a provisional estimate, not a commitment. Reassess after M1 and inspect the previous harness before estimating reuse. Scope: 2.5D Unity prototypes using 3D colored primitives; confirm with user before implementation.

| Milestone | Weeks | Deliverable and exit gate |
|---|---|---|
| Initial Unity interaction proof | Accepted December 8, 2026 | OpenCode loads the Unity skill, finds existing assets, and uses local Qwen3 and Unity MCP to perform and save a prefab placement and simple transforms |
| M0 Research and scope | 1–2 | Prior art, interview plan, supported brief and experiment protocol approved |
| M1 Feasibility and budgets | 3–4 | Local three-model smoke tests, token/VRAM telemetry, bounded search and stop proof |
| M2 Module contracts and discovery | 5–7 | Colocated docs, targeted terminal search, dependency preflight; no catalog |
| M3 Minimal assembly proof | 8–10 | Movement/jump/camera/interaction assembled without new code; repeated runs and missing-module stop |
| M4 Gameplay library | 11–14 | Tested reusable modules and recipes, integration fixtures |
| M5 Greybox pipeline | 15–16 | Colored primitives, compound objects, scene assembly and visual checks |
| M6 Multiagent integration | 17–18 | Qwen3, Coder and VL handoffs, sequential memory management, human gates |
| M7 Experimental validation | 19–22 | Comparative benchmarks, failures and external pilot feedback |
| M8 Public MVP | 23–24 | Installable release, examples, tests, docs, results and license review |

## Milestone accepted

The project owner accepted the initial Unity interaction proof on December 8,
2026. Local Qwen3 completed prefab placement, a relative move with rotation,
and absolute placement with a rotation reset on the TubbyNinja fixture.
Read-only Unity checks independently verified the saved results. The
[benchmark record](BENCHMARKS.md#feasibility-assessment) includes failures,
retries, and successful runs.

This closes the initial testing milestone. M1 stays open for core Editor
operations, automated verification, repeats, resource measurements, and
outstanding model checks.

## Next milestones

| Order | Deliverable | Exit criteria |
|---|---|---|
| 1 · M1 | **Core Editor operations.** Test existing-script attachment, serialized component reference assignment, and the proven placement and transform operations on resettable fixtures. Use local Qwen3 with typed Unity tools and inspect saved results independently. | Every supported case in the agreed matrix passes from a clean fixture without operator correction, generated scripts, or unintended edits. Negative cases stop without mutation. See the [core operations gate](#core-operations-gate). |
| 2 · M1 | **Local Editor verifier.** Capture the baseline and expected outcome outside the agent session. After OpenCode finishes, use a fresh read-only Unity query to check scene or prefab identity, target object, pose or component and reference values, preservation of untouched values, and save state. | Correct transform, attachment, and reference fixtures pass. Wrong values, wrong or missing objects, and unsaved changes fail. Unavailable or ambiguous evidence is reported explicitly. Verification emits structured results, runs without model calls, and requires no observer to judge the geometry. |
| 3 · M1 | **Repeatable runs and cost measurement.** Reset disposable fixtures between runs. Capture starting state, versions, model digest, cold or warm state, tool outcomes, tokens, elapsed time, retries, and operator effort. | Run the same brief and verifier with direct Qwen3 assembly, Qwen3 orchestration, and a separately timed deterministic baseline. Include failures in the results. Report success rates and wall time and tokens per verified task. Use the pilot to set quantitative acceptance thresholds. |
| 4 · M2 | **Minimal module contracts and preflight.** Use existing movement, camera, and one interaction component, with colocated documentation and bounded filesystem discovery. Define the smallest contract required for typed assembly. | A supported fixture resolves its dependencies and reaches assembly. Missing or incompatible fixtures stop before scene mutation, with evidence explaining the block. |
| 5 · M3 | **One playable assembly slice.** Wire the validated components into a disposable Unity scene using existing assets and recipes. | Verify saved references and hierarchy, clean compilation, and one focused Play Mode interaction. Repeat the run from a clean fixture and present the evidence for human acceptance. |

Keep Qwen3 as the default model for these tooling tasks. Continue Coder
cold-start and script-generation checks separately. Introduce Qwen3-VL when a
fixture has a visual acceptance criterion. M0 market interviews and prior-art
research can proceed independently. Reassess the schedule after the
repeatability results.

## Core operations gate

Use disposable scene and prefab fixtures that start from a known state. Give
the model the task and target names. Use reusable Unity tools for discovery,
inspection, and edits. Check the persisted result independently with read-only
Unity inspection before building the automatic verifier.

| Scenario | What a pass requires |
| --- | --- |
| Attach an existing script to a prefab | Add exactly one instance of the requested existing MonoBehaviour to the intended GameObject in the prefab asset. The asset reopens with the correct component and script reference, with existing components and child hierarchy preserved. |
| Fill empty Inspector references | Assign each specified GameObject or component to the named serialized field on the exact scene instance. Check field type and object identity, including when similarly named objects exist. Save and reopen the scene to confirm persistence. Preserve other fields and avoid applying instance overrides back to the prefab asset. |
| Repeat placement and transform operations | Preserve the prefab link, coordinate-space intent, and untouched pose values. Repeating a state-setting request must avoid duplicate instances. |
| Reject unsupported or ambiguous requests | A missing script, incompatible component type, ambiguous target, or invalid asset-to-scene reference must stop before mutation and produce a clear explanation. |

Start with three clean runs per supported case as a feasibility gate. Require
all runs to pass and retain each failure and retry in the record. An expected
safe stop on a negative case counts as a pass. A successful tool response,
a model claim, or an unsaved in-memory change does not establish completion.
The gate applies to the defined fixtures. Broader reliability remains a
separate benchmark question.

## MVP deliverables
OpenCode harness/configuration, deterministic controller and tools, Unity packages, recipes, colored greybox generator, example briefs, three editable prototypes/builds, test evidence, benchmark report and installation guide. No generative art or fine-tuning. The research source is public under MIT. Review dependency licenses before packaging an MVP. Donations remain optional.

## Tracking template
For each milestone record owner, status, dependencies, acceptance criteria, evidence paths, actual effort, blockers and user approval. The initial Unity interaction proof is accepted. M0 has a draft research scope and experiment protocol. M1 core Editor operations are next, followed by verifier automation and measurement. M2–M8 remain planned.

## OpenCode installation evidence

On December 8, 2026, OpenCode 2.0.24 and local Ollama Qwen3 (model ID
`500a1f067a9f`) loaded the Unity skill pinned at `fa46de8591a2e9be4be75de54fb1fe7ca0e8f802`.
The headless tool trace returned the existing WallRun script and prefab and a
`ready` response from TubbyNinja through Unity CLI and Pipeline 1.0.1 on Unity
6000.6.3f1. The prefab's serialized script GUID matched the script metadata.
Repeated direct discovery returned the same paths. Missing and invalid search
inputs were exercised. This was a read-only smoke test. Model-led tests start from a fresh fixture and give the local model the task brief and general harness tools. Model-led [prefab placement and simple transforms](BENCHMARKS.md#feasibility-assessment) have passed on the TubbyNinja fixture. Broader assembly and controlled benchmark runs remain pending.
