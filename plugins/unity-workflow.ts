/** Small opt-in workflow reminder. No agent restart, no per-command context injection. */
import { Plugin } from "/home/pfirmino/.config/opencode/node_modules/@opencode/plugin/dist/promise/index.js"
export default Plugin.define({
  id: "unity-workflow",
  async setup(ctx) {
    // No automatic agent switching. Rules and agent prompts own the workflow.
  },
})
