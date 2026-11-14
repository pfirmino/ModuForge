# Native OpenCode routing: conditional Qwen / selected model

This release replaces the previous external `sequential-model-stage.mjs` and `agent-cycle.sh` model orchestration. It preserves the existing 2D assembly, chunked catalog, Unity CLI QA and behavior gate.

## Install
Merge the archive `opencode_harness/` into `~/.config/opencode/`, including `plugins/unity-native-model-routing.ts`, `agents/`, `rules/`, `scripts/` and project overlay. **Delete obsolete `scripts/sequential-model-stage.mjs` and `scripts/agent-cycle.sh` from your existing global installation**; merge alone will not remove them. Restart OpenCode to load plugin/agents.

## Run
Choose `unity-orchestrator` as primary agent, then select any model in the OpenCode UI and ask it to implement the active milestone. The orchestrator calls `unity_model_route` to inspect its actual session model. If local Ollama Qwen: native Task delegates sequentially to `unity-qwen-planner` (qwen3) and `unity-qwen-assembler` (qwen3-coder). If GPT, Opus, or any non-Qwen model: the orchestrator retains the selected model and works directly; no fixed-Qwen subagent calls.

This uses OpenCode native model-per-subagent selection, **not** a hot swap of the primary session. It avoids external OpenCode processes. It cannot guarantee GPU memory eviction: configure Ollama server with `OLLAMA_MAX_LOADED_MODELS=1` and check `ollama ps`. It also cannot guarantee that the selected model supports every tool.

## Verification
Ask orchestrator to invoke `unity_model_route` and show its JSON before changes. Test once with qwen3-coder and once with GPT/Opus. Check OpenCode tool trace for sequential Task calls only in Qwen mode. Test that behavior gate refuses missing Unity PlayMode evidence. If `mode=unknown`, the harness deliberately stays on the selected model rather than risking an unauthorized Qwen switch.

## API compatibility
Plugin uses standard `@opencode-ai/plugin` tool API and OpenCode client `session.messages`. The exact response shape may vary by OpenCode version; verify with your installed version. This package has not been run against your local OpenCode or Unity Editor.
