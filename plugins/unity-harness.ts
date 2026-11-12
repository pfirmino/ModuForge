/**
 * Global Unity harness for OpenCode V2.
 * Install: ~/.config/opencode/plugins/unity-harness.ts
 * Requires OpenCode V2 plugin API (@opencode/plugin).
 *
 * Migrates the Claude SessionStart and UserPromptSubmit logic into
 * OpenCode's native prompt/context hooks. Does not execute shell hooks.
 */
import { Plugin } from "/home/pfirmino/.config/opencode/node_modules/@opencode/plugin/dist/promise/index.js"
import { existsSync, readFileSync, readdirSync } from "node:fs"
import { join, resolve } from "node:path"
import { execFileSync } from "node:child_process"

const MAX_TASKS = 8
const MAX_HINTS = 3
const MAX_SESSIONS = 128
const MAX_SESSION_STATE_CHARS = 1400
const SESSION_STATE_RELATIVE = ".artifacts/SESSION_STATE.md"
const THIRD_PARTY_PACKAGES_RELATIVE = ".artifacts/THIRD_PARTY_PACKAGES.md"

type Route = { text: string; hints: string[] }

function fileExists(root: string, relative: string): boolean {
  return existsSync(join(root, relative))
}

function isUnityProject(root: string): boolean {
  return (
    fileExists(root, "Assets") &&
    fileExists(root, "Packages/manifest.json") &&
    fileExists(root, "ProjectSettings/ProjectVersion.txt")
  )
}

function gitValue(root: string, args: string[]): string | undefined {
  try {
    return execFileSync("git", args, {
      cwd: root,
      encoding: "utf8",
      timeout: 1500,
      stdio: ["ignore", "pipe", "ignore"],
    }).trim() || undefined
  } catch {
    return undefined
  }
}

function openTasks(root: string): string[] {
  const directory = join(root, "docs/tasks")
  if (!existsSync(directory)) return []
  try {
    return readdirSync(directory, { withFileTypes: true })
      .filter((entry) => entry.isFile() && entry.name.endsWith(".md"))
      .sort((a, b) => a.name.localeCompare(b.name))
      .slice(0, 100)
      .flatMap((entry) => {
        const path = join(directory, entry.name)
        let content: string
        try {
          content = readFileSync(path, "utf8").slice(0, 16000)
        } catch {
          return []
        }
        const match = content.match(/^Status:\s*(Todo|In Progress|Blocked)\s*$/im)
        return match ? [`- docs/tasks/${entry.name} [${match[1]}]`] : []
      })
      .slice(0, MAX_TASKS)
  } catch {
    return []
  }
}

function projectSessionState(root: string): string | undefined {
  // Always resolve against the Unity project root, never the global
  // OpenCode configuration directory or the process working directory.
  const statePath = join(root, ".artifacts", "SESSION_STATE.md")
  try {
    if (!existsSync(statePath)) return undefined
    const content = readFileSync(statePath, "utf8").trim()
    return content ? content.slice(0, MAX_SESSION_STATE_CHARS) : undefined
  } catch {
    return undefined
  }
}

function thirdPartyPackages(root: string): string | undefined {
  // Always resolve against the Unity project root, never the global
  // OpenCode configuration directory or the process working directory.
  const packagesPath = join(root, ".artifacts", "THIRD_PARTY_PACKAGES.md")
  try {
    if (!existsSync(packagesPath)) return undefined
    const content = readFileSync(packagesPath, "utf8").trim()
    return content ? content.slice(0, 500) : undefined
  } catch {
    return undefined
  }
}

