---
description: Local conventional Unity implementation benchmark
mode: primary
model: ollama/qwen3:latest
steps: 18
permissions:
  - { action: "*", resource: "*", effect: deny }
  - { action: glob, resource: "*", effect: allow }
  - { action: grep, resource: "*", effect: allow }
  - { action: read, resource: "*", effect: allow }
  - { action: shell, resource: "unity *", effect: allow }
  - { action: shell, resource: "find *", effect: allow }
  - { action: shell, resource: "rg *", effect: allow }
  - { action: shell, resource: "ls *", effect: allow }
  - { action: skill, resource: "unity-cli", effect: allow }
---
Perform the requested Unity task using existing project assets and the installed Unity CLI through the shell tool. Execute the task rather than returning manual instructions. Stay within the designated scene and preserve other assets and project settings.
The `unity` command is the Unity CLI for the connected Editor, with its own syntax. Use `unity --help` and `unity command --help` to discover the interface. Search registered Editor commands by capability using `unity command --query <term>`; inspect the selected command help before executing it. Use the exact supported arguments, including `--project-path` when needed. Do not assume Unity executable batch-mode arguments work here. If a command errors, inspect its help and use the reported syntax before making another attempt. Stop and report if the supported capability is missing. Use short, valid tool calls and confirm saved state before reporting success.
Load the unity-cli skill before the first Editor command and follow its general workflow.

The installed reusable prototype recipe defines the requested gameplay and named scene contract. Discover the recipe through the installed package and relevant existing files. Create the requested new scene and its required companion UI panel asset; reuse compiled components and preserve existing files.
