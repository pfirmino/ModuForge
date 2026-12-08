# Unity skill compatibility

Audit date December 8, 2026. The installed Unity Agent Plugin is pinned to
`fa46de8591a2e9be4be75de54fb1fe7ca0e8f802`. The local harness uses OpenCode
2.0.24, Ollama, Unity CLI and Pipeline 1.0.1, and TubbyNinja on Unity 6000.6.3f1.

## Bundle audit

All 35 index entries resolve to installed guides with matching frontmatter.
All 305 literal local Markdown links in those guides resolve.
All 26 bundled shell files passed `bash -n`. The check covers the entry
structure and Bash parsing. C# and HLSL compilation, script side effects, and
guide-specific prerequisites need their own fixtures.

OpenCode registers `using-unity` as the entry skill. Its topic guides are Markdown
references reached from that entry. The harness adds a bounded terminal command
for reading a guide by name, alongside explicit commands for asset discovery
and Editor status. This avoids giving the model an absolute command path to
transcribe. The upstream bundle is kept at its pinned revision, and the
OpenCode adaptations live in the harness agent and tools.

## Coverage and gaps

| Workflow | Checks and prerequisites |
| --- | --- |
| Unity CLI and Pipeline | Live fixture checks entry skill loading, reading the installed Pipeline guide, finding WallRun assets and querying Editor status. |
| Project, package, and asset changes | Need a disposable Unity fixture with before-and-after scene, package and asset checks. Compile and run the relevant tests after an authorized change. |
| UI, graphics, optimization, audio and gameplay workflows | Need small fixtures with the required render pipeline, packages and assets. Verify rendered output or runtime behavior where applicable. |
| Build and XR scripts | Bash syntax checked. Execution needs the target Editor modules, SDKs and suitable build or device fixtures. |
| Cloud, multiplayer, Vivox, ads and purchases | Need the relevant Unity products, accounts and test environments. Keep these service workflows outside the local-only benchmark. |
| CAD and asset transformation | Needs the Transform CLI, compatible SDK, and a representative source asset. |
| Visual review | Needs an image-enabled Qwen3-VL tool path and a Unity screenshot fixture. |

Some guides refer to client-specific tool names or to online documentation.
For an offline read-only run, use installed references and the harness commands.
When a guide needs a tool, package or service missing from the fixture, record
the prerequisite and seek a supported workflow before enabling additional
permissions. Model responses alone do not establish successful execution.

The trace validator also rejected the earlier installation smoke trace, which
contained successful discovery and Editor calls but lacked the required guide
read. This checks that the added guide step cannot be skipped silently.

## Local model run evidence

- **Qwen3 `500a1f067a9f` passed.** The tool trace shows `using-unity`, the
  installed Pipeline guide, WallRun script and prefab paths, and a `ready`
  Editor response. The isolated OpenCode session records `ollama/qwen3:latest`
  for both assistant turns. Trace: `/tmp/moduforge-unity-check-e5y_sn6u/trace.jsonl`.
- **Qwen3-Coder `3330baba421b` first attempt timed out.** OpenCode had a user
  message in the isolated session but emitted no assistant records or tool
  events in 240 seconds. This attempt stopped before skill execution.
  Trace: `/tmp/moduforge-unity-check-8fai7804/trace.jsonl`.
- **Direct Ollama diagnostic also timed out.** A one-word Qwen3-Coder
  request to loopback Ollama with a 4,096-token requested context returned zero
  response bytes in 55 seconds. Ollama's journal recorded a CUDA discovery
  watchdog timeout and long model-loading waits. The 65,536-token model load
  report showed a 6,144 MiB context allocation and five overflowing layers on
  the RTX 3090. These observations point to runner startup and memory
  pressure. They do not establish a hard out-of-memory failure.

- **Qwen3-Coder retry passed.** With file watching disabled for the isolated
  headless process, OpenCode loaded the skill and guide, returned both WallRun
  paths, and reached the ready Editor. The session records
  `ollama/qwen3-coder:latest`. The retry establishes workflow compatibility
  after startup, with the cause of the variable startup time still open.
  Trace: `/tmp/moduforge-unity-check-4l0jnhw7/trace.jsonl`.

Before relying on Qwen3-Coder for unattended runs, verify a cold Ollama start
with a smaller context and record model-load time, offloaded layers, and
available VRAM. OpenCode's loopback endpoint uses the OpenAI-compatible API.
Ollama documents changing its context through a separate model definition with
`PARAMETER num_ctx`. Once the runtime responds, rerun the same OpenCode trace
check to verify tool calls. [Ollama context configuration](https://docs.ollama.com/api/openai-compatibility#setting-the-local-context-size)

## Typed Unity Editor operations

The `unity-assembly` agent receives the native tool schemas from the filtered
Unity MCP server. The harness provides reusable operations. The model finds
assets and selects the tools and their arguments. Direct shell execution and
source-writing tools are outside this agent's permission set.

In TubbyNinja, the typed tools let Qwen recover from invalid asset and scene
paths and complete a prefab placement and save. The earlier shell-only agent
stopped at a rejected command chain. The [paired feasibility comparison](BENCHMARKS.md#unity-prefab-placement-with-shell-versus-typed-tools)
records both outcomes, timings, token counts, and limitations.
