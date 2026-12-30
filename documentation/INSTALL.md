# Install ModuForge

This guide assumes a Linux workstation with OpenCode already installed.
The tested baseline is OpenCode **2.0.24**, Unity Editor **6000.6.3f1**, and
Unity CLI and Pipeline **1.0.1**. Use the Unity version required by your own
project and check the available CLI commands when using a different version.

## Requirements

| Dependency | Purpose |
| --- | --- |
| [OpenCode V2](https://opencode.ai/docs/cli/) | Runs the ModuForge agents and connects to local Unity MCP. |
| [Ollama](https://docs.ollama.com/linux) | Serves local models on loopback. |
| [Qwen3](https://ollama.com/library/qwen3) | Required for discovery, orchestration, and Editor assembly. |
| [Qwen3-Coder](https://ollama.com/library/qwen3-coder) | Required for the programming specialist. The current installation still needs end-to-end generation and reliable cold-start verification. |
| Unity Editor with a working license, Unity CLI, and `com.unity.pipeline` | The CLI's `unity mcp` process exposes typed operations from the open Editor. |
| Git, Bash, tar, Python 3, and ripgrep | Installation and local compatibility and discovery checks. |
| Pillow, NumPy, jsonschema (Python packages) | Required for M8.2 local reference-image interpretation, image crops, pixel-region refinement and specification validation. Earlier Unity routes can run without them. |

The research reference GPU is an RTX 3090 with 24 GB VRAM. Model size,
context, and available memory affect startup time. Record the actual model
digests and hardware for comparisons. [Qwen3-VL](https://ollama.com/library/qwen3-vl)
is required for local visual review and reference-image interpretation. The
tested visual model is `qwen3-vl:8b-instruct-q4_K_M`.

## 1. Start Ollama and pull the models

For a terminal-managed Ollama server, run the following in a dedicated
terminal. If Ollama already runs as a service, configure these environment
variables on that service and restart it using the [Ollama service setup
instructions](https://docs.ollama.com/faq#how-do-i-configure-ollama-server).
Use one server instance for the harness.

```sh
OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=5m ollama serve
```

In another terminal:

```sh
ollama pull qwen3:latest
ollama pull qwen3-coder:latest  # For the programming specialist
ollama pull qwen3-vl:8b-instruct-q4_K_M  # For visual review and reference images
ollama list
```

The harness uses `http://127.0.0.1:11434/v1`. The one-model server limit
prevents simultaneous model residency within that server. An idle model can
stay warm for five minutes and may be evicted earlier when another model is
requested. Use `ollama ps` to observe residency.

For reference-image interpretation, install Pillow, NumPy and jsonschema
into the Python 3 environment used by ModuForge tools (for example, with
`python3 -m pip install Pillow numpy jsonschema` in an activated virtual
environment). The earlier Unity routes remain available without these
image-processing dependencies.

## 2. Install the OpenCode configuration

The repository contains `opencode.json`, the agent definitions, and the
ModuForge discovery and compatibility tools. The Unity skills are installed
separately from a pinned Unity repository revision. They are excluded from
ModuForge Git.

Use a separate XDG configuration directory to preserve an existing OpenCode
configuration. Run the remaining OpenCode commands in a terminal with this
environment:

```sh
export XDG_CONFIG_HOME="$HOME/.config/moduforge"
export MODUFORGE_DIR="$XDG_CONFIG_HOME/opencode"
mkdir -p "$XDG_CONFIG_HOME"
git clone https://github.com/pfirmino/ModuForge.git "$MODUFORGE_DIR"
export PATH="$MODUFORGE_DIR/tools:$PATH"

opencode --version
opencode debug paths
```

The config path printed by OpenCode should be `$MODUFORGE_DIR`. If you
already cloned ModuForge to that location, reuse the existing checkout.
Use `--standalone` for the commands below so they start a private OpenCode
server with the selected configuration.

## 3. Install the pinned Unity skills

```sh
unity_skill_revision=fa46de8591a2e9be4be75de54fb1fe7ca0e8f802
unity_skill_checkout=$(mktemp -d)

git clone https://github.com/Unity-Technologies/unity-agent-plugin.git \
  "$unity_skill_checkout"
git -C "$unity_skill_checkout" archive "$unity_skill_revision" skills/using-unity \
  | tar -x -C "$MODUFORGE_DIR"
git -C "$unity_skill_checkout" show "$unity_skill_revision:LICENSE.md" \
  > "$MODUFORGE_DIR/skills/using-unity/LICENSE.md"

"$MODUFORGE_DIR/tools/unity-skill-check"
```

This loads the upstream `using-unity` entry and its references through
OpenCode's local skill directory. Keep the upstream license with the skill
files. The Unity skill is covered by the [Unity Companion License](https://github.com/Unity-Technologies/unity-agent-plugin/blob/fa46de8591a2e9be4be75de54fb1fe7ca0e8f802/LICENSE.md).

## 4. Connect a Unity project

Install the [Unity CLI](https://github.com/Unity-Technologies/unity-agent-plugin/tree/fa46de8591a2e9be4be75de54fb1fe7ca0e8f802/skills/using-unity/references/unity-cli)
and confirm `unity` is on your PATH. From your Unity project root, check for
`Assets/`, `Packages/`, and `ProjectSettings/`. If the project does not yet
have `com.unity.pipeline` in `Packages/manifest.json`, install it from that
root:

```sh
unity --version
unity pipeline install --help
unity pipeline install --project-path "$PWD"
```

Open that project in Unity and let the package load. If the Editor was
already open during installation, refresh or reopen the project. Then check
connectivity with a read-only command:

```sh
unity command editor status --project-path "$PWD" --format json
```

The result should identify your project path and show `"status":"ready"`.
If the command cannot reach the Editor, check whether the package has
finished loading or the Editor is in Safe Mode. `unity pipeline editors`
lists open projects and their Pipeline status.

## 5. Run a read-only smoke test

To score a saved scene or prefab independently of the model, run
`unity-verify /path/to/expectations.json --project /path/to/UnityProject`.
The verifier inspects the saved asset in an isolated Unity preview, and
checks the live scene or prefab stage for unsaved changes. Exit codes are
`0` for a pass, `1` for a mismatch, and `2` for unavailable evidence.

The expectations file names an `asset` and an `objects` array. Each entry
uses a full hierarchy `path` and can check world or local position and rotation,
local scale, prefab source, and component count, script path, or named
serialized references. An optional `roots` array checks root names and
multiplicity. An optional `unchanged` mapping checks SHA-256 hashes of
protected assets. References specify their hierarchy path and optional Unity
type. The verifier also requires the reference to be unique within the
asset and point into the same scene or prefab preview.

Keep expectations and verification outside the model session. For example,
a saved placement can be checked with:

```json
{
  "asset": "Assets/Scenes/TestScene.unity",
  "objects": [
    {
      "path": "/PlayerCar",
      "prefab": "Assets/Prefabs/Car.prefab",
      "position": [2, 0, 3],
      "rotation": [0, 45, 0]
    }
  ]
}
```


Stay in the Unity project root. ModuForge's MCP server uses `.` to select
the Editor for that project.

```sh
opencode run --standalone --agent unity-assembly --model ollama/qwen3:latest \
  --format json 'List the open Unity scenes and report the active scene. Make no changes.'
```

Look for a completed `unity_editor_scene_list_open` tool event and check
that its output matches the open project. The model's summary alone does
not establish connectivity.

For prefab script attachment, keep the ModuForge `tools/` directory on
`PATH` as configured above. OpenCode starts `unity-prefab-mcp` from the
Unity project root and exposes its typed attachment operation to
`unity-assembly`. It attaches an existing compiled MonoBehaviour to a
regular prefab root, saves and verifies the asset, and leaves scenes alone.
The same server can add or reuse a root Rigidbody and wire it to a
serialized reference on an existing script. It verifies the saved
reference and refuses to overwrite a different existing reference.

For scene instances, the same executable exposes a separate MCP server.
It can create and save an additive scene from the empty or default Unity
template and add a scene-scoped primitive with explicit position and scale.
The default template includes a camera and directional light. The prefab
server has a separate operation to ensure one Rigidbody on a regular prefab
root before instantiation.
Its typed operations place a named prefab instance at a world position,
attach a compiled script and fill an empty GameObject reference, or
clone a renderer's existing material and change its color.
They take the full path of a loaded scene and exact hierarchy paths,
apply changes to scene instances, and save that scene. The material tool
assigns a new asset to a renderer slot within the specified owner hierarchy.
Prefab placement can check the new instance's renderer bounds against
an existing scene object before saving. Multiple renderers
in one call must share the original material in that slot.
For wiring, specify the field if the script has multiple serialized
GameObject fields. When exactly one exists, the tool can select it.
For a Rigidbody field, specify the Rigidbody reference type and the
hierarchy path of its owner in that scene.

- Use `unity-assembly` for existing prefab and scene operations, including
  component attachment and reference assignment.
- For direct requests, open OpenCode from the Unity project root and select
  `unity-orchestrator` with the local Qwen3 model. Submit the request as a
  normal message. The bundled OpenCode V2 plugin runs the guarded Unity router
  once per user message and stores its receipt under
  `${XDG_STATE_HOME:-$HOME/.local/state}/opencode/moduforge/`. Restart a
  running OpenCode server after updating the configuration. The same hook
  handles typed and voice-transcribed prompts. Questions can be answered
  without running a specialist. Write requests should state the intended
  scene, asset, or C# change explicitly.
- For a new game, start with the dimensions, camera or controller perspective,
  genre and core loop, and variants that affect implementation. The orchestrator
  asks only about missing decisions. If needed, use labels such as `Genre and
  core loop:` and `Variants:` in the same session. After the kickoff confirms
  scope, send the first concrete implementation task.
- The orchestrator's dispatcher
  starts a separate headless OpenCode session and waits for its report.
  The harness assigns Qwen3 to discovery and assembly and Qwen3-Coder
  to programming. The dispatch request accepts a specialist and brief.
  Each report includes the path to the specialist's local run trace.
- Use `unity-programmer` and `ollama/qwen3-coder:latest` for an explicitly
  requested C# change through the orchestrator. Its dispatcher stages
  source edits in a disposable Unity project and validates them with the
  Editor version listed in `ProjectSettings/ProjectVersion.txt`. Install
  that version in Unity Hub and ensure its license and project packages
  are available to a batch invocation.

Staged programming requires Bubblewrap (`bwrap`). The dispatcher runs
the programming session with the staging working directory and matching
`PWD`, and mounts the live project read-only for that session. OpenCode
can use inherited `PWD` as its workspace even when the subprocess working
directory differs.

The batch guard omits `-accept-apiupdate`. Unity declines the ScriptUpdater
prompt in batch mode, and the dispatcher rejects obsolete diagnostics in
changed C# files or compilation errors before publishing source to the live
project. Existing obsolete warnings in untouched files are outside this
gate. The guard returns the batch log path on failure. A direct
`unity-programmer` session bypasses the dispatcher and its staging guard.
Before publication the dispatcher snapshots the connected Editor's script
assemblies and enables the Unity Pipeline session's automatic ticking
with `editor set_auto_tick`. After publication it calls
`script recompile --focus false` and polls `script recompile_status`.
Pipeline can report compilation complete before the domain reload
finishes, so the dispatcher also verifies imported script assets and
fresh assembly IDs. The live receipt records both checks. An unverified
live import blocks dependent Editor assembly.
The router connection blocks further assembly dispatches after a failed
programming handoff until a programming call passes both checks.

For a new scene with prefab instances, new scripts, a material change,
and Inspector wiring, run `unity-workflow-run /path/to/brief.txt` from
the Unity project. The launcher preserves the original brief for the
workflow-only orchestrator. The dispatcher checks live compilation,
sequences the scene, placement, materials, and wiring phases, and
forwards published paths and verified tool receipts. It stops when
a required Editor operation has no verified receipt.

For an explicitly C#-only brief, run
`unity-workflow-run --programming /path/to/brief.txt` from the Unity
project. The orchestrator can dispatch only the programming specialist in
this mode. If it exits successfully without calling the router, the
launcher submits the original brief to that specialist once. A failed
router call is reported without replaying it. The launcher requires
published C# paths and successful batch and live compilation receipts.

If the live Editor already displays an API Updater prompt from earlier
edits, choose **No** to decline automatic rewrites, then address the
diagnostic in source. The guard prevents new prompts from rejected staged
edits and leaves existing live dialogs to the Editor operator.
- The live `tools/unity-skill-check --model ...` fixture targets TubbyNinja.
  For project discovery, run `unity-discover` from the intended Unity
  project with its Editor connected. `inspect-prefab` takes a quoted
  prefab path followed by the full names of any required component
  types. It reads the prefab, visible serialized object references,
  and a bounded set of saved Inspector values through Unity without
  loading a scene or saving assets.
  Compatibility applies to the supplied requirements. Render pipeline
  support and runtime behavior require separate evidence.

### Watch the M3 replay

For the reviewed TubbyNinja 2D recipe, use an unused disposable scene
path in a folder containing the matching `.m3.json` contract. An
assembly brief can request a blank playable scene, movement and jump,
a following camera, and an exit that registers completion. The local
orchestrator handles preflight, assembly, saved-state verification and
Play Mode from that one brief.

To watch the automated input, launch OpenCode with
`MODUFORGE_WATCH_PLAY_MODE=1`. The harness focuses Unity, pauses briefly
before sending input, holds the result briefly, and restores the previous
Editor state. The normal benchmark uses the same verification without
these viewing pauses.

### M5 scene prototyping requirements

For sound and animation operations, enable the built-in Unity modules
`com.unity.modules.audio` and `com.unity.modules.animation` through
Package Manager. Particle bursts and paired 2D grids use the corresponding modules inside
the single ModuForge package.

Use existing imported clips and existing Audio Mixer assets and groups
for soundtrack and mixing briefs. The routing workflow verifies the
exact group before adding or changing the scene source. A missing
group blocks the edit. A mixer can be prepared from Unity's Audio
Mixer creation menu if the project needs an initial group.

The local specialist entries are `unity-object-prototyping`,
`unity-sound-designer`, `unity-sound-mixer`, `unity-vfx-material`,
and `unity-animator`. The orchestrator also handles their supported
typed briefs directly. See the [agent guidance](../agents/unity-orchestrator.md)
and the M5 acceptance evidence.

For explicitly requested new projects, select a Universal Render Pipeline template (2D or 3D) in Unity Hub and verify the active pipeline asset. The single shared ModuForge package is located at `packages/com.moduforge.prototyping`; it may be added via Package Manager from its package.json. Existing projects retain their render pipeline unless migration is requested.

### Upgrading from separate ModuForge packages

Install the local manifest at `packages/com.moduforge.prototyping/package.json` (display name ModuForge, version 0.2.0). Remove the fourteen former ModuForge gameplay, UI and effects package entries together in the same Package Manager resolution operation; retain `com.moduforge.prototyping` and other project dependencies. Existing assembly names and asset GUIDs are preserved. Do not save scenes while their package dependencies are temporarily missing. Verify compilation and saved references after migration.

### URP validation

The shared package has verified representative 3D materials, pulse shaders,
particle effects and paired sprite/mesh grayboxes on URP 17.6.0 with Unity
6000.6.3f1. The dedicated URP 2D renderer was separately checked with a
saved sprite prefab. See the [URP acceptance evidence](BENCHMARKS.md#m5-urp-rendering-acceptance--2026-12-22).
Use the appropriate active URP renderer for your project. The framework
selects URP sprite and particle materials and verifies actual camera
rendering, while retaining support for the existing Built-in fixtures.

### Independent audio mixing

The ModuForge package includes `Runtime/Audio/ModuForgeMixer.mixer`
with Master, Music and SFX groups and independent exposed
`MusicVolume` and `SFXVolume` parameters. OpenCode discovers the mixer
along with the project's installed audio clips and routes the sources.
The normal workflow installs the shared package when necessary.
Use the existing audio mixer API to read and set the two exposed
decibel levels. Independent routing and actual listener attenuation
were validated in the [M5 benchmark](BENCHMARKS.md#m5-independent-audio-buses--acceptance).

## Optional Sculta tooling (M7)

Sculta is required for the M7 procedural geometry and refinement specialist.
Install the native executable separately from ModuForge. The tested release
is [Sculta v0.5.1](https://github.com/wrong-nebula/sculta/releases/tag/v0.5.1).
For Linux x86-64, download the corresponding official archive, verify its
published SHA-256 digest, and install both executables in a directory on PATH.

```sh
(
set -eu
sculta_dir="$(mktemp -d)"
curl -fL -o "$sculta_dir/sculta.tar.gz" \
  https://github.com/wrong-nebula/sculta/releases/download/v0.5.1/sculta-linux-x86_64-musl.tar.gz
printf '%s  %s\n' \
  '21dab1a66b001a521b266c1b82877d50501f5e684f0ff15185d5ae989104d10d' \
  "$sculta_dir/sculta.tar.gz" | sha256sum -c -
tar -xzf "$sculta_dir/sculta.tar.gz" -C "$sculta_dir"
mkdir -p "$HOME/.local/bin"
install -m 0755 "$sculta_dir/sculta" "$sculta_dir/sculta-mcp" "$HOME/.local/bin/"
)
export PATH="$HOME/.local/bin:$PATH"
sculta --version
sculta doctor --json
sculta spec
```

Choose the architecture-specific release archive and checksum on other
platforms. OpenCode can use the native CLI through the `unity-sculta`
specialist and `using-sculta` skill in a scoped workbench. Unity import and
orchestrator integration are planned M7 work. See [M7 Sculta integration](M7_SCULTA.md).
