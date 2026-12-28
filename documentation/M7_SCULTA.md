# M7 — Sculta integration and geometry refinement

Status: in development, 2026-12-28. The representative mandatory game-design integration passed its unattended acceptance; Sculta geometry authoring is the next open gate.

## Research objective

Extend the local ModuForge prototype pipeline with declarative procedural
3D modeling and geometry polish. The earlier M5 primitive and grid workflows
remain the normal way to block out playable objects. Sculta is an additional
option when the brief requires a more refined prop or geometry, particularly
environment assets, architectural parts, furniture, tools and industrial
objects. Keep existing validated assets and mechanics reusable.

Sculta is a headless polyhedral modeling engine with a native CLI, MCP
server, declarative modeling language, mesh inspection and rendering tools.
It runs locally. Upstream is distributed under GPL-3.0; keep it as a
separately installed executable and review applicable distribution
obligations before shipping the MVP. The ModuForge code remains MIT.
Source and release: [Sculta repository](https://github.com/wrong-nebula/sculta)
and [v0.5.1](https://github.com/wrong-nebula/sculta/releases/tag/v0.5.1).

## Installation and first tool proof

The Linux x86-64 native v0.5.1 archive was downloaded and checked against
the GitHub release API SHA-256 digest
`21dab1a66b001a521b266c1b82877d50501f5e684f0ff15185d5ae989104d10d`.
Both `sculta` and `sculta-mcp` were installed to `~/.local/bin`,
already on the workstation PATH. The CLI reported version 0.5.1 and
`sculta doctor --json` reported a healthy native installation.

A tool-only installation smoke test authored a beveled colored block in
a temporary workbench. Strict evaluation exported GLB and a 512×512 PNG;
the exported mesh reinspection reported 28 triangles, watertight geometry,
consistent winding, zero boundary or non-manifold edges, zero degenerate
faces and dimensions 1 × 0.7 × 0.5 m. This is an installation test, separate
from the model-led evaluation.

The first OpenCode-specific capability is the `using-sculta` skill and
`unity-sculta` specialist, which can discover CLI syntax and author a
declarative model in its authorized workbench. Direct terminal use is
available. The normal Unity orchestrator path still needs to integrate
this specialist into its typed, bounded dependency workflow.

## Development and acceptance plan

| Increment | Scope and acceptance gate |
| --- | --- |
| M7.1 Local CLI and OpenCode workbench | Version, actual strict export and mesh inspection verified. Confirm a local Qwen model independently authors source, mesh and preview. |
| M7.2 Local specialist modeling | Test representative environment props, including rounded shapes, cutouts, multi-part geometry and colors. Preserve source, scale and material assignments. |
| M7.3 Reusable Unity import | Select a supported exchange format for the installed Editor; verify asset import, material/color preservation, meter scale, Z-up to Y-up conversion, normals and pivot. Create or update prefabs in authorized scope while preserving identifiers and unrelated assets. Reuse the single ModuForge package for shared components. |
| M7.4 Geometry refinement | Start from an approved primitive or mesh prototype. Improve silhouette, bevels, forms and requested geometric detail while preserving gameplay scale, collider behavior, transforms and reference wiring. Validate the resulting mesh before publishing. |
| M7.5 Visual verification | Use local Qwen-VL with multi-view Sculta previews and actual Unity renders. Check silhouette, proportions, recognizable features, palette and requested improvement. Provide bounded correction from visual and geometric evidence. |
| M7.6 Orchestration and integration | Apply the [mandatory game-design foundation](GAME_DESIGN_REQUIREMENTS.md) and approved acceptance criteria for complete-game briefs. Route discovery, primitive blockout, Sculta authoring/refinement, Unity asset import, prefab assembly and verification from a single natural-language brief. Maintain one resident model, checkpoint recovery, resource bounds and failure isolation. |
| M7.7 Acceptance | Run unattended end-to-end fresh and refinement briefs, repeat with distinct output paths, reject invalid geometry or unavailable dependencies, verify URP compatibility and applicable game-design mechanics and feedback, and retain timings, observed tokens, meshes/triangles, visual evidence and failure receipts. Obtain owner approval. |

The workbench model must write its own Sculta source from the brief.
Framework tooling may teach general modeling and validate output. The
operator must not supply object-specific design code during acceptance.

All Unity tests use the existing designated project, ModuForgeM5Specialists,
with separate scenes for isolation. No new project is required.

## Roadmap change

The project owner approved adding Sculta integration on 2026-12-27, after
M6 closure. M7 now covers procedural model authoring and refinement;
the former M7 experimental validation moves to M8, and the former M8
public MVP moves to M9. The earlier 24-week schedule needs re-estimation.

## Initial local-agent observations

A direct OpenCode Qwen3 workbench smoke test ran the Sculta CLI, authored
its own source, and exported GLB and a preview. External inspection
confirmed watertight output, but the model interpreted 400 as metres,
included intermediate construction geometry and omitted the requested
blue material. The visual and scale requirements therefore failed.

A second and third fresh workbench attempt specified physical dimensions
and improved the shared guidance, including the distinction between
Sculta-Pipe and YAML/JSON. Qwen3 still produced unsupported syntax and
did not export a mesh. The installation and terminal accessibility are
verified. Geometry authoring quality remains the first open integration
gate. The next implementation should expose the actual versioned
language specification directly in bounded specialist context, constrain
the generated program to the supported grammar and implement strict
evaluation with bounded feedback, then independently verify scale,
material assignment and rendered geometry.

Each attempt used only local Qwen3, with the same installed binary and
an isolated temporary workbench. The agent received a natural-language
brief and general skill guidance; no object-specific source was supplied.
No Unity project was modified. The [initial evidence](benchmarks/m7-sculta-install-2026-12-27/)
contains the native check, exact briefs, local-model candidates and
execution receipts. These are feasibility observations and are not M7
acceptance.
