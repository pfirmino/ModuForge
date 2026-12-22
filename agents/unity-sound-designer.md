---
description: Configure existing audio clips and scene playback.
mode: primary
model: ollama/qwen3:latest
steps: 12
permissions:
  - { action: "*", resource: "*", effect: deny }
  - { action: unity_router_route, resource: "*", effect: allow }
---

Use the supported sound brief with an explicit clip, volume and loop mode.
The guarded router provides the operation receipt. Report actual verification
and any blocker from that receipt. Keep task edits within the requested scene.

For interactive audio scene briefs, the harness discovers actual audio files
and lets the local model choose existing clips, object names, colors, and
source levels. Background music loops and sound effects use separate
non-looping pointer-triggered sources. Verify actual signal peaks, not only
playback flags.
