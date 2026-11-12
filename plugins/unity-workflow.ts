/** Opt-in orchestration guardrails; does NOT auto-run agents or spawn sessions. */
import { Plugin } from "/home/pfirmino/.config/opencode/node_modules/@opencode/plugin/dist/promise/index.js"
import { existsSync, readFileSync } from "node:fs"
import { join, resolve } from "node:path"

export default Plugin.define({
  id: "unity-workflow",
  async setup(ctx) {
    const root = resolve(ctx.location.directory)
    if (!existsSync(join(root, "Packages/manifest.json")) || !existsSync(join(root, "Assets"))) return
    await ctx.session.hook("context", (event) => {
      // This is a short, fail-closed reminder, not a session.idle auto-restart.
      let state = "none"
      try {
        const raw = readFileSync(join(root, ".artifacts/workflow/state.json"), "utf8")
        const parsed = JSON.parse(raw)
        state = JSON.stringify({ milestoneId: parsed.milestoneId, iteration: parsed.iteration, status: parsed.status }).slice(0, 300)
      } catch { /* no state yet */ }
      const note = `Unity workflow: orchestration is opt-in via @unity-orchestrator. Current checkpoint: ${state}. Never declare COMPLETE without independent QA, real Player build, and explicit user approval. See rules/workflow-automation.md.`
      const first = event.system.find((part) => part.type === "text")
      if (first && first.type === "text") first.text += `\n\n${note}`
      else event.system.push({ type: "text", text: note })
    })
  },
})
