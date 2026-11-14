# Workspace guard and reliable agent cycle

## Why the previous attempt stopped

`Permission denied: external_directory` means OpenCode blocked a path outside the opened workspace. It is not a Linux chmod problem. The old orchestrator guessed `/home/pfirmino/UnityProjects` and stopped before delegating.

## Install

Merge `opencode_harness/` into `~/.config/opencode/` and restart OpenCode. The new plugin `plugins/unity-workspace-guard.ts` registers `unity_workspace`. Do not replace your personal model credentials or local permissions without reviewing the example config.

Start OpenCode **from the Unity project root**, e.g.:

```bash
cd /home/pfirmino/Documents/Unity/TubbyNinja
opencode
```

Do not launch from `~` or a general `UnityProjects` parent folder. A root is valid only if it contains `Assets/`, `Packages/manifest.json`, and `ProjectSettings/ProjectVersion.txt`.

## Expected preflight

1. `unity_workspace` => `READY` and the exact workspace.
2. `unity_model_route` => selected-model mode.
3. Read active milestone and target scene from that workspace.
4. Delegate planning and assembly serially when Qwen routing applies; run deterministic QA and gameplay tests; repair failures; report READY_FOR_APPROVAL only with evidence.

If workspace invalid, stop with `BLOCKED_INVALID_WORKSPACE`. If a tool reports `external_directory`, do not chmod or change directory; report the blocked command and correct it to operate inside the workspace.

## Local model note

Your latest `ollama list` contained `qwen3-coder:latest` and `qwen3-vl:8b-instruct-q4_K_M`, but **not** `qwen3:latest`. Install the planning model using `ollama pull qwen3:latest` if you want dual-model routing. Otherwise use Qwen3-Coder for all stages until it is available. `OLLAMA_MAX_LOADED_MODELS=1` controls residency, not installation.

## Boundaries and validation

This plugin checks the workspace and instructs agents to stay there; it is not an OS filesystem sandbox. Keep Bubblewrap for enforcement. It does not run the complete cycle itself; the orchestrator delegates through native OpenCode tools. Unity CLI/PlayMode acceptance evidence remains required to mark gameplay complete.

## Quick test

Ask: `Call unity_workspace and unity_model_route. Report the workspace and model, then run git status --short in the workspace. Do not modify anything.`

If the plugin is not loaded, check OpenCode's plugin startup logs; do not let the agent guess a workspace as a fallback.
