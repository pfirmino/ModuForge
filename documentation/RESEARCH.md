# Research brief

Version: 0.1 | 2026-12-08 | Living specification

## Problem and hypothesis
Small studios face resource constraints during pre-production. The proposed intervention is a local, bounded, assembly-first framework that converts briefs into playable Unity prototypes using existing tested components and procedural colored primitives. The hypothesis is that the workflow can complete real Unity tasks, automate repeatable production steps, and shorten time to a verified outcome using local open models on a 24 GB VRAM workstation. Compare elapsed time and automation coverage at equivalent acceptance criteria, including work completed with human guidance or correction. Reduced human involvement is not a requirement.

The user's earlier harness experiments reportedly suffered repeated planning/implementation/QA loops, excessive context and unsuccessful fixes. This is qualitative motivation, not controlled benchmark data.

## Research questions
Can small local models reliably discover and compose modules? Can bounded filesystem discovery identify reusable solutions before implementation planning? Does multiagent routing add enough value to justify model-switch overhead? Does deterministic assembly outperform skills-only prompting? Does the result meet indie prototype needs at lower total cost?

## Market validation
Interview US solo developers and small studios about prototype duration, labor cost, publisher requirements, AI restrictions, hardware, current tooling and willingness to pilot. Avoid leading questions. Collect anonymized responses with consent. Industry surveys motivate the problem but do not establish demand for this product.

Starting sources: [GDC industry research](https://gdconf.com/state-game-industry/), [Unity resources](https://unity.com/resources). Obtain dated reports and record sample, geography and exact figures before making market claims.

## Novelty and limitations
No claim of first-of-kind or proven savings. Compare prior art in RELATED_WORK.md and perform a broader literature review. Measure cost of authoring/maintaining reusable modules, not just runtime. Unity is proprietary; framework and local tooling are intended to be open. Funding readiness requires creative and business evaluation beyond technical validation.

## Status
Hypothesis defined; market interviews, literature review, controlled experiments and independent adoption evidence pending.

## M4 prototype assembly findings

Two briefs completed unattended from the normal local OpenCode entry
point in a disposable Unity project. The orchestrator used one reviewed
recipe per brief, and the deterministic harness handled package discovery,
scene assembly, saved-state checks, and Play Mode checks. The 2D and
3D cases passed 44 and 38 saved checks respectively and preserved the
original scene. A missing controller and an unavailable Editor blocked
their respective negative runs before any assets were written.

These results establish that the harness can assemble and verify two
supported prototype templates from a brief. They leave open how well a
model can compose unfamiliar packages and how much time the framework
saves once authoring and maintenance are counted. The measured runs did
not require specialist model dispatch, and the captured provider usage
does not establish total primary model token cost. [M4 acceptance benchmark](BENCHMARKS.md#m4-unattended-opencode-acceptance)

The saved-scene replay follow-up confirmed that both verified scenes
can be exercised again from OpenCode without rebuilding. The
cross-scene palette test also verified six exact material colors when
the target started closed. It exposed a separate reporting failure:
the Unity action succeeded and produced a receipt before the OpenCode
connection closed. [Replay and palette benchmark](BENCHMARKS.md#m4-saved-scene-replay-and-palette-transfer)
