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

## Open-model animation and rigging references

Reviewed December 8, 2026. These references describe author-reported runs
and tool capabilities. ModuForge has not reproduced the results or audited
the tools and their licenses for adoption.

| Reference | Reported result and relevance |
|---|---|
| [Local Qwen and OpenCode Blender rigging report](https://www.reddit.com/r/LocalLLM/comments/1xk4vwk/i_used_local_qwen38_flashnext_nvfp4_to_create_a/) | A developer reports using local Qwen3.8 Flash-Next NVFP4 through OpenCode V2 on an RTX 5090 to model, rig, and animate a crystal golem. The workflow used Blender Python and iterative operator guidance. It is an assisted rigging example in Blender. |
| [Animated Pagoda over MCP](https://aartiles.github.io/local-model-benchmarks-site/demos/blender-mcp-pagoda-sushi-v160/) | The benchmark author reports that local Qwen3.8 Flash Next built an animation in a live Blender session through MCP, with a separate headless Blender check. The public render is an example of model-led animation plus independent verification. |
| [AnkleBreaker Studio Unity MCP release notes](https://github.com/AnkleBreaker-Studio/unity-mcp-server/releases) | The maintainers report building and reimporting a real three-frame sprite clip through MCP, with all sprite references resolved and no console errors. The notes do not identify Qwen as the caller. Sprite frame swaps require object-reference keyframes on the SpriteRenderer rather than numeric transform curves. |
| [ykh09242 Unity MCP sprite tools](https://ykh09242.github.io/unity-mcp/reference/tools/animation/manage_sprite/) | The tool reference documents grid slicing, clip creation from slices, and Animator Controller setup. It provides a design reference for typed operations. The source does not establish a successful Qwen run. |

No reviewed example matches the exact ModuForge combination of Qwen3, OpenCode,
and Unity for sprite animation or rigging. A candidate first animation fixture
uses an existing grid sprite sheet and character: slice the sheet, create one
looping clip, and bind it to the character. Verify saved sprite references,
frame order, frame rate, loop settings, and Play Mode playback. Keep bone
placement and skin weights as distinct later fixtures with visual checks.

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
