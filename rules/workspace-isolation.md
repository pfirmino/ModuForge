# Workspace isolation — mandatory for all Unity agents

- The OpenCode session `directory` (confirmed by `unity_workspace`) is the only project root. It must itself contain `Assets/`, `Packages/manifest.json`, and `ProjectSettings/ProjectVersion.txt`.
- Start OpenCode in the project root: `cd /absolute/path/to/UnityProject && opencode`.
- Never derive the workspace from historical paths, HOME, Git's default directory, catalog paths, or global harness directory.
- Never run `cd ~/UnityProjects`, `cd /home/pfirmino/UnityProjects`, or other guessed paths. Run shell commands relative to the workspace.
- Treat `Permission denied: external_directory` as a permission-policy denial. Never suggest `chmod +x`, `sudo`, or widening external access.
- External directory permission stays denied, except the global harness at `~/.config/opencode/**` when necessary. Prefer read-only harness access via Bubblewrap.
- Stop on invalid workspace before model routing or delegation. Report `BLOCKED_INVALID_WORKSPACE` and the opened directory.
- Validate all milestone scene paths stay inside project root, including symlink resolution, before Unity CLI edits.
- Delegate with exact workspace and scene. Never claim completion without structural and behavioral evidence.
