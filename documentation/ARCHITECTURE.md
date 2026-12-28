# System architecture

Version: 0.1 | 2026-12-08 | Living specification

## Stack
| Layer | Technology |
|---|---|
| Engine | Unity 6, C#, Unity Test Framework, Editor CLI |
| Harness | OpenCode, task-specific skills and restricted tools |
| Runtime | Ollama, local Qwen3 orchestrator, Qwen3 Coder programming specialist, Qwen3 VL visual specialist |
| Tooling | Python or shell CLI, ripgrep, Git, JSON Schema |
| Art | Unity primitives and deterministic mesh helpers; Blender optional, not MVP dependency |
| Reference hardware | RTX 3090 24 GB VRAM; record CPU/RAM/OS and exact versions in benchmarks |

## Pipeline
```mermaid
flowchart TD
 B[Brief] --> O[Qwen3: orchestration]
 O --> D[Bounded filesystem discovery]
 D --> G[Qwen3: briefing and milestones]
 G --> C[Qwen3: inspect and propose assembly]
 G -->|Explicit C# request| P[Qwen3-Coder: create or change C#]
 P -->|Unity import and compile verified| C
 C --> R[Deterministic compatibility check]
 R -->|Supported| A[Assembly tools]
 R -->|Missing or incompatible| H[Human decision]
 A --> T[Targeted tests]
 T --> V[Qwen3-VL if visual changes]
 V --> Q[Qwen3: review against evidence]
 T -->|No visual checks required| Q
 Q --> U[Human milestone acceptance]
 T -->|Failure| F[Bounded recovery or stop]
```
GDD and milestones are generated once, revised only for approved changes. Each requirement has an ID and acceptance criteria. A milestone is preflighted before edits; approved partial execution is explicitly marked incomplete.

## Roles
Qwen3 handles orchestration, discovery, and assembly. The game-design specialist uses Qwen3 and the mandatory [game design foundation](GAME_DESIGN_REQUIREMENTS.md). The broader briefing
and review roles also use Qwen3. The briefing specialist turns the brief
and discovery evidence into the GDD and milestones. The review specialist
checks observed results against acceptance criteria. Qwen3-Coder is
reserved for requested C# source creation and changes. Qwen VL interprets
reference images and screenshots for color, shape, readability and approximate
visual consistency. Tools verify numeric dimensions and performance.

## OpenCode routing in the current harness

The `unity-orchestrator` uses Qwen3 and supports the dedicated
`unity-game-designer`, `unity-discovery`, `unity-assembly`, and `unity-programmer` dispatch roles, alongside the integrated specialist workflows. Those specialists
can also run directly. Discovery and native Editor assembly use Qwen3.
Explicit C# changes use Qwen3-Coder and are scoped to C# files under Assets.
The orchestrator passes the user brief and acceptance criteria to one
specialist at a time and uses each completed report to decide whether to
start a dependent stage. Source compilation and import evidence are required
before scene operations that depend on a new script. The general game-design contract is now checked by the design tool; full per-mechanic implementation review remains an integration increment.

The orchestrator's dispatcher owns the specialist-to-model mapping.
Its input contains the specialist and brief. It passes the mapped model
explicitly to a bounded headless OpenCode run and returns the report and
trace path. This addresses two observed behaviors in OpenCode 2.0.24.
Native delegation could inherit the parent model when the model argument
was omitted, and it accepted a Coder override for an assembly task.

## Runtime boundaries
Use sequential model execution. Run all harness models through one local Ollama server configured with `OLLAMA_MAX_LOADED_MODELS=1` and `OLLAMA_KEEP_ALIVE=5m`. The five-minute idle window keeps the current model warm between requests. A request for a different model can evict the idle model earlier so residency never overlaps on that server. Keep the harness on the server default rather than overriding keep-alive per request. Verify the configured service settings and observed residents with `ollama ps` before comparing runs. Model tags, quantization, tool calling, image input and routing are M1 experiments. Use compact task/result JSON rather than transferring chat histories. Controller owns budgets, permissions, state and stop decisions; OpenCode configuration alone is not assumed sufficient.

## Data flow
Brief -> mandatory game design foundation -> discovery evidence -> approved GDD -> milestone requirements -> assembly plan -> compatibility report -> scene/config changes -> validation report -> human decision. Store paths and hashes rather than full source/logs in state. Use a clean Git checkpoint per milestone.

## Greybox
Generate boxes, spheres, capsules, cylinders, cones and ramps, including compound objects. Typed specs include dimensions in meters, transforms, hierarchy, colors, collider intent and semantic role. Reuse materials, keep mesh complexity low and verify playability. No image-to-3D or texture generation.

The planned [object prototyping specialist](ROADMAP.md#planned-m5-specialist-object-prototyping)
handles authorized placeholders after asset discovery establishes a gap. It
composes primitives with typed Unity tools, applies material colors, and saves
a validated prefab. Its handoff contains the prefab path and validation
evidence. The assembly specialist owns placement and saving the target scene.


## Scene audio and effects prototyping

For the planned [scene audio and VFX specialists](ROADMAP.md#planned-m5-specialists-scene-audio-and-vfx),
the orchestrator routes scene and event requirements after discovery and any
required assembly. Sound design configures existing clips and playback hooks.
Sound mixing follows confirmed audio source setup and owns routing and levels.
The combined VFX and material specialist configures simple Unity effects,
material bindings, and scene triggers. It can update or create compatible
shaders and Shader Graphs for prototype effects when the brief calls for
authoring. It verifies compilation and rendered behavior in the fixture's
pipeline. See the [material and shader milestone](ROADMAP.md#planned-m5-specialization-materials-and-shaders). Each specialist
returns saved references and observable playback evidence so the orchestrator
can verify the combined scene.

## Scene animation prototyping

The planned [animation specialist](ROADMAP.md#planned-m5-specialist-animation)
reuses suitable Unity clips and rigs or creates basic keyframed clips through
Editor tools. The orchestrator supplies the verified scene object and trigger
from discovery or assembly. The specialist returns saved clip bindings and
playback evidence. Optional motion and transition polish depends on reliable
basic playback and separate visual review.

## Open decisions
Unity package layout, exact model versions, controller integration API, build targets and performance fixture. See the feasibility evidence for the operations tested so far.

## Transform intent

The assembly agent treats movement by a distance as an additive offset in
parent-local coordinates. It treats placement at coordinates as an absolute
world target. An explicit space in the brief takes precedence. Movement along
an object's rotated axes needs its orientation as well as its position.

Unity's native setter accepts local transform values. A root position can be
passed through directly for an absolute world placement. Parented world
placement requires a verified conversion to the parent's local coordinates.
The agent stops before writing if the necessary parent transform or conversion
cannot be verified. The [relative transform retest](BENCHMARKS.md#relative-transform-with-a-native-read-tool)
verified a scene root with the native component reader.
