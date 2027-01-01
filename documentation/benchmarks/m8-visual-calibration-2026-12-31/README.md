# M8.5 initial retrospective calibration

The manifest lists 20 historical judgments and their independent
acceptance labels. The labels are sourced from documented prototype
geometry, observed image landmarks, actual scene capture and verified
corrections. It deliberately includes known problematic judgments.

Reproduce from the repository root:

```sh
python3 tools/unity_visual_calibration.py documentation/benchmarks/m8-visual-calibration-2026-12-31/cases.json
```

Raw Qwen-VL decisions correctly classified 12 of 20 cases, with eight
false accepts and no false rejects. Of 13 cases with recorded objective
acceptance checks, raw visual judgments classified eight correctly and
the joint gate classified all 13 correctly. The retrospective selection
is not a held-out test and does not establish general model accuracy.
No additional inference tokens were consumed in this historical replay.

See `cases.json` for labels, evidence paths and rationale, and
`result.json` for the confusion matrices and individual decisions.
