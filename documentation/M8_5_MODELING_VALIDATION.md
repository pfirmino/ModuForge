# M8.5 — Broader modeling and visual validation

Status: in development, 2026-12-31. M8.4 representative acceptance
was approved and committed before this increment.

## Objective and sequence

Expand the practical local modeling capability while measuring the
reliability of visual judgments against independent geometry and
render evidence. Continue using the existing ModuForgeM5Specialists
Unity project, one ModuForge package, supported URP Lit surfaces, and
only local OpenCode/Qwen3/Qwen-VL for authoring and acceptance.

1. Freeze the M8.3/M8.4 benchmark baseline and calibrate visual
   judgments against known accepted and rejected geometry. Separate
   raw Qwen-VL verdicts from objective evidence and record false
   positives and false negatives. Evaluate fresh held-out fixtures
   before selecting acceptance thresholds.
2. Extend parameterized and freeform modeling families through
   existing native Unity primitive and Sculta workflows. Prioritize
   unfamiliar compound environment props and structures requiring
   meaningful openings, negative space, curved or beveled surfaces,
   and coherent proportions. Preserve reusable prefab and asset
   metadata. Test both source and imported mesh topology, part
   relationships, surface bindings and rendered multi-view quality.
3. Validate procedural and reusable texture/shader and lighting
   workflows in URP. Include base color and material properties,
   supported UV maps, normal and other appropriate maps, lighting
   variation, and reference-driven preview consistency. Reuse
   project assets before creating new ones. Keep subjective visual
   checks distinct from independent geometry and material validation.
4. Run fresh and repeated unattended OpenCode briefs against
   previously unseen fixtures, including deliberately invalid
   geometry or visual mismatches. Apply bounded corrections and
   compare local model precision, failure modes, cost and independent
   acceptance. Ask the project owner for milestone approval once
   representative requirements pass.

## Initial retrospective visual calibration

A reproducible calibration manifest selects 20 labeled historical
M8.3 and M8.4 visual judgments. The labels come from already
documented independent landmark, mesh, projected geometry and
scene-capture findings. The local visual-model decisions are
read from saved receipts. No model calls were made in this replay.

| Measure | Raw Qwen-VL | Combined objective and visual gate |
| --- | ---: | ---: |
| All labeled cases | 20 | — |
| True accepts | 11 | — |
| True rejects | 1 | — |
| False accepts | 8 | — |
| False rejects | 0 | — |
| Accuracy among all labeled cases | 60.0% | — |
| Cases with comparable recorded objective gates | 13 | 13 |
| Correct outcomes on comparable cases | 8 | 13 |
| False accepts on comparable cases | 5 | 0 |

The comparable subset contains both accepted and rejected cases with
actual contemporaneous measurements. The combined gate is a replay of
recorded judgments and recorded objective checks, not a prospective
evaluation of independently tuned thresholds. The sample was
deliberately selected to include previously observed failures. Its
accuracy is not an estimate of population-level Qwen-VL reliability.
Fresh held-out tests and human visual review remain required.

[Calibration manifest, result and reproduction instructions](benchmarks/m8-visual-calibration-2026-12-31/README.md).

## Representative implementation and final acceptance

Status: representative M8.5 acceptance passed, pending project-owner
approval. Tests were initiated through OpenCode and used only local
Qwen3/Qwen-VL and the existing ModuForgeM5Specialists Unity project.
Every modeling, projection, calibration and scene-authoring attempt
ran unattended after its brief. General harness improvements and
independent verification occurred between completed attempts.

### Added modeling and surface capabilities

Three new parametric families expand the existing Sculta workflow:

- Masonry arched openings use a continuous Boolean-cut body, curved
  crown and unobstructed passage. Exported triangle projections
  independently verify opening clearance, side supports and crown.
- Open shelving uses model-selected shelf count and panel dimensions
  with connected uprights and clear storage compartments. Exact
  occupancy and empty-compartment probes are verified on the export.
- Hollow planters use a tapered curved outer body and Boolean-cut
  interior. Independent vertical-ray checks verify open top, solid
  base and wall presence. Source and imported meshes pass strict
  manifold, winding, dimensions and triangle-budget checks.

