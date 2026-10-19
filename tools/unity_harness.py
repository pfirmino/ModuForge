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
    """Run a command with streaming logs. On timeout, leave it alive and report its PID.

    This deliberately never kills a timed-out child. Unity Editor processes are
    never launched or terminated here; the command's PID and full invocation are
    recorded so the next repair iteration can diagnose the timeout.
    """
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
        f"CWD: {cwd}\nTIMEOUT_SECONDS: {timeout}\n\n"
    )
    print(f"\n[HARNESS] Running: {shlex.join(command)}", flush=True)
    print(f"[HARNESS] Log: {log_path}", flush=True)
    status, code = "failed", 1
    process = None
    output_tail = ""

    try:
        # Redirect directly to the log: no blocked readline() and no pipe that
        # can fill if a timed-out process is deliberately left running.
        with log_path.open("w", encoding="utf-8", errors="replace") as log:
            log.write(header)
            log.flush()
            process = subprocess.Popen(
                command,
                cwd=str(cwd),
                text=True,
                encoding="utf-8",
                errors="replace",
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
            )
            print(f"[HARNESS] PID: {process.pid}", flush=True)
            log.write(f"PROCESS_PID: {process.pid}\n")
            log.flush()
            while process.poll() is None:
                if time.monotonic() - start >= timeout:
                    status, code = "timeout", 124
                    message = (
                        f"\n[HARNESS] TIMEOUT after {timeout}s. Process was NOT terminated.\n"
                        f"TIMED_OUT_PID: {process.pid}\n"
                        f"TIMED_OUT_COMMAND: {shlex.join(command)}\n"
                        "The process may still be running; the next harness iteration will proceed.\n"
                    )
                    print(message, end="", flush=True)
                    log.write(message)
                    log.flush()
                    break
                time.sleep(0.25)
            else:
                code = process.returncode
                status = "passed" if code == 0 else "failed"
            if status != "timeout":
                # Read the tail from the log after the process has finished.
                log.flush()

    except FileNotFoundError as exc:
        message = f"[HARNESS] Command not found: {exc}\n"
        print(message, end="", flush=True)
        status, code, output_tail = "command_not_found", 127, message
    except OSError as exc:
        message = f"[HARNESS] Execution error: {exc}\n"
        print(message, end="", flush=True)
        status, code, output_tail = "failed", 1, message

    elapsed = round(time.monotonic() - start, 2)
    try:
        # Read the final log tail; if the child is still alive it will continue
        # appending through its inherited descriptor after this read.
        with log_path.open("r", encoding="utf-8", errors="replace") as log:
            content = log.read()
        output_tail = content[-12000:]
        with log_path.open("a", encoding="utf-8", errors="replace") as log:
            log.write(f"\nEXIT: {code}\nSTATUS: {status}\nDURATION: {elapsed}s\n")
            if status == "timeout" and process is not None:
                log.write(f"PROCESS_LEFT_RUNNING: true\nPROCESS_PID: {process.pid}\n")
    except OSError as exc:
        output_tail += f"\n[HARNESS] Could not finalize/read log: {exc}\n"

    print(f"[HARNESS] Finished: {status} (exit={code}, {elapsed}s)\n", flush=True)
    return {
        "status": status,
        "exit_code": code,
        "command": command,
        "pid": process.pid if process is not None else None,
        "process_left_running": status == "timeout" and process is not None and process.poll() is None,
        "duration_seconds": elapsed,
        "log": str(log_path),
        "tail": output_tail[-12000:],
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



def process_has_project_editor(root):
    """Read-only fallback: detect an Editor command line mentioning this project."""
    try:
        result = subprocess.run(
            ["ps", "-eo", "pid=,args="], cwd=str(root), text=True,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"open": False, "pid": None, "command": None, "detection": "ps_unavailable"}
    root_text = str(root.resolve())
    for line in result.stdout.splitlines():
        if root_text not in line:
            continue
        low = line.lower()
        if "unity hub" in low or "unityhub" in low or "unitylicensingclient" in low or "unitycode" in low:
            continue
        if ("/editor/unity" in low or "unity -projectpath" in low or "unity -projectpath=" in low
                or "unity -projectPath".lower() in low):
            parts = line.strip().split(maxsplit=1)
            return {"open": True, "pid": parts[0] if parts else None,
                    "command": parts[1] if len(parts) > 1 else line,
                    "detection": "process_command_line"}
    return {"open": False, "pid": None, "command": None, "detection": "process_command_line"}


def detect_unity_editor(root, cfg, run_dir, iteration, timeout):
    """Detect live Pipeline availability separately from Editor process presence."""
    probe = cfg.get("unity_live_probe_command") or ["unity", "pipeline", "list"]
    probe_result = run_command(
        probe, root, min(int(cfg.get("unity_probe_timeout_seconds", 15)), timeout),
        run_dir / f"unity-live-probe-{iteration:02d}.log",
    )
    process_info = process_has_project_editor(root)
    if probe_result.get("status") == "passed":
        state = "connected"
    elif process_info.get("open"):
        state = "open_unreachable"
    else:
        state = "closed"
    return {
        "state": state,
        "probe": probe_result,
        "process": process_info,
        "message": {
            "connected": "Unity Editor live Pipeline connection is available.",
            "open_unreachable": "Unity Editor is open for this project, but the live Pipeline probe failed. Batch-mode Unity operations are suppressed to avoid competing with the open Editor.",
            "closed": "No matching Unity Editor process was detected; batch-mode commands may be used.",
        }[state],
    }


def live_build_expression(root, cfg):
    """Build from the live Editor using BuildPipeline.BuildPlayer via `unity command eval`."""
    artifact = str(resolve_path(cfg.get("build_artifact", "Build/ShadowClimber.x86_64"), root))
    target = str(cfg.get("build_target", "StandaloneLinux64"))
    artifact_literal = json.dumps(artifact)
    return (
        "UnityEditor.BuildPipeline.BuildPlayer(new UnityEditor.BuildPlayerOptions { "
        "scenes = System.Array.ConvertAll(System.Array.FindAll(UnityEditor.EditorBuildSettings.scenes, s => s.enabled), s => s.path), "
        f"locationPathName = {artifact_literal}, target = UnityEditor.BuildTarget.{target}, "
        "options = UnityEditor.BuildOptions.None }).summary.result.ToString()"
    )


def command_with_placeholders(command, root, cfg):
    if not command:
        return []
    parts = normalize_command(command)
    replacements = {
        "{project_root}": str(root),
        "{build_artifact}": str(resolve_path(cfg.get("build_artifact", "Build/ShadowClimber.x86_64"), root)),
        "{build_target}": str(cfg.get("build_target", "StandaloneLinux64")),
        "{test_timeout}": str(cfg.get("test_timeout_seconds", 120)),
        "{playmode_timeout}": str(cfg.get("playmode_timeout_seconds", 180)),
        "{build_timeout}": str(cfg.get("build_timeout_seconds", 600)),
        "{live_build_expression}": live_build_expression(root, cfg),
    }
    rendered = []
    for part in parts:
        value = str(part)
        for key, replacement in replacements.items():
            value = value.replace(key, replacement)
        rendered.append(value)
    return rendered


def run_configured(command, root, cfg, timeout, log_path):
    return run_command(command_with_placeholders(command, root, cfg), root, timeout, log_path)


def fresh_artifact_check(cfg, root, build_result, build_started):
    artifact_path = resolve_path(cfg.get("build_artifact", ""), root)
    exists = bool(str(cfg.get("build_artifact", ""))) and artifact_path.exists()
    try:
        fresh = exists and artifact_path.stat().st_mtime >= build_started - 2
    except OSError:
        fresh = False
    build_passed = build_result.get("status") == "passed"
    return {
        "status": "passed" if exists and fresh and build_passed else "failed",
        "exit_code": 0 if exists and fresh and build_passed else 1,
        "path": str(artifact_path), "exists": exists, "fresh_for_this_build": fresh,
        "tail": "Fresh build artifact exists and build command passed." if exists and fresh and build_passed
                else f"Expected fresh artifact from successful build: {artifact_path}; exists={exists}, fresh={fresh}, build_status={build_result.get('status')}",
    }

def configured_checks(cfg, root, run_dir, iteration, timeout):
    """Run checks against live Editor when available, batch mode only when closed."""
    checks = {}
    editor = detect_unity_editor(root, cfg, run_dir, iteration, timeout)
    checks["unity_editor_state"] = {
        "status": editor["state"], "message": editor["message"],
        "process": editor["process"], "live_probe": editor["probe"],
    }

    if cfg.get("run_static_checks", True):
        checks["git_diff_check"] = run_command(
            ["git", "diff", "--check", "--", ".", ":!artifacts/**", ":!Logs/**"],
            root, 120, run_dir / f"diff-check-{iteration:02d}.log",
        )

    editor_open = editor["state"] in ("connected", "open_unreachable")
    if editor["state"] == "open_unreachable":
        blocked = {
            "status": "blocked_editor_unreachable", "exit_code": None, "command": [],
            "tail": editor["message"] + " Keep the Editor open; inspect its Console and repair connection/compile issues. Do not launch batch mode against this project.",
        }
        for name in ("unity_tests", "scene_validation", "playmode_tests", "unity_build"):
            checks[name] = dict(blocked)
        checks["build_artifact_exists"] = {
            "status": "not_run", "exit_code": None, "command": [],
            "tail": "Artifact verification waits for a successful build.",
        }
        return checks

    if editor["state"] == "connected":
        # Live commands are deliberately distinct from batch-mode commands.
        editmode_cmd = cfg.get("unity_live_editmode_test_command") or [
            "unity", "command", "run_tests", "--mode", "editor", "--timeout",
            "{test_timeout}", "--format", "json",
        ]
        checks["unity_tests"] = run_configured(
            editmode_cmd, root, cfg, int(cfg.get("test_timeout_seconds", 120)),
            run_dir / f"unity-live-editmode-{iteration:02d}.log",
        )
        scene_cmd = cfg.get("unity_live_scene_validation_command") or [
            "unity", "command", "get_scene_hierarchy", "--format", "json",
        ]
        checks["scene_validation"] = run_configured(
            scene_cmd, root, cfg, int(cfg.get("scene_validation_timeout_seconds", 120)),
            run_dir / f"scene-validation-live-{iteration:02d}.log",
        )
        play_cmd = cfg.get("unity_live_playmode_test_command")
        if play_cmd:
            checks["playmode_tests"] = run_configured(
                play_cmd, root, cfg, int(cfg.get("playmode_timeout_seconds", 180)),
                run_dir / f"playmode-tests-live-{iteration:02d}.log",
            )
        else:
            checks["playmode_tests"] = {
                "status": "not_configured", "exit_code": None, "command": [],
                "tail": "Configure a verified live PlayMode test command for this Unity CLI/Pipeline version.",
            }
        build_cmd = cfg.get("unity_live_build_command") or [
            "unity", "command", "eval", "{live_build_expression}", "--format", "json",
        ]
        build_started = time.time()
        checks["unity_build"] = run_configured(
            build_cmd, root, cfg, int(cfg.get("build_timeout_seconds", 600)),
            run_dir / f"unity-build-live-{iteration:02d}.log",
        )
        if checks["unity_build"].get("status") == "passed":
            # A CLI exit code alone is not enough: the eval result must say Succeeded.
            output = checks["unity_build"].get("tail", "")
            if not re.search(r"\bSucceeded\b", output, re.IGNORECASE) or re.search(r"\b(Failed|Cancelled)\b", output, re.IGNORECASE):
                checks["unity_build"]["status"] = "failed"
                checks["unity_build"]["exit_code"] = 1
                checks["unity_build"]["tail"] += "\nBuildPipeline eval did not explicitly report Succeeded."
        checks["build_artifact_exists"] = fresh_artifact_check(
            cfg, root, checks["unity_build"], build_started
        )
        return checks

    # Editor is closed: use the explicitly configured batch-mode commands.
    editmode_cmd = cfg.get("unity_editmode_test_command") or cfg.get("unity_test_command")
    if editmode_cmd:
        checks["unity_tests"] = run_configured(
            editmode_cmd, root, cfg, timeout, run_dir / f"unity-tests-{iteration:02d}.log"
        )
    else:
        checks["unity_tests"] = {
            "status": "not_configured", "exit_code": None, "command": [],
            "tail": "No batch EditMode/general test command configured.",
        }
    for name, key, check_timeout in (
        ("scene_validation", "scene_validation_command", timeout),
        ("playmode_tests", "unity_playmode_test_command", int(cfg.get("playmode_timeout_seconds", 180))),
    ):
        command = cfg.get(key)
        checks[name] = run_configured(
            command, root, cfg, check_timeout, run_dir / f"{name.replace('_', '-')}-{iteration:02d}.log"
        ) if command else {
            "status": "not_configured", "exit_code": None, "command": [],
            "tail": f"Set {key} after verifying the installed Unity CLI syntax.",
        }

    build_cmd = cfg.get("unity_build_command")
    build_started = time.time()
    checks["unity_build"] = run_configured(
        build_cmd, root, cfg, int(cfg.get("build_timeout_seconds", timeout)),
        run_dir / f"unity-build-{iteration:02d}.log",
    ) if build_cmd else {
        "status": "not_configured", "exit_code": None, "command": [],
        "tail": "No batch build command configured.",
    }
    checks["build_artifact_exists"] = fresh_artifact_check(
        cfg, root, checks["unity_build"], build_started
    )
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
                  "Read the complete logs for the failed gates, inspect any TIMED_OUT_PID / TIMED_OUT_COMMAND entries, inspect the actual "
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
                  "Continue implementation and repair; do not stop at diagnosis. A timed-out process was deliberately left running; inspect its PID/command and log, do not terminate Unity Editor/Hub/licensing processes. Start the next repair iteration regardless of a previous timeout. "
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
