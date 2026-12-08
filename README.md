# ModuForge
Local-first, assembly-first game prototyping framework for Unity.

**Status:** documentation only; no implementation or benchmark results yet. Name provisional.

Goal: enable small studios and solo developers to assemble playable, editable, performance-conscious prototypes on a 24 GB VRAM workstation using local Qwen models and reusable validated solutions. Not a finished-game generator or guarantee of funding.

## Start here
Read [Principles](docs/PRINCIPLES.md), [Architecture](docs/ARCHITECTURE.md) and [Roadmap](docs/ROADMAP.md). Load other documents only when relevant. Requirements are marked MUST; proposed defaults are subject to experiments. Update documents with evidence as milestones progress.

| Document | Purpose |
|---|---|
| [Research](docs/RESEARCH.md) | Hypothesis and market validation |
| [Related work](docs/RELATED_WORK.md) | Prior art and references |
| [Module spec](docs/MODULE_SPEC.md) | Reusable components and local documentation |
| [Compatibility](docs/COMPATIBILITY_SPEC.md) | Contracts and deterministic checks |
| [Discovery](docs/CATALOG_SPEC.md) | Terminal-driven discovery; no catalog |
| [Context](docs/CONTEXT_POLICY.md) | Context and token controls |
| [Execution](docs/EXECUTION_POLICY.md) | Modes, budgets, stop rules |
| [Validation](docs/VALIDATION_SPEC.md) | Evidence and acceptance |
| [Benchmarks](docs/BENCHMARKS.md) | Experimental protocol, empty results |

## Proposed repository layout
```text
ModuForge/
  README.md
  AGENTS.md
  docs/                  # living specifications
  .opencode/             # future agent and skill configuration
  tools/                 # future deterministic CLI scripts
  packages/              # future Unity modules, recipes and assets
  schemas/               # future structured contracts
  examples/              # future sample briefs and prototypes
  benchmarks/            # future fixtures and measured results
  tests/                 # future framework tests
```
Only documentation is included in this release. Other paths are planned, not working implementations. Unity remains proprietary; the framework and local AI tooling are intended to be open, subject to dependency and model license review. Apache-2.0 is a candidate license, not yet adopted.
