#!/usr/bin/env python3
"""Bounded OpenCode iteration harness for an integrated, playable Unity prototype.

All Unity CLI command syntax is explicitly configured in tools/harness_config.json;
this script does not guess commands. A model-written "done" status is not enough:
required verification commands and a fresh task-status artifact must pass.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shlex
import subprocess
import sys
import time
import re
import hashlib

DIAGNOSTIC_PATTERNS = re.compile(
    r"\berror\b|exception|failed|failure|"
    r"not found|could not|cannot|missing|"
    r"timed out|timeout|compilation failed|"
    r"build failed|test run failed",
    re.IGNORECASE,
)

DEFAULT_REQUIRED_CHECKS = [
    "git_diff_check",
    "unity_tests",
    "scene_validation",
    "playmode_tests",
    "unity_build",
    "build_artifact_exists",
]


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load_config(path: pathlib.Path):
    cfg = json.loads(path.read_text())
    home_config = pathlib.Path.home() / ".config" / "opencode"
    cfg["home_config_resolved"] = str(home_config.resolve())

    root = pathlib.Path(cfg.get("project_root", ".")).expanduser()
    if not root.is_absolute():
        root = (path.parent.parent / root).resolve()
    cfg["project_root_resolved"] = str(root)
    return cfg


def normalize_command(command):
    if not command:
        return []
    return shlex.split(command) if isinstance(command, str) else list(command)



def run_command(command, cwd, timeout, log_path, env=None):
    if not command:
        return {
            "status": "not_configured", "exit_code": None,
            "command": [], "tail": "", "log": str(log_path),
        }

    command = normalize_command(command)
    start = time.monotonic()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"TIME: {now()}\nCOMMAND: {shlex.join(command)}\n"
        f"CWD: {cwd}\n\n"
    )

    print(f"\n[HARNESS] Running: {shlex.join(command)}", flush=True)
    print(f"[HARNESS] Log: {log_path}", flush=True)

    status, code = "failed", 1
    output_parts = []

    try:
        # Stream output line-by-line while retaining it for the harness.
        with log_path.open("w", encoding="utf-8") as log:
            log.write(header)
            log.flush()

            process = subprocess.Popen(
                command,
                cwd=cwd,
                text=True,
                encoding="utf-8",
                errors="replace",
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                bufsize=1,
            )

            try:
                # Read output as it becomes available, with a hard timeout.
                while True:
                    if time.monotonic() - start >= timeout:
                        process.kill()
                        remaining, _ = process.communicate()
                        if remaining:
                            output_parts.append(remaining)
                            print(remaining, end="", flush=True)
                            log.write(remaining)

                        output_parts.append(
                            f"\n[HARNESS] TIMEOUT after {timeout}s\n"
                        )
                        print(
                            f"\n[HARNESS] TIMEOUT after {timeout}s",
                            flush=True,
                        )
                        log.write(
                            f"\n[HARNESS] TIMEOUT after {timeout}s\n"
                        )
                        code, status = 124, "timeout"
                        break

                    # readline() can block if the child hasn't emitted a
                    # newline yet. See the note below for a robust timeout.
                    line = process.stdout.readline()

                    if line:
                        output_parts.append(line)
                        print(line, end="", flush=True)
                        log.write(line)
                        log.flush()
                    elif process.poll() is not None:
                        break

                if status != "timeout":
                    code = process.wait()
                    status = "passed" if code == 0 else "failed"

            finally:
                if process.stdout:
                    process.stdout.close()
                if process.poll() is None:
                    process.kill()
                    process.wait()

            elapsed = round(time.monotonic() - start, 2)
            log.write(
                f"\nEXIT: {code}\nSTATUS: {status}\n"
                f"DURATION: {elapsed}s\n"
            )

    except FileNotFoundError as exc:
        message = f"[HARNESS] Command not found: {exc}\n"
        print(message, end="", flush=True)
        output_parts.append(message)
        code, status = 127, "command_not_found"

    except OSError as exc:
        message = f"[HARNESS] Execution error: {exc}\n"
        print(message, end="", flush=True)
        output_parts.append(message)
        code, status = 1, "failed"

    output = "".join(output_parts)
    elapsed = round(time.monotonic() - start, 2)

    print(
        f"[HARNESS] Finished: {status} (exit={code}, {elapsed}s)\n",
        flush=True,
    )

    return {
        "status": status,
        "exit_code": code,
        "command": command,
        "duration_seconds": elapsed,
        "log": str(log_path),
        "tail": output[-3000:],
    }


def resolve_path(value, root):
    path = pathlib.Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


def task_status_is_fresh_done(status_path, previous_mtime_ns):
    """Accept only a fresh JSON status file with an exact top-level done status."""
    try:
        stat = status_path.stat()
        if stat.st_mtime_ns <= previous_mtime_ns:
            return False, "task-status.json was not updated during this iteration"
        payload = json.loads(status_path.read_text(errors="replace"))
        if not isinstance(payload, dict) or payload.get("status") != "done":
            return False, "task-status.json top-level status is not exactly 'done'"
        return True, "fresh task-status.json reports done"
    except FileNotFoundError:
        return False, "artifacts/task-status.json is missing"
    except (OSError, json.JSONDecodeError) as exc:
        return False, f"could not validate task-status.json: {exc}"


def configured_checks(cfg, root, run_dir, iteration, timeout):
    checks = {}
    if cfg.get("run_static_checks", True):
        checks["git_diff_check"] = run_command(
            ["git", "diff", "--check"], root, 120,
            run_dir / f"diff-check-{iteration:02d}.log",
        )

    # `unity_test_command` remains the backward-compatible EditMode/general test key.
    editmode_cmd = cfg.get("unity_editmode_test_command") or cfg.get("unity_test_command")
    if editmode_cmd:
        checks["unity_tests"] = run_command(
            editmode_cmd, root, timeout,
            run_dir / f"unity-tests-{iteration:02d}.log",
        )
    else:
        checks["unity_tests"] = {
            "status": "not_configured", "exit_code": None,
            "command": [], "tail": "No unity_test_command or unity_editmode_test_command configured.",
        }

    optional_commands = [
        ("scene_validation", "scene_validation_command"),
        ("playmode_tests", "unity_playmode_test_command"),
        ("unity_build", "unity_build_command"),
    ]
    for check_name, config_key in optional_commands:
        command = cfg.get(config_key)
        if command:
            checks[check_name] = run_command(
                command, root, timeout,
                run_dir / f"{check_name.replace('_', '-')}-{iteration:02d}.log",
            )
        else:
            checks[check_name] = {
                "status": "not_configured", "exit_code": None,
                "command": [], "tail": f"Set {config_key} after verifying the installed Unity CLI syntax.",
            }

    artifact = cfg.get("build_artifact")
    if artifact:
        artifact_path = resolve_path(artifact, root)
        exists = artifact_path.exists()
        build_passed = checks["unity_build"].get("status") == "passed"
        checks["build_artifact_exists"] = {
            "status": "passed" if exists and build_passed else "failed",
            "exit_code": 0 if exists and build_passed else 1,
            "path": str(artifact_path),
            "exists": exists,
            "tail": "Build artifact exists and build command passed." if exists and build_passed
                    else f"Expected build artifact missing or build did not pass: {artifact_path}",
        }
    else:
        checks["build_artifact_exists"] = {
            "status": "not_configured", "exit_code": None,
            "command": [], "tail": "Set build_artifact to the expected output path.",
        }
    return checks

def bounded_int(config, key, default, minimum, maximum):
    """Read an integer setting and enforce hard limits."""
    value = config.get(key, default)

    # Reject booleans: bool is a subclass of int in Python.
    if type(value) is not int:
        raise ValueError(f"{key} must be an integer, got {value!r}")

    if value < minimum:
        raise ValueError(f"{key} must be at least {minimum}, got {value}")

    return min(value, maximum)


def diagnostic_signature(result):
    """Extract stable diagnostic evidence without replacing the full log."""
    if not isinstance(result, dict):
        return ""

    source = str(result.get("tail", ""))

    # Prefer meaningful errors over incidental output.
    patterns = re.compile(
        r"\b(error|exception|failed|failure|fatal|"
        r"CS\d{4}|BUILD FAILED|test run failed)\b",
        re.IGNORECASE,
    )
    lines = [line.strip() for line in source.splitlines() if patterns.search(line)]

    # Fall back to the command's output if no diagnostic lines were found.
    if not lines:
        lines = [line.strip() for line in source.splitlines() if line.strip()]

    normalized = []
    for line in lines[-30:]:
        # Normalize timestamps and common source line/column numbers.
        line = re.sub(
            r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"
            r"(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b",
            "<TIMESTAMP>",
            line,
        )
        line = re.sub(r"\((\d+),(\d+)\)", "(LINE,COLUMN)", line)
        line = re.sub(r":\d+:\d+(?=[:)\]])", ":LINE:COLUMN", line)
        normalized.append(line)

    return "\n".join(normalized)


def make_failure_fingerprint(bad, checks, opencode_result, task_status_gate):
    """Return a stable fingerprint and the diagnostic evidence behind it."""
    failures = []

    for name in bad:
        if name == "opencode":
            result = opencode_result
        elif name == "fresh_task_status_done":
            result = task_status_gate
        else:
            result = checks.get(name, {})

        failures.append({
            "gate": name,
            "status": result.get("status", result.get("passed", "unknown")),
            "exit_code": result.get("exit_code"),
            "diagnostics": diagnostic_signature(result),
        })

    canonical = json.dumps(
        failures,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    return fingerprint, failures

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="tools/harness_config.json")
    ap.add_argument("--brief", help="Override brief file")
    ap.add_argument("--iterations", type=int, help="Override max iterations")
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate setup without invoking OpenCode",
    )
    args = ap.parse_args()

    # Hard limits are enforced in code, regardless of config values.
    HARD_MAX_ITERATIONS = 10
    HARD_MAX_TIMEOUT_SECONDS = 3600
    HARD_MAX_IDENTICAL_FAILURE_ATTEMPTS = 5

    config_path = pathlib.Path(args.config).expanduser().resolve()
    if not config_path.is_file():
        print(
            f"Missing config: {config_path}\n"
            "Copy tools/harness_config.example.json to "
            "tools/harness_config.json and edit it.",
            file=sys.stderr,
        )
        return 2

    try:
        cfg = load_config(config_path)

        if not isinstance(cfg, dict):
            raise ValueError("The configuration root must be a JSON object")

        configured_iterations = bounded_int(
            cfg, "max_iterations", 5, 1, HARD_MAX_ITERATIONS
        )
        timeout = bounded_int(
            cfg, "timeout_seconds", 1800, 1, HARD_MAX_TIMEOUT_SECONDS
        )
        max_identical_attempts = bounded_int(
            cfg,
            "max_identical_failure_attempts",
            3,
            1,
            HARD_MAX_IDENTICAL_FAILURE_ATTEMPTS,
        )

    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"Invalid or unreadable harness config: {exc}", file=sys.stderr)
        return 2

    # CLI overrides are subject to the same hard bounds.
    if args.iterations is not None:
        if args.iterations < 1:
            print("--iterations must be at least 1", file=sys.stderr)
            return 2
        max_iter = min(args.iterations, HARD_MAX_ITERATIONS)
    else:
        max_iter = configured_iterations

    root = pathlib.Path(cfg["project_root_resolved"])
    home_config = pathlib.Path(cfg["home_config_resolved"])

    if not root.is_dir():
        print(f"Project root does not exist: {root}", file=sys.stderr)
        return 2

    if not home_config.is_dir():
        print(f"OpenCode config directory does not exist: {home_config}", file=sys.stderr)
        return 2

    brief = resolve_path(args.brief or cfg.get("brief_file", "BRIEF.md"), root)
    if not brief.is_file():
        print(f"Missing brief: {brief}. Create BRIEF.md first.", file=sys.stderr)
        return 2

    opencode = normalize_command(cfg.get("opencode_command") or ["opencode", "run"])
    if not opencode:
        print("opencode_command is empty", file=sys.stderr)
        return 2

    prompt_dir = home_config / "tools" / "prompts"
    initial_path = prompt_dir / "initial.md"
    continuation_path = resolve_path(
        cfg.get("continue_prompt_file", "tools/prompts/continue.md"),
        home_config,
    )

    if not initial_path.is_file() or not continuation_path.is_file():
        print(
            f"Missing prompt template(s): {initial_path} / {continuation_path}",
            file=sys.stderr,
        )
        return 2

    require_playable = cfg.get("require_playable_prototype", True)
    required_checks = cfg.get(
        "required_checks",
        DEFAULT_REQUIRED_CHECKS
        if require_playable
        else ["git_diff_check", "unity_tests"],
    )

    if (
        not isinstance(required_checks, list)
        or not required_checks
        or any(not isinstance(name, str) for name in required_checks)
    ):
        print("required_checks must be a non-empty list of strings", file=sys.stderr)
        return 2

    if len(required_checks) != len(set(required_checks)):
        print("required_checks contains duplicate entries", file=sys.stderr)
        return 2

    known_checks = {
        "git_diff_check",
        "unity_tests",
        "scene_validation",
        "playmode_tests",
        "unity_build",
        "build_artifact_exists",
    }
    unknown = sorted(set(required_checks) - known_checks)
    if unknown:
        print(f"Unknown required_checks entries: {unknown}", file=sys.stderr)
        return 2

    def missing_required_configuration():
        missing = []

        if "scene_validation" in required_checks and not cfg.get(
            "scene_validation_command"
        ):
            missing.append("scene_validation_command")

        if "playmode_tests" in required_checks and not cfg.get(
            "unity_playmode_test_command"
        ):
            missing.append("unity_playmode_test_command")

        if "unity_tests" in required_checks and not (
            cfg.get("unity_editmode_test_command")
            or cfg.get("unity_test_command")
        ):
            missing.append("unity_test_command")

        if "unity_build" in required_checks and not cfg.get("unity_build_command"):
            missing.append("unity_build_command")

        if "build_artifact_exists" in required_checks and not cfg.get("build_artifact"):
            missing.append("build_artifact")

        return missing

    missing = missing_required_configuration()

    if args.dry_run:
        print(json.dumps({
            "project_root": str(root),
            "brief": str(brief),
            "opencode_command": opencode,
            "max_iterations": max_iter,
            "timeout_seconds": timeout,
            "max_identical_failure_attempts": max_identical_attempts,
            "hard_limits": {
                "max_iterations": HARD_MAX_ITERATIONS,
                "timeout_seconds": HARD_MAX_TIMEOUT_SECONDS,
                "max_identical_failure_attempts": HARD_MAX_IDENTICAL_FAILURE_ATTEMPTS,
            },
            "require_playable_prototype": require_playable,
            "required_checks": required_checks,
            "missing_required_configuration": missing,
            "initial_prompt_exists": initial_path.is_file(),
            "continuation_prompt_exists": continuation_path.is_file(),
        }, indent=2))
        return 2 if missing else 0

    # Do not start model iterations unless all mandatory gates can run.
    if missing:
        print(
            "Cannot enforce playable-prototype completion. Configure these "
            "verified settings in tools/harness_config.json:",
            file=sys.stderr,
        )
        for item in missing:
            print(f"  - {item}", file=sys.stderr)
        print(
            "Discover exact supported commands with the installed Unity CLI; "
            "do not guess command syntax.",
            file=sys.stderr,
        )
        return 2

    run_dir = root / "artifacts" / "runs"
    run_dir.mkdir(parents=True, exist_ok=True)

    initial = initial_path.read_text()
    continuation_text = continuation_path.read_text()

    state = {
        "started_at": now(),
        "brief": str(brief),
        "required_checks": required_checks,
        "limits": {
            "max_iterations": max_iter,
            "timeout_seconds": timeout,
            "max_identical_failure_attempts": max_identical_attempts,
        },
        "iterations": [],
        "status": "running",
    }

    state_path = root / "artifacts" / "harness-status.json"
    task_status_path = root / "artifacts" / "task-status.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)

    prompt = initial + f"\nBrief path: {brief}\n"

    previous_fingerprint = None
    consecutive_unchanged_attempts = 0

    for i in range(1, max_iter + 1):
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        log = run_dir / f"opencode-{i:02d}-{stamp}.log"

        try:
            previous_status_mtime = task_status_path.stat().st_mtime_ns
        except FileNotFoundError:
            previous_status_mtime = 0

        result = run_command(opencode + [prompt], root, timeout, log)

        record = {
            "iteration": i,
            "started_at": now(),
            "opencode": result,
            "checks": {},
        }
        state["iterations"].append(record)

        # Run independent checks even if OpenCode exits nonzero.
        checks = configured_checks(cfg, root, run_dir, i, timeout)
        record["checks"] = checks

        status_fresh_done, status_reason = task_status_is_fresh_done(
            task_status_path,
            previous_status_mtime,
        )
        task_status_gate = {
            "passed": status_fresh_done,
            "reason": status_reason,
        }
        record["task_status_gate"] = task_status_gate

        bad = [
            name
            for name in required_checks
            if checks.get(name, {}).get("status") != "passed"
        ]

        if result.get("status") != "passed":
            bad.insert(0, "opencode")

        if not status_fresh_done:
            bad.append("fresh_task_status_done")

        record["failed_gates"] = bad

        # All required independent checks and the fresh task-status gate must pass.
        if not bad:
            state["status"] = "done"
            record["failure_fingerprint"] = None
            record["consecutive_unchanged_attempts"] = 0
            state_path.write_text(json.dumps(state, indent=2))
            break

        fingerprint, failure_evidence = make_failure_fingerprint(
            bad,
            checks,
            result,
            task_status_gate,
        )

        if fingerprint == previous_fingerprint:
            consecutive_unchanged_attempts += 1
        else:
            consecutive_unchanged_attempts = 1

        previous_fingerprint = fingerprint

        record["failure_fingerprint"] = fingerprint
        record["consecutive_unchanged_attempts"] = consecutive_unchanged_attempts
        record["failure_evidence"] = failure_evidence

        # Persist evidence before deciding the next action.
        state["status"] = "continuing" if i < max_iter else "blocked"
        state_path.write_text(json.dumps(state, indent=2))

        if i >= max_iter:
            break

        evidence = {
            "iteration": i,
            "failed_gates": bad,
            "failure_fingerprint": fingerprint,
            "consecutive_unchanged_attempts": consecutive_unchanged_attempts,
            "max_identical_failure_attempts": max_identical_attempts,
            "failure_evidence": failure_evidence,
            "opencode": result,
            "checks": {
                key: checks.get(key)
                for key in bad
                if key in checks
            },
            "task_status_gate": task_status_gate,
        }

        if consecutive_unchanged_attempts >= max_identical_attempts:
            # Do not stop. Require a different diagnosis and repair strategy.
            prompt = (
                continuation_text
                + "\n\nDIAGNOSTIC ESCALATION: The same validation failure has persisted "
                  "across consecutive attempts. Do not repeat the previous repair "
                  "without new evidence.\n"
                  "Read the complete logs for the failed gates, inspect the actual "
                  "source files and project configuration, and identify the earliest "
                  "root-cause error. Compare the current diff and previous repair "
                  "attempts. Consider whether the problem is in production code, "
                  "tests, assembly definitions, scene/prefab wiring, Unity tooling, "
                  "or harness configuration. Make a materially different, evidence-based "
                  "repair, then rerun the failed gates and relevant regressions. "
                  "Do not weaken acceptance criteria or claim unrun checks passed.\n"
                + json.dumps(evidence, ensure_ascii=False)
                + "\nRequired checks: "
                + json.dumps(required_checks)
                + "\n"
            )
        else:
            prompt = (
                continuation_text
                + "\n\nThe prototype has NOT passed the harness acceptance gates. "
                  "Continue implementation and repair; do not stop at diagnosis. "
                  "Inspect the full logs, fix root causes (including scene assembly "
                  "and wiring, not only scripts), update the task-status artifact "
                  "with truthful evidence, and try again. Do not claim unrun checks "
                  "passed.\n"
                + json.dumps(evidence, ensure_ascii=False)
                + "\nRequired checks: "
                + json.dumps(required_checks)
                + "\n"
            )

    state["finished_at"] = now()

    if state["status"] != "done":
        state["status"] = "blocked"

    state_path.write_text(json.dumps(state, indent=2))

    print(json.dumps({
        "status": state["status"],
        "iterations": len(state["iterations"]),
        "required_checks": required_checks,
        "status_file": str(state_path),
    }, indent=2))

    return 0 if state["status"] == "done" else 1


if __name__ == "__main__":
    raise SystemExit(main())
