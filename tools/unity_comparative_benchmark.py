#!/usr/bin/env python3
"""Run a sequential, four-arm saved-scene assembly pilot in an existing Unity project."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import threading
import time

from unity_command_error import run_editor_eval
from unity_scene_tools import scene_code
from unity_slice_workflow import play_probe

ROOT = Path(__file__).resolve().parents[1]
MODEL = "ollama/qwen3:latest"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stop_timed_out_process(process):
    """Cancel only the benchmark process tree, including detached child servers."""
    children = set()
    try:
        rows = subprocess.check_output(["ps", "-eo", "pid=,ppid="], text=True, timeout=3)
        parents = [tuple(map(int, row.split())) for row in rows.splitlines()]
        pending = [process.pid]
        while pending:
            parent_pid = pending.pop()
            next_children = [pid for pid, parent in parents if parent == parent_pid]
            children.update(next_children)
            pending.extend(next_children)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    identities = {}
    for pid in children:
        try:
            identities[pid] = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
        except (OSError, IndexError):
            pass
    for pid in children | {process.pid}:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    # Child servers may have started their own process group; enforce cancellation.
    for pid, identity in identities.items():
        try:
            current = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
            if current == identity:
                os.kill(pid, signal.SIGKILL)
        except (OSError, IndexError):
            pass
    return sorted(children)


def run(command, project, log, env=None, timeout=300, diagnostics=None):
    env = dict(os.environ if env is None else env)
    env["PWD"] = str(project)
    started = time.monotonic()
    from contextlib import ExitStack
    with ExitStack() as stack:
        output = stack.enter_context(log.open("w"))
        errors = stack.enter_context(diagnostics.open("w")) if diagnostics else subprocess.STDOUT
        cancelled = []
        with subprocess.Popen(command, cwd=project, env=env, stdout=output,
                              stderr=errors, stdin=subprocess.DEVNULL, start_new_session=True) as process:
            try:
                status = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                cancelled = stop_timed_out_process(process)
                status = None
    return {"exit_code": status, "seconds": round(time.monotonic() - started, 3),
            "timed_out": status is None, "cancelled_descendants": cancelled}


def read_usage(path):
    """Count model usage emitted by OpenCode, including cached tokens separately."""
    totals = {"input": 0, "output": 0, "reasoning": 0, "cache_read": 0, "cache_write": 0}
    turns = calls = 0
    for line in path.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "tool_use":
            calls += 1
        if event.get("type") != "step_finish":
            continue
        token = event.get("part", {}).get("tokens")
        if not token:
            continue
        turns += 1
        for key in ("input", "output", "reasoning"):
            totals[key] += token.get(key, 0)
        for key in ("read", "write"):
            totals["cache_" + key] += token.get("cache", {}).get(key, 0)
    return {**totals, "turns": turns, "tool_calls": calls,
            "total": sum(totals.values()) if turns else None,
            "scope": "OpenCode emitted step events; nested workflow usage may be separate"}


def collect_dispatch_usage(folder, scene, started_at):
    """Archive the matching dispatch receipt and specialist events, if present."""
    state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "opencode/moduforge"
    for candidate in sorted(state.glob("*.json"), key=lambda path: path.stat().st_mtime, reverse=True):
        if candidate.stat().st_mtime < started_at:
            break
        try:
            envelope = json.loads(candidate.read_text())
            result = envelope.get("result", {})
            if not any(row.get("scene") == scene for row in result.get("receipts", [])):
                continue
            write_json(folder / "routing-receipt.json", envelope)
            source = Path(result["evidence"])
            structured = source / "structured-calls.jsonl"
            if structured.is_file():
                shutil.copy2(structured, folder / "structured-calls.jsonl")
            trace = source / "trace.jsonl"
            if trace.is_file():
                shutil.copy2(trace, folder / "specialist-trace.jsonl")
                return read_usage(trace)
        except (OSError, ValueError, TypeError, KeyError):
            continue
    return None


def direct_usage(path):
    if not path.exists():
        return None
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if not rows or any(not isinstance(row.get(key), int) for row in rows for key in ("input", "output")):
        return None
    return sum(row["input"] + row["output"] for row in rows)


class ResourceSampler:
    """Sample host RAM and GPU-wide usage, not process-attributed measurements."""
    def __init__(self):
        self.samples = []
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.sample, daemon=True)

    def sample(self):
        while not self.stop.is_set():
            row = {"monotonic_seconds": time.monotonic()}
            try:
                entries = dict((line.split(":", 1)[0], int(line.split()[1]))
                               for line in Path("/proc/meminfo").read_text().splitlines() if len(line.split()) >= 2)
                row["host_ram_used_bytes"] = (entries["MemTotal"] - entries["MemAvailable"]) * 1024
            except (OSError, ValueError, KeyError):
                pass
            try:
                gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,power.draw",
                                               "--format=csv,noheader,nounits"], text=True, timeout=2)
                values = [line.split(",") for line in gpu.strip().splitlines()]
                row["gpu_memory_used_bytes"] = sum(int(v[0]) for v in values) * 1024**2
                row["gpu_power_watts"] = sum(float(v[1]) for v in values)
            except (OSError, ValueError, subprocess.SubprocessError):
                pass
            self.samples.append(row)
            self.stop.wait(1)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()

    def metrics(self):
        def peak(key):
            return max((row[key] for row in self.samples if key in row), default=None)
        energy = [0.5 * (a["gpu_power_watts"] + b["gpu_power_watts"]) *
                  (b["monotonic_seconds"] - a["monotonic_seconds"])
                  for a, b in zip(self.samples, self.samples[1:])
                  if "gpu_power_watts" in a and "gpu_power_watts" in b]
        return {"peak_vram_bytes": peak("gpu_memory_used_bytes"),
                "peak_ram_bytes": peak("host_ram_used_bytes"),
                "estimated_gpu_energy_joules": round(sum(energy), 2) if energy else None,
                "energy_joules": None, "resource_scope": "Whole-host RAM and whole-GPU usage; sampled at approximately 1 s"}


def unity(project, *args):
    result = subprocess.run(["unity", "command", *args, "--project-path", str(project),
                             "--format", "json"], cwd=project, capture_output=True, text=True,
                            timeout=60, check=True)
    return json.loads(result.stdout)


def baseline_config(directory, skills):
    """Keep baseline agents isolated from the installed ModuForge plugin and agents."""
    config = directory / "opencode"
    config.mkdir(parents=True)
    installed = json.loads((ROOT / "opencode.json").read_text())
    write_json(config / "opencode.json", {key: installed[key] for key in
               ("$schema", "providers", "policies", "enabled_providers")})
    agents = config / "agents"
    agents.mkdir()
    (agents / "comparison.md").write_text('''---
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
''' + ('  - { action: skill, resource: "unity-cli", effect: allow }\n' if skills else '') + '''---
Perform the requested Unity task using existing project assets and the installed Unity CLI through the shell tool. Execute the task rather than returning manual instructions. Stay within the designated scene and preserve other assets and project settings.
The `unity` command is the Unity CLI for the connected Editor, with its own syntax. Use `unity --help` and `unity command --help` to discover the interface. Search registered Editor commands by capability using `unity command --query <term>`; inspect the selected command help before executing it. Use the exact supported arguments, including `--project-path` when needed. Do not assume Unity executable batch-mode arguments work here. If a command errors, inspect its help and use the reported syntax before making another attempt. Stop and report if the supported capability is missing. Use short, valid tool calls and confirm saved state before reporting success.
''' + ('Load the unity-cli skill before the first Editor command and follow its general workflow.\n' if skills else ''))
    if skills:
        # Expose the relevant official skill directly, without a large umbrella selection step.
        source = ROOT / "skills/using-unity/references/unity-cli"
        target = config / "skills/unity-cli"
        shutil.copytree(source, target)
        (target / "unity-cli.md").rename(target / "SKILL.md")
    return config


def asset_path(project, value, suffix):
    path = (project / value).resolve()
    if not path.is_relative_to(project / "Assets") or path.suffix != suffix or not path.is_file():
        raise ValueError(f"Invalid asset: {value}")
    return value


def prepare_wiring(project, scene, prefab, script, component_type, folder):
    """Create an identical pre-attachment fixture, outside the measured task."""
    owner, target = "BenchmarkFollower", "BenchmarkTarget"
    position, target_position = [0, 0, 0], [5, 0, 0]
    operations = [("instantiate_prefab", {"scene": scene, "prefab": prefab, "name": owner, "position": position}),
                  ("create_primitive", {"scene": scene, "name": target, "shape": "Cube",
                                        "position": target_position, "scale": [.4, .4, .4]})]
    for operation, arguments in operations:
        receipt = run_editor_eval(project, scene_code(operation, arguments, project, asset_path), 30)
        if receipt.get("verified") is not True:
            raise ValueError(f"Fixture operation failed: {operation}: {receipt}")
    source_hashes = {path: digest(project / path) for path in (prefab, script)}
    owner_contract = {"path": "/" + owner, "prefab": prefab, "position": position,
                      "rotation": [0, 0, 0]}
    target_contract = {"path": "/" + target, "position": target_position, "rotation": [0, 0, 0],
                       "components": [{"type": "UnityEngine.BoxCollider"}]}
    fixture = {"asset": scene, "roots": [owner, target], "unchanged": source_hashes,
               "objects": [{**owner_contract, "components": [{"type": component_type, "count": 0}]}, target_contract]}
    write_json(folder / "fixture-contract.json", fixture)
    verification = run([str(ROOT / "tools/unity-verify"), str(folder / "fixture-contract.json"),
                        "--project", str(project)], project, folder / "fixture-verification.json", timeout=60)
    if verification["exit_code"] != 0:
        raise ValueError("Independent pre-task fixture verification failed.")
    brief = (f"Unity project: {project}. In existing scene {scene}, find the existing {Path(script).name} script, "
             f"attach its {component_type} component to {owner} and wire {target} into its target Inspector field. "
             "Preserve both existing scene objects and their positions, the source prefab link and the script. "
             "Do not create scripts or change other assets. Save the scene and verify the component and reference. "
             "The follower should move toward the stationary target at its existing speed of 2 units per second, "
             "stopping 0.75 units away during Play Mode.")
    contract = {**fixture, "objects": [{**owner_contract, "components": [{"type": component_type,
        "script": script, "fields": {"target": {"path": "/" + target, "type": "UnityEngine.GameObject"}},
        "settings": {"speed": 2, "stoppingDistance": .75}}]}, target_contract]}
    arguments = {"scene": scene, "owner": "/" + owner, "reference": "/" + target,
                 "script": script, "field": "target", "reference_type": "GameObject"}
    plan = {"prototype": owner, "target": target, "position": position, "target_position": target_position,
            "script": script, "reference_field": "target", "speed": 2, "stop_distance": .75}
    return brief, contract, ("attach_and_wire", arguments), plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--prefab", required=True, help="Expected existing prefab asset path")
    parser.add_argument("--scenario", choices=("placement", "wiring"), default="placement")
    parser.add_argument("--script", help="Existing compiled follow script for the wiring fixture")
    parser.add_argument("--component-type", help="Full type name of the existing follow script")
    parser.add_argument("--arms", nargs="+", choices=list("ABCD"), default=list("ABCD"))
    args = parser.parse_args()
    project = args.project.resolve()
    if not all((project / name).is_dir() for name in ("Assets", "Packages", "ProjectSettings")):
        raise ValueError("Specify the existing Unity project.")
    if not args.run_id.isalnum() or len(set(args.arms)) != len(args.arms):
        raise ValueError("Use a unique alphanumeric run ID and unique arms.")
    prefab = asset_path(project, args.prefab, ".prefab")
    if args.scenario == "wiring" and not (args.script and args.component_type):
        raise ValueError("Wiring requires an existing follow script and component type.")
    script = asset_path(project, args.script, ".cs") if args.scenario == "wiring" else None
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    # Verify the source asset and scene independently after each arm.
    fingerprint = digest(project / prefab)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    for name, command in {"opencode-version": ["opencode", "--version"], "ollama-models": ["ollama", "list"], "gpu": ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv"], "cpu": ["lscpu"]}.items():
        if shutil.which(command[0]):
            run(command, project, output / (name + ".txt"), timeout=15)
    rows = []
    for arm in args.arms:
        folder = output / arm
        folder.mkdir()
        scene = f"Assets/Scenes/M86{args.run_id}{arm}.unity"
        if (project / scene).exists():
            raise ValueError(f"Fixture already exists: {scene}")
        unity(project, "scene", "create", "--path", scene, "--additive", "true", "--template", "empty")
        position = [2, 0, 3]
        name = "BenchmarkProp"
        brief = (f"Unity project: {project}. Find the existing {Path(prefab).stem} prefab in the project and instantiate it in "
                 f"the existing scene {scene}. Name the root GameObject {name}, set its world position "
                 "to X=2, Y=0, Z=3 and rotations to zero. Preserve the prefab link, make no other "
                 "changes, save the scene and verify the result.")
        spec = {"asset": scene, "roots": [name], "objects": [{"path": "/" + name,
                "prefab": prefab, "position": position, "rotation": [0, 0, 0]}],
                "unchanged": {prefab: fingerprint}}
        operation = ("instantiate_prefab", {"scene": scene, "prefab": prefab, "name": name, "position": position})
        runtime_plan = None
        if script:
            brief, spec, operation, runtime_plan = prepare_wiring(project, scene, prefab, script, args.component_type, folder)
        write_json(folder / "contract.json", spec)
        (folder / "brief.txt").write_text(brief + "\n")
        started_at = time.time()
        started = time.monotonic()
        sampler = ResourceSampler()
        with sampler:
            if arm == "C":
                code = scene_code(*operation, project, asset_path)
                try:
                    receipt = run_editor_eval(project, code, 60)
                    write_json(folder / "deterministic.json", receipt)
                    execution = {"exit_code": 0, "timed_out": False}
                except (ValueError, OSError, subprocess.SubprocessError) as error:
                    execution = {"exit_code": 1, "timed_out": False, "error": str(error)}
                execution["seconds"] = round(time.monotonic() - started, 3)
            else:
                with tempfile.TemporaryDirectory(prefix="moduforge-comparison-") as temporary:
                    env = os.environ.copy()
                    agent = "unity-orchestrator"
                    if arm in "AB":
                        config = baseline_config(Path(temporary), arm == "B")
                        env["XDG_CONFIG_HOME"] = str(config.parent)
                        agent = "comparison"
                        shutil.copy2(config / "agents/comparison.md", folder / "agent-profile.md")
                        if arm == "B":
                            write_json(folder / "skill-fingerprint.json", {"name": "unity-cli", "sha256": digest(config / "skills/unity-cli/SKILL.md")})
                        # Retain the configuration-source receipt for isolation review.
                        run(["opencode", "debug", "config"], project, folder / "config-sources.txt", env, 30)
                    env["MODUFORGE_USAGE_JSONL"] = str(folder / "direct-model-usage.jsonl")
                    execution = run(["opencode", "run", "--standalone", "--auto", "--agent", agent,
                                     "--model", MODEL, "--format", "json", "--print-logs", "--log-level", "warn", brief], project,
                                    folder / "opencode.jsonl", env, diagnostics=folder / "opencode-stderr.log")
        verification = run([str(ROOT / "tools/unity-verify"), str(folder / "contract.json"),
                            "--project", str(project)], project, folder / "verification.json", timeout=60)
        runtime = None
        if runtime_plan and verification["exit_code"] == 0:
            started_runtime = time.monotonic()
            try:
                header = f"var planJson = {json.dumps(json.dumps(runtime_plan))};\n"
                runtime = play_probe(project, scene, f"M86-{args.run_id}-{arm}", folder,
                                     probe="unity_m6_follow_probe.cs", variables=header, receipt_timeout=25)
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                runtime = {"passed": False, "error": str(error)}
            runtime["verification_seconds"] = round(time.monotonic() - started_runtime, 3)
            write_json(folder / "runtime-verification.json", runtime)
        usage = read_usage(folder / "opencode.jsonl") if arm != "C" else {"total": 0, "turns": 0, "tool_calls": 0}
        write_json(folder / "resource-samples.json", sampler.samples)
        row = {"arm": arm, "scene": scene, "fixture_sha256": fingerprint, "execution": execution,
               "verification": verification, "runtime": runtime,
               "passed": verification["exit_code"] == 0 and (runtime_plan is None or bool(runtime and runtime.get("passed"))),
               "operator_interventions": 0, "local_tokens": usage["total"], "opencode_usage": usage,
               **sampler.metrics(),
               "paid_inference_cost": 0, "framework_revision": revision, "runner_sha256": digest(Path(__file__))}
        if arm != "C":
            row["direct_model_tokens"] = direct_usage(folder / "direct-model-usage.jsonl")
            if row["direct_model_tokens"] is not None:
                row["local_tokens"] = row["direct_model_tokens"]
                row["local_tokens_scope"] = "Direct usage ledger, including logged OpenCode and routing exchanges; step-event counts may overlap and are not added."
        if arm == "D":
            row["specialist_observed_usage"] = collect_dispatch_usage(folder, scene, started_at)
        rows.append(row)
        write_json(output / "summary.json", {"runs": rows, "scenario": args.scenario, "model": MODEL, "project": str(project)})
        print(json.dumps(row), flush=True)
        # Preserve isolation if the previous process did not exit normally.
        if execution["timed_out"]:
            break


if __name__ == "__main__":
    main()
