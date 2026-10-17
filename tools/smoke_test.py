#!/usr/bin/env python3
"""Safe preflight checks: files, brief, Python syntax, OpenCode executable."""
import json, pathlib, shutil, subprocess, sys
root = pathlib.Path.cwd()
config = root / "tools" / "harness_config.json"
home_config = pathlib.Path.home() / ".config" / "opencode"
errors = []
for p in [home_config/"AGENTS.md", 
          home_config/"skills/unity-brief-planner/SKILL.md",
          home_config/"skills/unity-docs-research/SKILL.md",
          home_config/"skills/unity-implementation/SKILL.md",
          home_config/"skills/unity-test-build/SKILL.md",
          home_config/"skills/unity-final-review/SKILL.md",
          home_config/"tools/unity_harness.py"]: #Here is the project root folder.
    base = home_config if p.is_relative_to(home_config) else root
    print(("OK   " if p.is_file() else "MISS ") + str(p.relative_to(base)))
    if not p.is_file(): errors.append(f"Missing {p}")
try:
    compile((home_config/"tools/unity_harness.py").read_text(), str(home_config/"tools/unity_harness.py"), "exec")
    print("OK   harness Python syntax")
except Exception as e:
    errors.append(f"Python syntax: {e}")
    print("FAIL harness Python syntax:", e)
if config.exists():
    try:
        cfg=json.loads(config.read_text())
        print("OK   config JSON")
        cmd=cfg.get("opencode_command", ["opencode"])
        exe=cmd[0] if isinstance(cmd,list) and cmd else str(cmd).split()[0]
        print(("OK   " if shutil.which(exe) else "WARN ") + f"OpenCode executable lookup: {exe}")
    except Exception as e:
        errors.append(f"Config invalid: {e}")
        print("FAIL config JSON:", e)
else:
    print("WARN config missing; copy harness_config.example.json to harness_config.json")
if not (root/"BRIEF.md").exists():
    print("WARN BRIEF.md missing; add your starting brief before running the harness")
if errors:
    print("\\nPreflight failed:", *errors, sep="\\n- ")
    sys.exit(1)
print("\\nPreflight completed. WARN items need attention before running.")
