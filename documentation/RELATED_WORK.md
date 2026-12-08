# Related work and technical references

Version: 0.1 | 2026-12-08 | Living specification

## Prior art leads
These repositories were identified in earlier discussion; descriptions are preliminary, and availability, current features and licenses must be checked before adoption. No code has been audited or executed.

| Project | Relevance / investigation question |
|---|---|
| [OpenGame](https://github.com/silentlamp/opengame) | Game generation and reusable skills; compare template/debug reuse with strict assembly |
| [Open Game Skills](https://github.com/jammyfu/open-game-skills) | Game development skills; investigate selective loading and context overhead |
| [AI Agents for Unity](https://github.com/ilezhnin/gamedev-ai-agents) | Brief/GDD/milestone agent workflow; compare iterative loops |
| [ForgeSkills](https://github.com/sekaikx/ForgeSkills) | Technical/art skills; investigate reusable procedural workflows |
| [Voyager](https://github.com/MineDojo/Voyager) / [paper site](https://voyager.minedojo.org/) | Executable skill reuse in Minecraft; not a Unity game generator |
| [MCP for Unity](https://github.com/CoplayDev/unity-mcp) | Engine tooling; potential adapter, not the core research contribution |

## Primary technical references
- [OpenCode agents](https://opencode.ai/docs/agents/), [tools](https://opencode.ai/docs/tools/), [permissions](https://opencode.ai/docs/permissions/), [custom tools](https://opencode.ai/docs/custom-tools/): agent roles and tool restrictions; verify installed version.
- [Ollama API](https://docs.ollama.com/api/introduction): local inference, telemetry and model lifecycle; verify exact fields and cancellation behavior.
- [Qwen3](https://github.com/QwenLM/Qwen3), [Qwen3-Coder](https://github.com/QwenLM/Qwen3-Coder), [Qwen3-VL](https://github.com/QwenLM/Qwen3-VL): model selection, capabilities and licenses.
- [ripgrep](https://github.com/BurntSushi/ripgrep): bounded filesystem search without catalog ingestion.
- [Unity command line](https://docs.unity3d.com/6000.0/Documentation/Manual/CommandLineArguments.html), [Unity Test Framework](https://docs.unity3d.com/Packages/com.unity.test-framework@latest): deterministic editor operations and tests.
- [JSON Schema](https://json-schema.org/): typed contracts and validation.
- [Blender Python API](https://docs.blender.org/api/current/): optional future procedural geometry, not MVP requirement.

## Review protocol
Record URL, access date, commit/version, license, capabilities, evidence, limitations and relevance. Compare local-only execution, strict assembly, discovery strategy, budget enforcement, compatibility, validation and hardware requirements. Mark unknowns explicitly. Do not infer novelty from missing documentation.
