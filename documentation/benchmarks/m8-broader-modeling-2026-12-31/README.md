# M8.5 broader modeling and visual-validation benchmark

All authoring and review attempts were launched through OpenCode with
the configured local Qwen3 and Qwen-VL models, using the existing
ModuForgeM5Specialists Unity project. General harness changes were
made between completed attempts. No operator-authored task solution
was given to the local agent. Actual Unity assets remain in that
project; the evidence folders contain source, exported GLB, render,
model decisions, verification and token/time receipts as available.

## Selected accepted runs

| Test | Seconds | Recorded model tokens | Result |
| --- | ---: | ---: | --- |
| Arch | 25.563 | 8932 | Strict mesh and through-opening passed |
| Arch normal-map repeat | 26.561 | 9128 | Passed, reused normal and base map |
| Storage rack | 25.187 | 9135 | Three shelves / two compartments passed |
| Storage rack normal-map repeat | 28.558 | 9270 | Five UV and normal-map bindings passed |
| Hollow planter | 24.249 | 8870 | Positive cavity and base probes passed |
| Hollow planter repeat | 25.104 | 8818 | Passed |
| Packed-map corrected | 33.607 | 10883 | Five base, normal, packed and occlusion mappings passed |
| Packed-map repeat | 29.618 | 10755 | Passed, base and normal maps kept distinct |
| Arch 2D projection repeat | 11.273 | 1729 | Exact saved mask passed |
| Shelf 2D projection repeat | 13.819 | 1701 | Five exact saved masks passed |
| Planter side projection | 11.741 | 1743 | Exact saved mask passed |
| Cool showcase | 18.639 | 3216 | Actual baked lighting and normal maps passed |
| Warm showcase | 18.382 | 3245 | Three prefabs, eight lightmapped renderers |
| Packed-map showcase | 20.685 | 3353 | All map bindings and 29 source dependencies preserved |
| Readable warm showcase | 24.686 | 3372 | Actual baked lighting and fill comparison passed |

See accepted-runs.json for the selected 17 accepted-run aggregate,
including the initial 2D projections. Failed runs and blind
calibration cases are recorded independently. Tokens are the
observed local-model ledger for the workflow, not unmetered
OpenCode reporting overhead.

## Held-out calibration

The six blind reviews tested accepted arch, shelving and hollow
planter targets and rejected mismatched solid-wall and closed-vessel
renders. The model received only the rendered views and target,
without prefab identity, expected class or functional probe results.
Fixed normalized mesh-ray probes independently confirmed the
acceptance classes. Raw visual accuracy and the combined objective
gate both classified all six cases correctly. This small selected
cohort does not establish general accuracy.

Reproduce the independent evaluation from the repository root:

```sh
python3 tools/unity_visual_calibration.py documentation/benchmarks/m8-broader-modeling-2026-12-31/held-out-cases.json
```

The benchmark retains actual failures, visual false negatives,
schema errors and the misleading raw pass of the initial
wrong-texture binding attempt. A corrected result must pass the
objective material-binding and geometry gates. The final warm
showcase compares the actual saved presentation lighting with and
without fill. The procedural occlusion maps represent surface
relief, not geometry-baked ambient occlusion.
