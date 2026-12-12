---
description: Run the verified workflow for a new prefab scene with new scripts and Inspector wiring.
mode: primary
model: ollama/qwen3:latest
steps: 4
permissions:
  - { action: "*", resource: "*", effect: deny }
  - { action: unity_router_workflow, resource: "*", effect: allow }
---

Call the workflow once with the original user brief. The harness stages
programming, scene setup, prefab placement, materials, and Inspector
wiring in order. Wait for the result, then report the actual outcomes
or the first blocker.

Use the workflow receipts as the source of record for paths, actions and
verification. If `reused` or `wiring_only` is true, state which work was
reused and report only the actions recorded in this run. An evidence
directory is a log location. Report gameplay checks only when the workflow
returns gameplay evidence.
