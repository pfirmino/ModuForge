# ModuForge
Local-first, assembly-first game prototyping framework for Unity.

**Status:** Early research prototype. Initial Unity integration tests have passed, and broader testing is just beginning.

ModuForge is a public, open-source research project under the [MIT License](LICENSE). It explores whether solo developers and small studios can use local Qwen models and reusable Unity components to automate repeatable prototype work and shorten production time without paid inference. Human guidance and review are part of the workflow.

## Where the project stands

| Milestone | Current state |
| --- | --- |
| Initial Unity interaction proof | Accepted. OpenCode loaded the Unity skill and local Qwen3 completed independently verified prefab placement and simple transforms on TubbyNinja. |
| M0 Research and scope | The research question and experimental protocol are documented. Broader prior-art review and user interviews are pending. |
| M1 Feasibility and budgets | Early testing is underway. Qwen3 and Qwen3-Coder passed a scoped read-only workflow. Qwen3 completed prefab placement, a relative move and rotation, and an absolute placement with rotation reset through typed Unity Editor tools. Next are core Editor operation tests for existing script attachment and Inspector reference assignment, followed by deterministic local verification and cost measurements. Reliable cold starts, Qwen3-VL, and budget enforcement still need validation. |
| M2–M8 | Module contracts, a repeatable assembly pipeline, gameplay modules, visual checks, multi-agent routing, comparative benchmarks, and a public MVP are planned. |

The current implementation consists of the OpenCode configuration, a discovery agent, and local Unity CLI tools. Gameplay, builds, broader Unity skill execution, and production speedups remain unverified. See the [roadmap](documentation/ROADMAP.md), [benchmark protocol](documentation/BENCHMARKS.md), and [skill compatibility report](documentation/UNITY_SKILL_COMPATIBILITY.md) for the evidence and open checks.

## Start here
Start with the [principles](documentation/PRINCIPLES.md), [architecture](documentation/ARCHITECTURE.md), and [roadmap](documentation/ROADMAP.md).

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
| [Benchmarks](documentation/BENCHMARKS.md) | Experimental protocol and initial tooling comparison |

## Proposed repository layout
```text
ModuForge/
  README.md
  AGENTS.md
  documentation/         # living specifications
    BENCHMARKS.md        # benchmark protocol and results
  agents/                # OpenCode research agents
  skills/                # locally installed Unity skill
  tools/                 # deterministic CLI tools
  packages/              # future Unity modules, recipes and assets
  schemas/               # future structured contracts
  examples/              # future sample briefs and prototypes
  tests/                 # future framework tests
```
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

## Unity skill compatibility

Run `tools/unity-skill-check` to check the installed guide index, guide
frontmatter, and Bash syntax for the bundled shell scripts. With Ollama and
TubbyNinja open, add `--model qwen3:latest` or `--model qwen3-coder:latest`
to run the read-only OpenCode fixture. The command prints an evidence directory
and exits with a failure if required tool calls or results are missing.

See the [compatibility report](documentation/UNITY_SKILL_COMPATIBILITY.md)
for the checks, limits, and fixtures still needed.

## License

The [MIT License](LICENSE) covers ModuForge's own code and documentation.
Unity, the separately installed Unity Agent Plugin, model weights, and other
third-party dependencies retain their respective licenses. The Unity Agent
Plugin uses the [Unity Companion License](https://github.com/Unity-Technologies/unity-agent-plugin/blob/fa46de8591a2e9be4be75de54fb1fe7ca0e8f802/LICENSE.md).

For scene assembly, start OpenCode from the Unity project root and select
`unity-assembly`. It uses the connected Unity Editor's typed MCP tools for
scene inspection, prefab instantiation, transform updates, and scene saves.
The agent has filesystem glob access for asset discovery. Its permissions
exclude shell commands, file edits, package changes, and script execution.

## Specialist routing

From the Unity project root, select `unity-orchestrator` to route a brief.
For headless use, select the agent and model explicitly:

```sh
opencode run --standalone --agent unity-orchestrator --model ollama/qwen3:latest "<Unity brief>"
```

The orchestrator delegates discovery to `unity-discovery`, native Unity Editor
operations to `unity-assembly`, and requested C# changes to `unity-programmer`.
The programmer uses `ollama/qwen3-coder:latest` and can edit C# files under
`Assets/`. The orchestrator waits for a specialist report before starting
dependent work. The assignment and the specialist's report remain distinct
from compilation or Play Mode evidence.

For direct programming, select `unity-programmer` and
`ollama/qwen3-coder:latest`. Existing asset placement stays with the tooling-only
assembly agent.
