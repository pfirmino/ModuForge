/** Workspace authority for Unity harness. Only the OpenCode session workspace is trusted. */
import { tool } from '@opencode-ai/plugin'
import { existsSync, realpathSync, readFileSync } from 'node:fs'
import { resolve, join, relative, isAbsolute } from 'node:path'

const markers = ['Assets', 'Packages/manifest.json', 'ProjectSettings/ProjectVersion.txt']
function isProject(root: string): boolean { return markers.every(x => existsSync(join(root, x))) }
function inside(root: string, target: string): boolean {
  const rel = relative(root, target)
  return rel === '' || (rel !== '..' && !rel.startsWith('../') && !isAbsolute(rel))
}
function discover(start: string): string | null {
  // Never search ancestors: the explicitly opened workspace must itself be the project.
  const dir = realpathSync(resolve(start))
  return isProject(dir) ? dir : null
}
export default async function UnityWorkspaceGuard({ directory, worktree }: { directory: string, worktree?: string }) {
  // `directory` is the OpenCode workspace. Do NOT use process.cwd(), HOME, or historical project paths.
  const opened = resolve(directory)
  return {
    tool: {
      unity_workspace: tool({
        description: 'MANDATORY first tool before Unity work. Returns the authoritative current OpenCode workspace and whether it is a valid Unity project. No external-directory probing.',
        args: {},
        async execute() {
          let root: string | null = null
          try { root = discover(opened) } catch { /* fail closed */ }
          if (!root) return JSON.stringify({ status: 'BLOCKED', code: 'INVALID_WORKSPACE', openedWorkspace: opened, reason: 'OpenCode must be started from the Unity project root containing Assets, Packages/manifest.json and ProjectSettings/ProjectVersion.txt. Do not cd to another path; stop and ask user to reopen OpenCode from the correct project.' })
          return JSON.stringify({ status: 'READY', workspace: root, sceneSelection: 'Read target scene from active milestone; never infer from a previous project', allowedRoots: [root, '~/.config/opencode (harness only)'], commandRule: 'All shell commands run from workspace; do not cd or use absolute paths outside workspace; global harness is read-only unless user explicitly authorizes edits.' })
        }
      })
    }
  }
}
