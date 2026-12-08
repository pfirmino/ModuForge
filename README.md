# ModuForge
Local-first, assembly-first game prototyping framework for Unity.

**Status:** OpenCode integration smoke-tested on TubbyNinja. No benchmark results yet. Name provisional.

Goal: enable small studios and solo developers to assemble playable, editable, performance-conscious prototypes on a 24 GB VRAM workstation using local Qwen models and reusable validated solutions. The research tests whether this workflow can complete real tasks, automate repeatable production steps, and shorten production time without paid inference. Human guidance, correction, and approval are expected. Not a finished-game generator or guarantee of funding.

## Start here
Read [Principles](documentation/PRINCIPLES.md), [Architecture](documentation/ARCHITECTURE.md) and [Roadmap](documentation/ROADMAP.md). Load other documents only when relevant. Requirements are marked MUST; proposed defaults are subject to experiments. Update documents with evidence as milestones progress.

| Document | Purpose |
|---|---|
| [Research](documentation/RESEARCH.md) | Hypothesis and market validation |
| [Related work](documentation/RELATED_WORK.md) | Prior art and references |
| [Module spec](documentation/MODULE_SPEC.md) | Reusable components and local documentation |
| [Compatibility](documentation/COMPATIBILITY_SPEC.md) | Contracts and deterministic checks |
| [Discovery](documentation/CATALOG_SPEC.md) | Terminal-driven discovery; no catalog |
| [Context](documentation/CONTEXT_POLICY.md) | Context and token controls |
| [Execution](documentation/EXECUTION_POLICY.md) | Modes, budgets, stop rules |
| [Validation](documentation/VALIDATION_SPEC.md) | Evidence and acceptance |
| [Benchmarks](documentation/BENCHMARKS.md) | Experimental protocol, empty results |

## Proposed repository layout
```text
ModuForge/
  README.md
  AGENTS.md
  documentation/         # living specifications
  agents/                # OpenCode research agents
  skills/                # locally installed Unity skill
  tools/                 # future deterministic CLI scripts
  packages/              # future Unity modules, recipes and assets
  schemas/               # future structured contracts
  examples/              # future sample briefs and prototypes
  benchmarks/            # future fixtures and measured results
  tests/                 # future framework tests
```
The OpenCode research configuration and discovery agent are included. The Unity skills are installed locally from a pinned upstream revision. The Unity framework packages and benchmark fixtures are planned. Unity remains proprietary; the framework and local AI tooling are intended to be open, subject to dependency and model license review. Apache-2.0 is a candidate license, not yet adopted.

## OpenCode smoke test

The official Unity Agent Plugin skill is installed locally at
`~/.config/opencode/skills/using-unity`. Its pinned source is [Unity Agent Plugin at fa46de85](https://github.com/Unity-Technologies/unity-agent-plugin/tree/fa46de8591a2e9be4be75de54fb1fe7ca0e8f802).
To reproduce the installation, check out that revision and copy the entire
`skills/using-unity` directory plus the upstream `LICENSE.md` into that local
skill directory. Preserve the reference tree and its relative paths.

Use the `unity-discovery` agent with `ollama/qwen3:latest` and supply the
absolute Unity project path. For the TubbyNinja fixture, the agent uses
`tools/unity-discover find WallRun` for a sorted search of Packages and Assets,
then `tools/unity-discover status` to query the open Editor. The OpenCode config
selects the loopback Ollama provider and sets Qwen3 temperature to zero with
a fixed seed. Record the model digest and observed tool calls for each run.
Add `~/.config/opencode/tools` to `PATH` for the OpenCode process. For headless runs, use `OPENCODE_DISABLE_CLAUDE_CODE=1 opencode run --standalone --agent unity-discovery --model ollama/qwen3:latest --format json` with that request. Use the resulting tool
events as evidence of skill loading, file discovery and Editor connectivity.
