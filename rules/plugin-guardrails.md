# Plugin and execution guardrails

`plugins/unity-harness.ts` uses the existing OpenCode V2 session prompt/context hooks for lightweight bootstrap and routing hints. These hints do not enforce permissions and must never override the selected primary agent or explicit user restrictions.

Actual guardrails are provided by the agent `permission` frontmatter, existing `opencode.json` permissions, the user's Bubblewrap sandbox, and manual approvals. QA's role restriction is mandatory even if a command technically permits a write. Do not add an unverified tool-execution hook to a working OpenCode V2 plugin.

The plugin must not start new sessions, auto-delegate, run builds, mutate project files, or mark milestones complete. When introducing new hooks, first test against the installed OpenCode V2 API and verify fail-safe behavior.