function bootstrap(root: string): string {
  const branch = gitValue(root, ["branch", "--show-current"])
  const head = gitValue(root, ["rev-parse", "--short", "HEAD"])
  const tasks = openTasks(root)
  const state = projectSessionState(root)
  const packages = thirdPartyPackages(root)
  const lines = [
    "## Unity Project Bootstrap",
    "- This is a Unity game project.",
    "- Read the applicable AGENTS.md instructions. Read OPENCODE.md only if it exists and is explicitly relevant.",
    "- Current repository code and Editor state are the source of truth.",
    "- Documentation is navigation, not proof that a gameplay system exists.",
    "- Never assume gameplay systems exist without inspecting code or the Editor.",
    "- Use BRIEF.md for project overview if it exists.",
    "- Use docs/ai/ARCHITECTURE_INDEX.md for the system map if it exists.",
    `- Session continuity is project-local: ${SESSION_STATE_RELATIVE} (resolved from this Unity project's root).`,
    `- Folders marked as third-party packages in local project: ${THIRD_PARTY_PACKAGES_RELATIVE} (resolved from this Unity project's root).`,
    "- Never use ~/.config/opencode/.artifacts/ or a global SESSION_STATE.md.",
    "- Do not create or update session state unless the user requests a handoff or the project workflow explicitly calls for it.",
    "- Do not read missing files or invent their contents.",
    "## Four-agent manual workflow",
    "- Select one primary agent manually: planning, implementation, art-pipeline, qa.",
    "- Planning MUST finish third-party package inventory and validate .artifacts/third-party-catalog/manifest.json and all 10-file chunks; review every chunk and validate reuse-review.json before milestone planning; Implementation builds and tunes; Art integrates supplied assets; QA independently verifies.",
    "- QA must not edit Unity project content, art, gameplay tuning or acceptance criteria. QA reports defects to the owning agent.",
    "- Load only relevant skills from the global skills directory, including installed Unity CLI skills.",
    "- No automatic phase changes, Python orchestration, or agent delegation.",
    "- OpenCode native auto-compaction is enabled; checkpoint verified work to project-local .artifacts/SESSION_STATE.md at phase boundaries or before manual /compact.",
    "- After compaction, read short state and active milestone; never reload all catalog chunks or mistake summary for test evidence.",
    "## Tool Execution Rules",
    "- Treat the injected Unity project bootstrap as authoritative session-start context.",
    "- Bootstrap content is a preview, not evidence of a complete package scan. For planning, read the entire project-local .artifacts/THIRD_PARTY_PACKAGES.md from disk and verify actual files.",
    "- Do not skip mandatory inventory or file validation because bootstrap context was injected.",
    "- Explicit user restrictions on tool usage override autonomous verification workflows.",
    "- If the user prohibits tool execution, answer exclusively from available context.",
    "",
    "## Git State",
    branch ? `- Branch: ${branch}` : "- Branch: unavailable",
    head ? `- HEAD: ${head}` : "- HEAD: unavailable",
  ]
  if (tasks.length) {
    lines.push("", "## Open Tasks", ...tasks)
    lines.push("- Do not claim or start a task automatically; wait for explicit user direction.")
  }
  if (state) {
    lines.push("", "## Project-local Session State", `- Source: ${SESSION_STATE_RELATIVE}`, "- Treat this as historical context; verify it against current code and Editor state.", "", state)
  }
  if (packages) {
    lines.push("", "## Project-local 3rd Party Packages", `- Source: ${THIRD_PARTY_PACKAGES_RELATIVE}`, "- This is a possibly truncated preview. Planning must reread the complete source file from the project root; never infer complete coverage from this snippet. Do not modify listed third-party sources without approval.", "", packages)
  }
  return lines.join("\n")
}

const matches = (text: string, pattern: RegExp): boolean => pattern.test(text)