The 3D-to-2D projection route reads actual saved URP Lit prefab mesh
geometry and produces editable per-part sprite projections with
proportional bounds and negative space. The saved texture alpha
channel is verified pixel-for-pixel. These are clean flat prototype
silhouettes; the 3D lighting and texture detail are not baked into
the 2D sprites.

The surface workflow discovers and reuses existing base textures and
normal maps independently. It can author local procedural normal,
packed metallic-smoothness and occlusion textures, save them in
Unity, verify shader keywords, binding paths, channel variation,
texture scale, UVs and tangents. The occlusion texture is a procedural
surface approximation and does not replace geometry-baked ambient
occlusion.

Environment showcases validate warm and cool daylight, actual Unity
baking, saved lightmaps, postprocessing, preserved source assets and
normal/packed/occlusion bindings after reopening. The presentation
fill option renders an additional comparison with the fill disabled
and checks a measurable improvement in shadow-side readability.

### Representative acceptance

| Requirement | Result |
| --- | --- |
| Unfamiliar arched opening | Fresh and repeat passed; strict Boolean topology and six probes |
| Open storage rack | Fresh and repeat passed; three shelves, two open compartments and material separation |
| Hollow tapered planter | Fresh and repeat passed; open top, solid base and curved wall |
| 2D compatibility | Arch and rack fresh/repeat plus planter side-view passed, exact saved alpha checks on final projections |
| Base-color and normal maps | Passed with discovered asset reuse and new locally generated maps |
| Packed metallic-smoothness and procedural occlusion | Corrected and repeated successfully, five saved bindings of each map type |
| Warm/cool lighting, URP and postprocessing | Passed Unity bake, reopen, source dependency fingerprints and changed-render checks |
| Blinded prospective visual judgments | Three true accepts, three true rejects, zero false positives/negatives on six controlled cases |
| Independent negative geometry | Solid wall rejected for arch and shelf targets; capped vessel rejected for open-planter target |
| Regression suite | 42 tests passed |

### Measurement and caveats

Seventeen selected accepted modeling, projection and showcase runs
consumed 97,609 recorded local-model tokens and 365.529 seconds.
The historical benchmark includes failed trials, rejected visual
verdicts, separate calibration runs and their costs; the selected
aggregate is not total research cost.

The held-out visual-model cohort includes three accepted functional
props and three rejected target/asset pairs, using two negative
assets. All six raw local Qwen-VL reviews and independently measured
geometry checks agreed with the acceptance labels. The model was
shown only the target description and actual rendered views, with
asset identity and expected label withheld. This small controlled
cohort is evidence for the tested functional assets, not a population
estimate of visual-model accuracy. The earlier retrospective results
remain available as a separate sample.

Earlier failed attempts identified the GLB grounded-origin convention,
false-negative opening judgments caused by a confusing preview
background, truncated structured output, a no-defect sentence
returned in the defects field, generic scene words misidentified as
prefab names, and a real data-map/base-color binding error despite a
positive model verdict. The harness corrected these issues and
retained all historical evidence. The packed-map repeat used actual
wood and metal base textures rather than normal textures in color
slots. The final baked showcase verified seven normal-mapped
renderers and five packed/occlusion bindings with 29 preserved source
dependencies. A separate readable warm variant measured 96,032 pixels
brightened by the presentation fill, with average positive RGB gain
27.19.

All three new families and surface-map routes have fresh/repeated
acceptance. The broader freeform space, complex organic geometry,
arbitrary photographic fidelity and generalization across developer
projects remain research limitations. M8.5 was approved by the project owner on 2026-12-31 at
representative prototype fidelity. M8.6 controlled comparative
experimental validation remains open.

[Full historical benchmark and exact briefs](benchmarks/m8-broader-modeling-2026-12-31/README.md).

A subsequent error-trace regression passed all 46 unit tests and six fresh unattended OpenCode workflows. See the [regression report](M8_5_REGRESSION_REPORT.md) for the original causes, corrective measures, fresh receipts and limitations.
