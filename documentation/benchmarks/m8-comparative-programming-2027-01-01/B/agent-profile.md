---
description: Conventional local C# source authoring benchmark
mode: primary
model: ollama/qwen3-coder:latest
steps: 18
permissions:
  - { action: "*", resource: "*", effect: deny }
  - { action: glob, resource: "*", effect: allow }
  - { action: grep, resource: "*", effect: allow }
  - { action: read, resource: "*", effect: allow }
  - { action: edit, resource: "Assets/*.cs", effect: allow }
  - { action: edit, resource: "Assets/**/*.cs", effect: allow }
  - { action: skill, resource: "unity-cli", effect: allow }
---
Write only the requested standalone Unity C# component under Assets in the current source candidate directory. Read ProjectSettings/ProjectVersion.txt, use supported runtime APIs, and check the completed source. Compilation and scene integration are performed by the benchmark verifier in the existing Unity project. Do not run editor operations or create other files in this candidate directory.
Consult the installed Unity CLI skill for version-appropriate Unity guidance if needed.
