/** Workspace authority for Unity harness. Trust only the opened OpenCode directory. */
import { tool } from '@opencode-ai/plugin'
import { existsSync, realpathSync } from 'node:fs'
import { resolve, join, relative, isAbsolute } from 'node:path'

const markers = ['Assets', 'Packages/manifest.json', 'ProjectSettings/ProjectVersion.txt']

function isProject(root: string): boolean {
  return markers.every(x => existsSync(join(root, x)))
}

function discover(start: string): string | null {
  const dir = realpathSync(resolve(start))
  return isProject(dir) ? dir : null
}

export default {
  id: 'unity-workspace-guard',
  setup: async ({ directory }: { directory: string }) => {
    // Capture the active workspace at plugin initialization, never HOME or a cached path.
    const opened =
      typeof directory === "string" && directory.length > 0
        ? resolve(directory)
        : null
    return {
      tool: {
        unity_workspace: tool({
          description: 'Validate the opened Unity workspace before project operations. Never grants access to another directory.',
          args: {},
          async execute() {
            let root: string | null = null
            try { root = discover(opened) } catch { /* fail closed */ }
            if (!root) {
              return JSON.stringify({
                status: 'BLOCKED', code: 'INVALID_WORKSPACE', openedWorkspace: opened,
                reason: 'OpenCode must be opened at the Unity project root with Assets, Packages/manifest.json and ProjectSettings/ProjectVersion.txt. Do not change directories to find another project.'
              })
            }
            return JSON.stringify({
              status: 'READY', workspace: root,
              sceneSelection: 'Read target scene from active milestone; never infer from another project',
              commandRule: 'Run Unity project operations inside the validated workspace. Do not cd to a historical project path.'
            })
          }
        })
      }
    }
  }
}
