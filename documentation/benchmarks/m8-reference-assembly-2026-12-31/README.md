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
