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
 D --> G[Qwen3-Coder: briefing and milestones]
 G --> C[Qwen3-Coder: inspect and propose assembly]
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
Qwen3 orchestrates work and assigns tasks. A Qwen3-Coder briefing specialist turns the brief and discovery evidence into the GDD and milestones. A separate Qwen3-Coder programming specialist verifies reusable files and proposes typed configuration and assembly actions. A Qwen3 review specialist checks observed results against acceptance criteria. Qwen VL interprets reference images and screenshots for color, shape, readability and approximate visual consistency. Numeric dimensions and performance are verified by tools, not vision. No agent can self-certify success.

## Runtime boundaries
Use sequential model execution initially; unload or verify memory headroom before switching. Model tags, quantization, tool calling, image input and routing are M1 experiments. Use compact task/result JSON rather than transferring chat histories. Controller owns budgets, permissions, state and stop decisions; OpenCode configuration alone is not assumed sufficient.

## Data flow
Brief -> discovery evidence -> GDD -> milestone requirements -> assembly plan -> compatibility report -> scene/config changes -> validation report -> human decision. Store paths and hashes rather than full source/logs in state. Use a clean Git checkpoint per milestone.

## Greybox
Generate boxes, spheres, capsules, cylinders, cones and ramps, including compound objects. Typed specs include dimensions in meters, transforms, hierarchy, colors, collider intent and semantic role. Reuse materials, keep mesh complexity low and verify playability. No image-to-3D or texture generation.

## Open decisions
Unity package layout, exact model versions, controller integration API, license, build targets and performance fixture. No implementation has been tested.
