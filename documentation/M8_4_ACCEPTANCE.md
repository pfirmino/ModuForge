# M8.4 reference-driven Unity scene assembly — final acceptance report

**Date:** 2026-12-31
**Status:** Representative acceptance passed and approved by the project owner on 2026-12-31.

The purpose of this increment is to reconstruct editable Unity prototype
scenes from reference images through the normal OpenCode orchestrator
using local Qwen3 and Qwen-VL, with automatic handoff between interpretation,
modeling, assembly and visual correction. All recorded authoring attempts
used the existing ModuForgeM5Specialists project and were unattended after
the brief. Harness changes and independent review occurred between
completed attempts. No paid inference or operator-authored task solution
was supplied.

## Acceptance matrix

| Requirement | Final result |
| --- | --- |
| 2D and 3D reference-driven scene assembly | Passed, fresh and repeat |
| Local-path and attached image admission | Passed, both dimensions |
| Complete single-brief image-to-scene handoff | Four successful runs, including cross-input repeats |
| Reusable assets and missing asset modeling | Passed using native 2D/3D and existing M8.3 modeling workflows |
| Editable saved scenes and prefab links | Passed after reopening in the designated Unity Editor |
| Compound 2D and 3D scenes | Passed, including distinct revised geometry |
| Camera and placement correction | Passed independently in 2D and 3D |
| Material and lighting correction | Passed, including fresh repeats |
| Geometry correction repeatability | Passed, including independent region coverage and revised prefab |
| Invalid dependency handling | Passed, mismatched receipt rejected before inference or scene mutation |
| Regression suite | 39 tests passed |

## Final single-brief acceptance

| Input | Result scene | Seconds | Recorded local-model tokens | Tool calls | Pixels within RGB distance 45 |
| --- | --- | ---: | ---: | ---: | ---: |
| 2D local path | M8ReferenceImageEndToEnd2DB.unity | 80.606 | 24463 | 81 | 97.49% |
| 2D OpenCode attachment repeat | M8ReferenceImageEndToEnd2DRepeat.unity | 76.077 | 22099 | 78 | 97.48% |
| 3D OpenCode attachment | M8ReferenceImageEndToEnd3DB.unity | 98.021 | 34314 | 81 | 92.99% |
| 3D local path repeat | M8ReferenceImageEndToEnd3DRepeatG.unity | 99.262 | 34368 | 79 | 95.70% |

Each completed the image interpretation, asset modeling and saved scene
verification under the same outer workflow budget. The 3D runs retained
four verified physical prefab instances and represented the nonphysical
backdrop through the camera. All scenes are under Assets/Scenes. Token and
tool figures count the harness's observed local inference and tool ledger;
they do not include unmetered OpenCode user-facing response overhead.
Pixel agreement is a tolerance-based metric, not exact image identity.

## Direct scene assembly and correction checks

| Test | Seconds | Recorded tokens | Result |
| --- | ---: | ---: | --- |
| Final clean 2D | 8.562 | 1256 | Passed, 97.48% pixel agreement |
| Final clean 3D | 11.994 | 1688 | Passed, 94.52% pixel agreement |
| 2D camera correction | 57.006 | 3394 | Passed |
| 2D placement correction | 60.837 | 3426 | Passed |
| 3D camera correction | 64.491 | 4552 | Passed |
| 3D placement correction | 65.451 | 4392 | Passed |
| Lighting correction repeat | 32.009 | 4534 | Passed |
| Material correction repeat | 24.147 | 4475 | Passed |
| Compound geometry correction repeat | 100.808 | 13158 | Passed |
| Mismatched receipt | 0.014 | 0 | Correctly rejected; no scene created |

The four single-brief successful runs used 115,244 recorded model tokens
and 353.966 seconds in aggregate. This is a selected successful-run
summary; failed trials, correction overhead and operational interruptions
are retained in the historical benchmark and must be included when
calculating overall research cost or success rates.

## Important findings and framework improvements

- A saved scene must reopen and prove the expected linked prefab instances
  and camera before the actual render is accepted. Rendering only those
  roots in an isolated preview scene prevents other loaded scenes from
  contaminating acceptance.
- Numerical projected landmark checks distinguish a shared camera-scale
  error, displaced instance centers and a ground-projection mismatch.
  Semantic material-region coverage catches oversized parts despite an
  inaccurate positive visual model verdict.
- Geometry correction generates a separate prefab through the existing
  modeling specialist. The repeat passed with a support-region area ratio
  of 1.0876 and projected bounds IoU of 0.9975. Material correction
  restored verified source bindings. Camera, placement and lighting
  revisions preserve the original asset.
- The final lighting repeat identified a diagnostic ambiguity between
  underexposure and a color-dependent floor-edge measurement. When
  projected geometry already aligns, scene-wide luminance has precedence.
- The full workflow needed bounded retries for truncated model JSON,
  valid angular conventions, correct nonphysical backdrop classification,
  target-dimension shape constraints, primitive face semantics, recovery
  of unique connected color regions from crop evidence, and camera-relative
  lighting. These changes address general observations instead of
  prescribing the fixture objects.
- One lighting repeat was interrupted by a machine restart, and another
  was blocked by a local inference timeout. The original attempts remain
  recorded; the final repeat passed after recovery without Unity scene
  mutation by the operator.

## Scope and remaining research

The project owner approved M8.4 at representative prototype fidelity on 2026-12-31.
Single-image hidden depth, exact camera parameters and arbitrary geometry
remain estimates or unsupported cases. The benchmark uses controlled
original reference images and a compound house/table, so it does not
establish broad photographic or production-art fidelity. The broader
modeling and visual validation of M8.5 and controlled comparative
experiments of M8.6 remain separate open roadmap increments.

[Historical benchmark with exact briefs and receipts](benchmarks/m8-reference-assembly-2026-12-31/)
and [implementation findings](M8_IMAGE_REFERENCE.md).
