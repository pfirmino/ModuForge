# Project principles

Version: 0.1 | 2026-12-08 | Living specification

## Normative requirements
1. Local-first: no paid inference or external AI calls in end-user workflows. Use local open models for the research workflow and benchmarks.
2. Assembly-first: reuse existing validated modules, recipes and assets. No new gameplay source or modification of module internals in Assembly Mode.
3. Tool-driven discovery: use filesystem paths, search commands and focused inspection. No centralized catalog, catalog chunking, vector database or whole-library prompt injection.
4. Deterministic-first: delegate search, wiring, checks and measurement to ordinary code whenever possible.
5. Context-bounded: load only task-specific evidence; enforce both context-window and cumulative-token limits outside the model.
6. Fail-fast: stop on missing capability, repeated failure, exhausted budget or lack of measurable progress.
7. Human-in-the-loop: obtain explicit approval for new module development, scope changes and milestone acceptance.
8. Validation-first: targeted objective checks; no redundant full-suite execution or model-only success claims.
9. Prototype-first: prioritize playable mechanics, readable colored primitives, correct scale and performance over final art.
10. Model-led evaluation: give the local agent the brief and access to general harness tools. The local agent owns discovery and execution choices. Keep operator-authored task solutions out of the agent session.
11. Open collaboration: free framework, reproducible evidence, optional donations and sponsorship; no paid feature requirement.
12. Game design foundation: before complete-game implementation, explicitly define the player, goals, objectives, interactions, per-action feedback, rules, outcomes, progression, buffs and debuffs or their applicability, juice and accessibility. Derive observable acceptance requirements from the approved design. See [mandatory game design requirements](GAME_DESIGN_REQUIREMENTS.md).

## Reference projects and test fixtures

TubbyNinja is a playground for testing ModuForge. Its project-owned
assets, source, scenes, and game design must not serve as references,
templates, or sources for the framework or gameplay library. Build
ModuForge modules from scratch. The Asset Store packages
CharacterEditorPackage and JMO Assets may be consulted as third-party
references when relevant. Test evidence from the playground verifies
harness behavior. Check each package's license before incorporating
or redistributing its content.

## Non-goals for MVP
Finished commercial games, unrestricted autonomous coding, neural mesh, image and texture generation, ComfyUI, model fine-tuning, multi-engine support and guaranteed investor readiness.

Local deterministic procedural mesh modeling and geometry refinement using Sculta
are explicitly included from M7. Preserve the primitive-first workflow and
reuse existing assets when they meet the brief.

## Change control
Record decision, rationale, date, affected specs and evidence. User decisions override proposed defaults; changes to hard constraints require explicit approval.

## Unity rendering and project scope

Every new Unity project explicitly requested through ModuForge must use
Universal Render Pipeline (URP), with the appropriate 2D or 3D renderer
and an assigned pipeline asset. Verify the active pipeline before declaring
project setup complete. Existing projects retain their configured pipeline
unless migration is requested. Reuse the designated Unity project for tests;
use separate scenes for isolation.

All ModuForge-owned Unity components belong to the single
`com.moduforge.prototyping` package (display name ModuForge). Keep reusable
gameplay, UI, effects, audio, animation, materials and prototype assets
in categorized module folders within it. New modules must never introduce
a separate Unity package manifest.


New ordinary 3D mesh and skinned-mesh surface materials created under
URP must use the exact `Universal Render Pipeline/Lit` shader. Verify the
saved asset and renderer references. Preserve existing materials and
specialized 2D sprite, particle and explicitly requested custom effect
shader workflows.
