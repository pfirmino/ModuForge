# Development roadmap

Version: 0.1 | 2026-12-08 | Living specification

## Planning baseline
24 weeks is a provisional estimate, not a commitment. Reassess after M1 and inspect the previous harness before estimating reuse. Scope: 2.5D Unity prototypes using 3D colored primitives; confirm with user before implementation.

| Milestone | Weeks | Deliverable and exit gate |
|---|---|---|
| OpenCode installation smoke test | Immediate | Pinned Unity skill loads in OpenCode, local Ollama executes bounded filesystem discovery, and a read-only Unity Pipeline request reaches TubbyNinja |
| M0 Research and scope | 1–2 | Prior art, interview plan, supported brief and experiment protocol approved |
| M1 Feasibility and budgets | 3–4 | Local three-model smoke tests, token/VRAM telemetry, bounded search and stop proof |
| M2 Module contracts and discovery | 5–7 | Colocated docs, targeted terminal search, dependency preflight; no catalog |
| M3 Minimal assembly proof | 8–10 | Movement/jump/camera/interaction assembled without new code; repeated runs and missing-module stop |
| M4 Gameplay library | 11–14 | Tested reusable modules and recipes, integration fixtures |
| M5 Greybox pipeline | 15–16 | Colored primitives, compound objects, scene assembly and visual checks |
| M6 Multiagent integration | 17–18 | Qwen3, Coder and VL handoffs, sequential memory management, human gates |
| M7 Experimental validation | 19–22 | Comparative benchmarks, failures and external pilot feedback |
| M8 Public MVP | 23–24 | Installable release, examples, tests, docs, results and license review |

## First four weeks: go/no-go
Interview prospective US indie users (target 15–20; five willing pilot users is a proposed signal). Run a small vertical slice on the reference workstation. Verify real tool calls, bounded context, stop behavior, and whether reuse improves outcomes. If local tooling cannot reliably assemble a tiny prototype, revise architecture before expanding library.

## MVP deliverables
OpenCode harness/configuration, deterministic controller and tools, Unity packages, recipes, colored greybox generator, example briefs, three editable prototypes/builds, test evidence, benchmark report and installation guide. No generative art or fine-tuning. The research source is public under MIT. Review dependency licenses before packaging an MVP. Donations remain optional.

## Tracking template
For each milestone record owner, status, dependencies, acceptance criteria, evidence paths, actual effort, blockers and user approval. The OpenCode installation smoke test passed. M0 has a draft research scope and experiment protocol, and M1 feasibility testing is underway. M2–M8 are planned.

## OpenCode installation evidence

On December 8, 2026, OpenCode 2.0.24 and local Ollama Qwen3 (model ID
`500a1f067a9f`) loaded the Unity skill pinned at `fa46de8591a2e9be4be75de54fb1fe7ca0e8f802`.
The headless tool trace returned the existing WallRun script and prefab and a
`ready` response from TubbyNinja through Unity CLI and Pipeline 1.0.1 on Unity
6000.6.3f1. The prefab's serialized script GUID matched the script metadata.
Repeated direct discovery returned the same paths. Missing and invalid search
inputs were exercised. This was a read-only smoke test. Model-led tests start from a fresh fixture and give the local model the task brief and general harness tools. Model-led [prefab placement and simple transforms](BENCHMARKS.md#feasibility-assessment) have passed on the TubbyNinja fixture. Broader assembly and controlled benchmark runs remain pending.
