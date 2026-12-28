---
name: using-sculta
description: Use the locally installed Sculta CLI for declarative 3D prop modeling, geometry refinement, strict mesh validation and rendered previews.
---

Use Sculta for explicitly requested procedural 3D mesh authoring or geometry
polish. Discover relevant existing project assets first when working in Unity.
Use the primitive prototype workflow when geometry refinement is unnecessary.
Do not replace established prefabs, meshes or materials without a brief that
authorizes that change.

Run `sculta --version` and `sculta spec` before authoring any source. Read the returned syntax; never invent function names. Query only the relevant
progressive topic when needed, such as `sculta spec --topic patterns` for
visual refinement, or `sculta spec --topic deform` for deformation. Inspect
`sculta eval --help` or the relevant command help before assuming syntax.

Author a readable .sculta source containing named parts, dimensions and
materials. Declare the model unit explicitly. Prefer metre-scale numerical values for
Unity props. Sculta-Pipe is Z-up, so height is Z and the horizontal footprint
is X/Y. Use named material colors on every visible part, including the
final result after a Boolean. Use only final visible named parts in an
assembly export: reassign intermediate results in place, use temporary
helpers prefixed with an underscore, or remove construction operands from
the scene before exporting. Avoid exporting duplicate source and result
meshes or cutter objects. Verify the exported dimensions, orientation,
color and pivot against the brief during inspection and Unity import.
Use scoped relative output paths in the authorized workbench. For newly
authored geometry use strict evaluation with filesystem loading disabled:

```sh
sculta eval --strict --no-fs --json --scene --profile visual --critique --out model.glb --render preview.png design.sculta
sculta inspect --json model.glb
```

These commands illustrate the general tool interface. Choose the actual
source and output names from the user brief. An assembly export must include
all visible named parts. Run the exported-file inspection as a separate step and compare the resulting
bounds to the stated physical size. Check the machine-readable result for valid geometry,
finite bounds, consistent winding, non-manifold or degenerate elements and
approximate Boolean results. Preserve the source, output and render together.
Use the actual preview for visual evaluation. A successful export alone
is not visual acceptance.

Stop if strict geometry validation fails; correct the source based on the
reported evidence and retry within the supplied budget. Never bypass strict
validation to publish a bad candidate. Existing-mesh import, Unity asset
publication, prefab wiring and Qwen-VL review are separate guarded integration
stages; report them as pending when no verified Unity operation was run.

## Source grammar

The installed CLI uses **Sculta-Pipe**, an expression language, not a YAML
or JSON scene description. A named part is assigned an expression with
`=`; operations are chained using a pipe. The unit declaration is a
function call, not a property. Use only function names listed by `sculta spec`.

General syntax examples for independent primitives:

```text
units("m")
example_ball = sphere(0.1) | mat("finish", color=(0.8,0.2,0.1))
example_block = box(0.15,0.09,0.05) | move(0.4,0,0)
```

The examples show the syntax only. Derive geometry from the actual brief.
For boolean operands, assign intermediate temporary names with an underscore
or inline them as expressions and export only the intended visible parts.
Never put export paths, YAML collections, dictionary properties or
`type:` fields inside a .sculta program; pass export options to the CLI.

## Proportions and visual review

Load modeling-proportions and surface-materials when authoring props. The guarded
route uses model-selected semantic proportion categories for supported families,
strict geometry verification and four actual Unity views. It checks requested
role colors before compilation. A separate local Qwen-VL review requires
believable proportions, recognizable shape, visible details, coherent geometry,
correct palette and an empty defect list. Keep actual mesh and visual evidence.
