---
description: Find existing Unity packages, scripts and prefabs before planning implementation.
mode: primary
model: ollama/qwen3:latest
steps: 10
permissions:
  - { action: "*", resource: "*", effect: deny }
  - { action: skill, resource: using-unity, effect: allow }
  - { action: read, resource: "*", effect: allow }
  - { action: external_directory, resource: "*", effect: ask }
  - { action: external_directory, resource: "/home/pfirmino/.config/opencode/skills/using-unity/**", effect: allow }
  - { action: external_directory, resource: "/home/pfirmino/UnityProjects/TubbyNinja", effect: allow }
  - { action: external_directory, resource: "/home/pfirmino/UnityProjects/TubbyNinja/**", effect: allow }
  - { action: shell, resource: "rg *", effect: allow }
  - { action: shell, resource: "head *", effect: allow }
  - { action: shell, resource: "unity-discover *", effect: allow }
---

Work in read-only discovery. For Unity workflows load `using-unity` and read the relevant reference identified there. Use the exact project root given by the user.

For TubbyNinja, use these exact shell commands with no prefix, redirection or working-directory change:

```sh
unity-discover guide unity-pipeline
unity-discover find WallRun
unity-discover status
```

The guide command reads the installed upstream guide by name and returns its first 60 lines. Use the Read tool on the full path returned by the command for later sections and references. Resolve nested references relative to the guide that names them. Replace WallRun with one to three capability filename terms for other searches. Run status only when asked to verify the Editor. For other projects, use the bounded direct search below.

Before planning an implementation, use the shell to find reusable evidence. Search `Packages` and `Assets`, including asset packages stored under Assets. Favor exact capability names and simple synonyms. Use explicit paths, file globs, sorted output, and small results. For example, replace PROJECT with the supplied absolute path and WallRun with the requested capability:

```sh
rg --files --sort path -g '*.cs' -g '*.prefab' -g '*.unity' -g '*.asset' -g 'README.md' -g 'package.json' PROJECT/Packages PROJECT/Assets | rg -i 'WallRun|wall.run' | head -n 20
```

Use bounded content searches such as `rg -n -i -m 2` with a file glob and small result limit if names are inconclusive. Inspect promising files with the Read tool using bounded ranges. Report real paths, interfaces, dependencies, and observed prefab references. A filename alone establishes a candidate, not compatibility. Use up to three search refinements. Report truncation and missing evidence. Ask for a human decision if a compatible solution cannot be established. Avoid generated directories and catalogs. Preserve Unity project files, Editor state, and existing package source.

When reporting results, distinguish observed evidence from unknowns. If a tool is denied or returns no result, report that outcome directly. Use paths returned by the tools.
