# Research brief

Version: 0.1 | 2026-12-08 | Living specification

## Problem and hypothesis
Small studios face resource constraints during pre-production. The proposed intervention is a local, bounded, assembly-first framework that converts briefs into playable Unity prototypes using existing tested components and procedural colored primitives. Hypothesis: it improves functional success and reduces cumulative inference tokens, elapsed time and human intervention relative to unconstrained local coding, on a 24 GB VRAM workstation.

The user's earlier harness experiments reportedly suffered repeated planning/implementation/QA loops, excessive context and unsuccessful fixes. This is qualitative motivation, not controlled benchmark data.

## Research questions
Can small local models reliably discover and compose modules? Does filesystem discovery outperform catalog ingestion without losing recall? Does multiagent routing add enough value to justify model-switch overhead? Does deterministic assembly outperform skills-only prompting? Does the result meet indie prototype needs at lower total cost?

## Market validation
Interview US solo developers and small studios about prototype duration, labor cost, publisher requirements, AI restrictions, hardware, current tooling and willingness to pilot. Avoid leading questions. Collect anonymized responses with consent. Industry surveys motivate the problem but do not establish demand for this product.

Starting sources: [GDC industry research](https://gdconf.com/state-game-industry/), [Unity resources](https://unity.com/resources). Obtain dated reports and record sample, geography and exact figures before making market claims.

## Novelty and limitations
No claim of first-of-kind or proven savings. Compare prior art in RELATED_WORK.md and perform a broader literature review. Measure cost of authoring/maintaining reusable modules, not just runtime. Unity is proprietary; framework and local tooling are intended to be open. Funding readiness requires creative and business evaluation beyond technical validation.

## Status
Hypothesis defined; market interviews, literature review, controlled experiments and independent adoption evidence pending.
