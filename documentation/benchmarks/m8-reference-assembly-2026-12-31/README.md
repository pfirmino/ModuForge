# M8.4 initial assembly benchmark

The local OpenCode orchestrator received scene specifications, successful
M8.3 asset receipts, new scene paths and visual acceptance requests.
Each scene assembly and review ran unattended; harness changes occurred
between runs. All scenes are in the existing ModuForgeM5Specialists
Unity project. Initial runs preceded dedicated timing/token ledgers.

- 2D corrected repeat: M8ReferenceSideC.unity, 97.48% pixel agreement
  within RGB distance 45, all four landmark checks passed.
- 3D corrected: M8ReferencePerspectiveD.unity, 94.17% pixel agreement,
  all projected bounds and Qwen-VL passed.
- 3D fresh repeat: M8ReferencePerspectiveRepeat.unity, 94.35% pixel
  agreement, minimum projected IoU 0.8628, 28.503 seconds,
  1,689 recorded tokens, 11 tool calls.

The rejected or inferior attempts are deliberately retained. Visual
model claims of identical images are not treated as exact equivalence;
the objective measurements describe the remaining differences.

## Compound scene and correction stage

- Compound 2D house, reopened scene: passed, 99.03% pixel agreement,
  32.186 seconds, 1,169 recorded model tokens.
- Compound 3D table: the initial projected bounds were incomplete.
  Isometric projection and measured orientation corrected the bounds.
  Independent coverage still rejected the oversized dark leg region
  despite a positive visual verdict.
- Final unattended correction: 13,505 model tokens. The support-region
  ratio improved from 2.4436 to 1.1134. Corrected tabletop ratio 1.3657,
  projected IoU 0.9969, both visual and objective checks passed.
  Final scene: Assets/Scenes/M8ReferenceCompoundTableHRevision1.unity.
  The parent historical receipt retains the initial failed metrics and
  the successful nested correction receipt; the latter is the accepted
  result. Original prefabs were preserved.

## Remaining correction routes

| Run | Result | Seconds | Local model tokens |
| --- | --- | ---: | ---: |
| 2D camera | Passed | 57.006 | 3394 |
| 2D placement | Passed | 60.837 | 3426 |
| 3D lighting | Passed | 50.833 | 4296 |
| 3D camera | Passed | 64.491 | 4552 |
| 3D placement | Passed | 65.451 | 4392 |
| Compound geometry correction repeat | Passed | 100.808 | 13158 |
| 3D material | Passed | 68.094 | 4440 |

The correction-fixtures directory contains only intentionally
inaccurate starting estimates. The operator supplied each brief and
did not intervene during the run. Failed attempts demonstrate the
need for objective routing signatures; the original Qwen3
classification and effective specialist decision are recorded.
The lighting repeat was interrupted by a system restart before a
final receipt was written. Unity subsequently reported a software
terms dialog, so the repeat remains inconclusive.

## Final acceptance and single-brief reconstruction

| Run | Seconds | Model tokens | Tool calls | Result |
| --- | ---: | ---: | ---: | --- |
| Final lighting repeat | 32.009 | 4534 | 35 | Passed |
| Final material repeat | 24.147 | 4475 | 25 | Passed |
| Clean 2D | 8.562 | 1256 | 11 | Passed |
| Clean 3D | 11.994 | 1688 | 11 | Passed |
| Mismatched receipt | 0.014 | 0 | 2 | Correctly rejected |
| Single brief 2D path | 80.606 | 24463 | 81 | Passed |
| Single brief 2D attachment repeat | 76.077 | 22099 | 78 | Passed |
| Single brief 3D attachment | 98.021 | 34314 | 81 | Passed |
| Single brief 3D path repeat | 99.262 | 34368 | 79 | Passed |

Nested interpretation, modeling and assembly receipts are preserved
under each complete reconstruction run. Failed attempts were retained
including backdrop classification, truncated JSON, target dimension,
camera and light validation, and primitive face errors. The final
3D path repeat passed with 95.70% pixels within RGB distance 45 and
minimum projected IoU 0.8795. See the [final acceptance report](../../M8_4_ACCEPTANCE.md).

The project owner approved representative M8.4 acceptance on 2026-12-31.
