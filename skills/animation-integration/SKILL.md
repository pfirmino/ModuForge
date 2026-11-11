---
name: animation-integration
description: Configure character animation and gameplay synchronization. Use when working on Unity game development tasks involving animation integration.
---

# animation-integration

## Procedure

Inspect supplied rig, Avatar, clips, existing controllers and animation architecture.
- Validate rig type, scale, root motion policy, clip loop flags, bindings and import warnings.
- Reuse existing Animator controllers where possible; define parameters and transitions deliberately.
- Configure idle, locomotion, jump, wall-run, attack, hit and death only as required.
- Check transitions, layers, masks, events and clip names; do not assume retargeting compatibility.
- Keep gameplay state authoritative unless the design explicitly uses root motion.
- Verify animations on actual scene instances in PlayMode and test state transitions.
- Missing animation clips should be marked BLOCKED or fulfilled with an explicit placeholder.

## Completion contract

Report changes, evidence, failed checks, remaining blockers and next action. Never self-certify a milestone; defer final status to the deterministic harness.
