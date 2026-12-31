# M8.3 reference asset modeling acceptance

All authoring attempts were initiated from OpenCode with the configured
local Qwen3 and Qwen-VL models in the existing
`/home/pfirmino/UnityProjects/ModuForgeM5Specialists` Unity project.
The operator supplied only the brief and original reference/specification
inputs. All authoring and visual review ran unattended within each attempt.
Harness improvements occurred between completed runs. No Unity scene
was created for this milestone increment.

The original controlled 2D and 3D references are from the M8.2 benchmark.
The additional original house and table illustrations are in `fixtures/`.
The independent landmark and saved-bounds evaluators are never supplied
to the local models.

| Attempt | Result | Seconds | Recorded model tokens |
| --- | --- | ---: | ---: |
| Path admission | Failed, quoted path required | 0.02 | 0 |
| Flat depth | Failed, depth zero rejected | 13.81 | 1017 |
| 2D fresh | Passed, four prefabs | 233.67 | 13518 |
| 3D first | Four physical assets passed, backdrop failed | 138.73 | 23538 |
| 3D retry | Passed, three reused prefabs | 118.76 | 24521 |
| 2D repeat | Passed, four reused prefabs | 129.76 | 13732 |
| 3D repeat first | Backdrop classification rejected | 132.01 | 24365 |
| 3D final repeat | Passed, four reused, URP Lit checked | 121.32 | 23593 |
| House interpretation | Passed, five semantic parts | 42.10 | 3590 |
| House initial | Independent visual failure despite model pass | 34.67 | 6172 |
| House corrected | Passed, minimum landmark IoU 0.9879 | 47.00 | 6042 |
| House repeat | Passed, minimum landmark IoU 0.9879 | 30.77 | 6196 |
| Table interpretation | Passed, five semantic parts | 45.26 | 3651 |
| Table initial | Independent visual failure despite model pass | 44.66 | 8175 |
| Table geometry rejection | Correctly rejected invalid support geometry | 34.81 | 11389 |
| Table contact-only | Supports connected but incorrect depth layout | 35.87 | 8172 |
| Table corrected | Passed, four supports in distinct corners | 35.49 | 8253 |
| Table repeat | Passed, saved meshes, shaders, bounds and contact | 37.20 | 8243 |
| Invalid specification | Rejected before model inference or asset mutation | 0.013 | 0 |
| Sculta initial | Failed, repeated flat roof choice exhausted budget | 230.14 | 47822 |

Each attempt directory includes the exact brief in its result receipt
where available, model plans, rendered previews, verdicts and available
tool/token ledgers. The first admission failure predates recording the brief.
The benchmark records failed and partially successful attempts explicitly,
including false positives emitted by Qwen-VL. Actual assets remain in the
designated Unity project.

Independent checks:

```sh
python3 evaluate_house.py fixtures/house-side.png house-repeat/house-0-0.png
python3 evaluate_table.py table-repeat/result.json
```

Prototype scale is estimated as five units per image height. Single-view
depth is estimated; only the projected aspect ratio of a clearly separated
rectangular surface is measured assuming approximately equal isometric
axis scales. No exact metric reconstruction or broad photographic
fidelity is asserted.

The Sculta orientation attempt also failed its existing specialist visual
gate, because the legacy gable geometry ran along the wrong axis for the
entrance-facing reference. The corrected front-facing gable route passed
both the specialist's geometry/import/visual tests and the independent
reference-crop Qwen-VL review. A fresh repeat passed after a bounded
specialist retry.

| Sculta attempt | Result | Seconds | Recorded model tokens |
| --- | --- | ---: | ---: |
| Orientation failure | Tool-call budget exhausted after shape rejection | See receipt | 37666 |
| Corrected | Passed | 81.87 | 16109 |
| Repeat | Passed | 123.67 | 19807 |

The child specialist receipts, generated Sculta source, mesh inspection,
Unity import and rendered views are preserved with the reference reviews.
The imported house has a stylized palette and front elevation, with
approximate rather than identical roof and door proportions. The 2D
pixel-landmark threshold applies to the direct 2D compound route; the 3D
procedural route is judged as a prototype with independent mesh and
multi-view validation.

Final legacy-specification compatibility repeat with original-byte identity
validation passed all four reused 2D prefabs in 127.15 seconds using
13,746 recorded tokens. The final regression suite passed 37 tests.

The project owner approved M8.3 representative acceptance on 2026-12-31.
