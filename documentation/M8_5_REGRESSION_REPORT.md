# M8.5 error trace and regression report — 2026-12-31

All six new unattended OpenCode workflows reached their expected results in the designated existing ModuForgeM5Specialists Unity project. The local Qwen3 orchestrator and Qwen-VL reviewer completed the briefs using the reusable harness. The operator launched briefs and inspected receipts after completion. One attempted overlapping launch was rejected by the execution lock and subsequently rerun sequentially.

## Failure trace and corrective measures

| Original failure | Root cause and harness correction | Regression evidence |
| --- | --- | --- |
| Arch opening probe failed | Exported GLB is grounded while normalized checks use a centered vertical coordinate. Convert probes into the actual bounds before measuring occupancy. | Exported arch and solid wall independently produce expected opposite outcomes; fresh arch passes. |
| Visual rejection of open arch | Preview background can resemble solid material. Render functional props against a contrasting background; if measured opening and visual defect conflict, rerender the saved prefab against another background and request a fresh verdict. | Fresh arch and blind positive pass; blind solid-wall negative rejected. Alternate-background retry was not required in this live rerun. |
| Truncated or incomplete review JSON | Structured model replies can omit fields or be invalid. Require typed, complete verdict fields, retry once, reject persistent malformed output. | Injected truncated/incomplete replies recover or fail closed; all fresh live reviews complete. |
| No-defect sentinel treated as defect | Model returned a sentence stating no defects inside the defects array. Normalize only unequivocal no-defect text, preserve raw text and required boolean judgments. | Positive sentinel and genuine defect rejection tested. |
| Generic prefab discovery | Ground/floor/platform terms could match unrelated asset names. Require explicit naming for generic names, word boundaries for distinctive names and exact paths where supplied; reject missing explicit paths. | Generic-word regression and fresh three-prefab showcase pass. |
| Normal texture used as base color | Shared candidate selection allowed data maps into the diffuse candidate list. Separate base-color, normal and packed/occlusion selection and verify saved map bindings. | Fresh rack uses wood and metal base textures, five normal, five packed and five occlusion maps. |
| Poor lighting readability | Insufficient fill left shadow-facing geometry dark. Add bounded camera-facing fill and measure pixels with fill on/off after scene save and bake. | New showcase brightened 95,602 pixels, average gain 27.35, with one saved lightmap and eight lightmapped renderers. |

## Fresh unattended results

| Workflow | Result | Seconds | Recorded local tokens |
| --- | --- | ---: | ---: |
| Arched gateway | Pass, first attempt | 31.328 | 9,155 |
| Industrial shelf | Pass, first attempt | 34.197 | 10,884 |
| Hollow planter | Pass, first attempt | 30.273 | 8,864 |
| Warm URP showcase | Pass | 20.099 | 3,315 |
| Blind arch | Accepted as expected | 11.115 | 4,611 |
| Blind solid wall | Rejected as expected | 12.841 | 4,645 |
| Total | 6/6 expected outcomes | 139.853 | 41,474 |

The showcase saved and reopened `Assets/Scenes/M85RegressionShowcase.unity`, preserving 29 source dependencies and three prefab links. Its verifier confirmed seven normal-mapped renderers, five packed-map and five occlusion-map bindings, one lightmap, URP Lit, non-overlapping placement and postprocessing changes across 379,344 pixels. The independent local visual reviewer accepted the rendered scene.

The 46-test Python regression suite passed. The recorded time and token totals cover the six finished workflow receipts, excluding the rejected overlapping launch, setup and local unit tests. The lock rejected concurrency as designed; the operator had started the showcase too early. The sequential rerun did not require a harness change. The malformed-response tests use injected responses, since an invalid live reply cannot reliably be forced. Local visual judgments remain probabilistic; bounded recovery and fail-closed checks preserve the acceptance gate. The project owner approved M8.5 on 2026-12-31 after reviewing rendered results.

[Fresh receipts, exact briefs, model usage and screenshots](benchmarks/m8-regression-2026-12-31/summary.json). [Original failure evidence](benchmarks/m8-broader-modeling-2026-12-31/README.md).