function routePrompt(prompt: string, root: string): string[] {
  const hints: string[] = []
  const add = (hint: string) => { if (!hints.includes(hint)) hints.push(hint) }

  if (matches(prompt, /unity|c#|csharp|script|code|component|prefab|scene|scriptableobject|mono|monobehaviour|input|ui logic|gameplay|combat|inventory|quest|level|spawn|controller|manager|compile|error|exception|nullreference|skill|ability|item|character|脚本|代码|组件|预制体|场景|输入|界面逻辑|玩法|战斗|背包|任务|关卡|生成|控制器|管理器|编译|报错|异常|空引用|系统|技能|道具|角色/i)) {
    add("Unity implementation: load the implement-unity-feature skill and use the `implementation` primary agent when selected. Inspect existing code and Editor scene before modifying anything.")
    add("For scene changes, discover actual exposed unity-cli tool names; do not convert terminal command names into guessed tool names. Create/attach/configure objects through the Editor, save, then inspect the resulting state.")
    add("A feature is not complete merely because scripts were written. Verify compilation, component attachments, serialized references and relevant Edit/Play Mode behavior; report unverified checks explicitly.")
  }

  if (matches(prompt, /skill|ability|character skill|技能|角色技能/i)) {
    add(fileExists(root, "docs/systems/skill-system.md")
      ? "Skill-system task: consult docs/systems/skill-system.md, then verify claims against current code."
      : "Skill-related task: no skill-system card found; inspect the project and do not assume a system exists.")
  }

  if (matches(prompt, /plan|design|scope|should we|is it worth|worth it|requirement|feature request|mixed|unclear|break down|方案|计划|范围|要不要|是否值得|需求|功能需求|不明确|拆分|怎么做|必要性/i)) {
    add("Planning or unclear request: consider task-intake before implementation; clarify scope and acceptance criteria.")
  }

  if (matches(prompt, /task card|docs\/tasks|claim task|close task|next task|open task|todo|in progress|blocked|done|任务卡|领取任务|关闭任务|下一个任务|未完成任务|进行中|阻塞|已完成/i)) {
    add("Task-card workflow: inspect docs/templates/TASK_TEMPLATE.md and docs/tasks/*.md if present. Do not claim a task without explicit user direction.")
  }

  if (matches(prompt, /architecture|refactor|system boundary|data model|save data|economy|performance|extensible|scalable|long-term|abstraction|maintainability|架构|重构|系统边界|数据模型|存档|经济|性能|扩展性|长期维护|抽象|可维护|系统设计/i)) {
    add("Architecture implications: in `planning` consider architecture-reviewer before changing system boundaries or long-lived data contracts.")
  }

  if (matches(prompt, /temporary asset|placeholder|blockout|greybox|whitebox|mock visual|prototype visual|primitive blockout|basic color|temporary model|artist handoff|artist replacement|replacement anchor|placeholder prefab|placeholder material|placeholder icon|placeholder vfx|placeholder ui|临时资源|占位|白盒|灰盒|临时模型|基础颜色|美术交接|美术替换|替换锚点|占位预制体|占位材质|占位图标|占位特效|占位界面/i)) {
    add("Placeholder work: in `implementation` consider placeholder-assets and placeholder-asset-worker; use replaceable primitives, stable anchors and an artist handoff plan.")
  }

  if (matches(prompt, /check|test|validate|verify|verification|review|qa|risk|safe|problem|bug|regression|serialization|missing reference|prefab reference|scene reference|playmode|editmode|检查|测试|验证|评审|风险|安全|有没有问题|回归|序列化|引用丢失|预制体引用|场景引用/i)) {
    add("Verification task: in `qa` use scene-validator and unity-test-runner; unity-qa-checker is an optional focused reviewer. Check real Editor results, logs, references and relevant tests.")
  }

  if (matches(prompt, /import|fbx|texture|model|rig|animation|animator|material|shader|audio|sound|asset replacement|art integration|art pipeline/i)) {
    add("Art task: when `art-pipeline` is selected, load asset-integration, animation-integration, materials-rendering or audio-integration as needed. Integrate only supplied art and preserve gameplay roots.")
  }

  if (matches(prompt, /balance|difficulty|damage tuning|cooldown|jump height|movement speed|enemy health|playtest metrics/i)) {
    add("Gameplay balance: Planning defines targets; Implementation owns tuning edits; QA only measures and reports. Do not let QA modify tunables or acceptance thresholds.")
  }

  if (matches(prompt, /handoff|summary|summarize|continue later|session state|memory|document decision|adr|what changed|next step|stale|交接|总结|下次继续|会话状态|记忆|记录决策|决策记录|改了什么|下一步|过期信息/i)) {
    add(`Continuity task: consider handoff and project-memory-curator. Keep session notes in the current Unity project at ${SESSION_STATE_RELATIVE}, never in the global OpenCode config. Record only verified project facts and outstanding issues.`)
  }
  if (matches(prompt, /thirdy-party package|3rd party package|code library|reference class|third-party component|/i)) {
    add(`3rd Party Packages: consider package folders that cannot be modified unless explicitly asked. Never modify ${THIRD_PARTY_PACKAGES_RELATIVE} unless asked, never in the global OpenCode config.`)
  }
  return hints.slice(0, MAX_HINTS)
}

function getDirectory(ctx: { location: { directory: string } }): string {
  return resolve(ctx.location.directory)
}

export default Plugin.define({
  id: "unity-harness",
  async setup(ctx) {
    // The plugin instance is scoped to its loaded project/location.
    // Avoid injecting Unity instructions in unrelated projects.
    const root = getDirectory(ctx)
    
    if (!isUnityProject(root)) return

    // Keep the most recently admitted prompt per session. The prompt hook
    // runs once per admission; context runs for every agent continuation.
    const routes = new Map<string, Route>()
    const sessionBootstrap = new Map<string, string>()

    await ctx.session.hook("prompt", (event) => {
      const text = event.prompt.text ?? ""
      const hints = routePrompt(text, root)
      routes.delete(event.sessionID)
      routes.set(event.sessionID, { text, hints })
      // Keep bounded memory even for long-running OpenCode servers.
      while (routes.size > MAX_SESSIONS) {
        const oldest = routes.keys().next().value
        if (oldest === undefined) break
        routes.delete(oldest)
        sessionBootstrap.delete(oldest)
      }
      // Preserve the user's original prompt and attachments unchanged.
    })

    await ctx.session.hook("context", (event) => {
      // Cache bootstrap once per session, but supply it to every agent-loop
      // request: context transformations are not persisted into history.
      let base = sessionBootstrap.get(event.sessionID)
      if (!base) {
        base = bootstrap(root)
        sessionBootstrap.set(event.sessionID, base)
      }
      const hints = routes.get(event.sessionID)?.hints ?? []
      const content = [
        base,
        ...(hints.length ? ["", "## Task Hints (do not override selected agent or permissions)", ...hints.map((hint) => `- ${hint}`)] : []),
      ].join("\n")

      // Merge into an existing system block to avoid creating multiple system
      // messages, which can break some Ollama/OpenAI-compatible Qwen routes.
      const existing = event.system.find((part) => part.type === "text")
      if (existing && existing.type === "text") {
        existing.text += `\n\n${content}`
      } else {
        event.system.push({ type: "text", text: content })
      }
    })
  },
})
