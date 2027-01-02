# ModuForge
Local-first, assembly-first game prototyping framework for Unity.

**Status:** Early research prototype. Initial Unity integration tests have passed, and broader testing is just beginning.

ModuForge is a public, open-source research project under the [MIT License](LICENSE). It explores whether solo developers and small studios can use local Qwen models and reusable Unity components to automate repeatable prototype work and shorten production time without paid inference. Human guidance and review are part of the workflow.

## Where the project stands

| Milestone | Current state |
| --- | --- |
| Initial Unity interaction proof | Accepted. OpenCode loaded the Unity skill and local Qwen3 completed independently verified prefab placement and simple transforms on TubbyNinja. |
| M0 Research and scope | The research question and experimental protocol are documented. Broader prior-art review and user interviews are pending. |
| M1 Feasibility and budgets | Passed and approved on 2026-12-13. The unattended acceptance suite passed all 12 stages, and a separate check verified compilation with Unity in the background. See the [benchmark](documentation/BENCHMARKS.md#background-compilation-and-clean-m1-retest). |
| M2 Module contracts and discovery | Passed and approved on 2026-12-14. Local OpenCode verified the Level 1 contract and a disposable copy, and blocked both invalid camera bindings before writing. See the [benchmark](documentation/BENCHMARKS.md#m2-colocated-contract-acceptance-replay). |
| M3 Minimal assembly proof | Passed and approved on 2026-12-14. Local OpenCode assembled the reviewed 2D TubbyNinja slice from a blank scene, verified the interaction in Play Mode, and blocked a missing dependency before writing. See the [benchmark](documentation/BENCHMARKS.md#m3-visible-prototype-colliders). |
| M4 | Reusable 2D/3D gameplay modules and unattended integration evidence are ready for owner acceptance. |
| M5 | Passed and approved on 2026-12-22. Representative graybox, audio, VFX, material, shader and animation tests passed locally, including URP and independent Music/SFX bus verification. See the [final benchmark](documentation/BENCHMARKS.md#m5-independent-audio-buses--acceptance). |
| M6 | Passed and approved on 2026-12-27. Two unattended mixed-specialist acceptance runs passed all 15 stages. [Integration evidence](documentation/M6_INTEGRATION.md) includes local recovery, checkpoints and resource limits. |
| M7 | Passed and approved on 2026-12-29. Two final unattended mixed-game runs passed all 15 stages and 22 game-design requirements; checkpoint recovery and resource controls passed. See [Sculta and orchestration evidence](documentation/M7_SCULTA.md). |
| M8 | M8.1 representative asset replacement acceptance passed, including textured GLB, sprite/texture swaps, scoped prefab updates and Humanoid animation retargeting. M8.2 local image interpretation passed with path and attachment repeats. M8.3 representative image-guided asset modeling passed with native 2D/3D prefabs, Sculta, reuse and independent verification, approved by the project owner. M8.4 representative reference-driven scene reconstruction passed, including single-brief local-path and attachment repeats, compound assembly, saved-scene verification and bounded automatic correction; approved by the project owner on 2026-12-31. M8.5 representative broader modeling and visual validation passed and approved on 2026-12-31; M8.6 comparative experiments are in progress; four-arm placement and component-wiring comparisons are recorded. |
| M8.7 / P1 | Next priority immediately after M8.6 approval: [local framework self-development bootstrap](documentation/ROADMAP.md#m87--p1--controlled-local-framework-self-development), ahead of other development and public release. |
| M9 | Public MVP and release validation are planned after the bootstrap. [Future capability roadmap](documentation/Model_Forge_Post_MVP_Roadmap.md). |

Every complete game developed through ModuForge requires an explicit [game design foundation](documentation/GAME_DESIGN_REQUIREMENTS.md), supported by the local Qwen3 game-design specialist.

The current implementation includes the OpenCode orchestrator, local specialist agents, and guarded Unity Editor tools. The reviewed 2D slice has Play Mode evidence. Broader gameplay, builds, Unity skill coverage, and production speedups remain unverified. See the [roadmap](documentation/ROADMAP.md), [benchmark protocol](documentation/BENCHMARKS.md), and [skill compatibility report](documentation/UNITY_SKILL_COMPATIBILITY.md) for the evidence and open checks.

## Start here
To set up the harness, follow the [installation guide](documentation/INSTALL.md).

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

Install the pinned Unity skill and configure the local Editor connection by
following the [installation guide](documentation/INSTALL.md).

Use the `unity-discovery` agent with `ollama/qwen3:latest` and supply the
absolute Unity project path. For the TubbyNinja fixture, the agent uses
`tools/unity-discover find WallRun` for a sorted search of Packages and Assets,
then `tools/unity-discover status` to query the open Editor. The OpenCode config
selects the loopback Ollama provider and sets Qwen3 temperature to zero with
a fixed seed. Record the model digest and observed tool calls for each run.
Add the ModuForge checkout’s `tools/` directory to `PATH` for the OpenCode process. For headless runs, use `OPENCODE_DISABLE_CLAUDE_CODE=1 opencode run --standalone --agent unity-discovery --model ollama/qwen3:latest --format json` with that request. Use the resulting tool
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

All reusable Unity components are installed from the single [ModuForge package](packages/com.moduforge.prototyping/README.md).
