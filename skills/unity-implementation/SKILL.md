---
name: unity-implementation
description: Implement the planned Unity feature in small, maintainable, reviewable steps.
---

# Unity Implementation

1. Re-read the plan and acceptance criteria before coding.
2. Inspect related code and match the project's architecture, naming, input system, render pipeline, and serialization conventions.
3. Prefer small changes and plain C# logic that can be tested independently.
4. Keep Unity API calls in appropriate lifecycle methods; avoid expensive allocations in per-frame methods unless justified.
5. Use `[SerializeField] private` for Inspector-tuned references where appropriate, validate required references, and fail with actionable errors.
6. Do not add dependencies or change project-wide settings unless the brief requires it.
7. For scenes/prefabs, prefer the tested Unity CLI/editor automation. Verify resulting assets in the project and inspect diffs.
8. Never edit `Library/`, `Temp/`, `obj/`, `Logs/`, `Build/`, `Builds/`, or package caches.
9. After each meaningful change, run a relevant fast check before proceeding.
10. Update the plan if implementation reveals a real constraint. Do not silently change acceptance criteria to hide a failure.
