#!/usr/bin/env python3
"""Small bounded OpenCode iteration harness for a Unity project.

This orchestrates OpenCode runs and optional explicit test/build commands.
It deliberately does not guess unity-cli command syntax. Configure commands
in tools/harness_config.json after checking your installed CLI's --help.
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, pathlib, shlex, subprocess, sys, time

def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")

def load_config(path: pathlib.Path):
    cfg = json.loads(path.read_text())

    # OpenCode configuration root: ~/.config/opencode
    home_config = pathlib.Path.home() / ".config" / "opencode"
    cfg["home_config_resolved"] = str(home_config.resolve())

    # Unity project root
    root = pathlib.Path(cfg.get("project_root", ".")).expanduser()
    if not root.is_absolute():
        root = (path.parent.parent / root).resolve()

    cfg["project_root_resolved"] = str(root)

    return cfg


def run_command(command, cwd, timeout, log_path, env=None):
    if not command:
        return {
            "status": "not_configured",
            "exit_code": None,
            "command": [],
            "tail": "",
        }

    if isinstance(command, str):
        command = shlex.split(command)

    start = time.monotonic()
    output_lines = []
    code = 1
    status = "failed"

    log_path.parent.mkdir(parents=True, exist_ok=True)

    header = (
        f"TIME: {now()}\n"
        f"COMMAND: {shlex.join(command)}\n"
        f"CWD: {cwd}\n\n"
    )

    print(f"\n[HARNESS] Running: {shlex.join(command)}", flush=True)
    print(f"[HARNESS] Log: {log_path}", flush=True)

    try:
        with log_path.open("w", encoding="utf-8") as log:
            log.write(header)
            log.flush()

            p = subprocess.Popen(
                command,
                cwd=cwd,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                bufsize=1,
            )

            try:
                for line in p.stdout:
                    print(line, end="", flush=True)
                    log.write(line)
                    log.flush()
                    output_lines.append(line)

                code = p.wait(timeout=timeout)
                status = "passed" if code == 0 else "failed"

            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                code = 124
                status = "timeout"
                message = f"\n[HARNESS] TIMEOUT after {timeout}s\n"
                print(message, end="", flush=True)
                log.write(message)
                output_lines.append(message)

    except FileNotFoundError as e:
        message = f"[HARNESS] Command not found: {e}\n"
        print(message, end="", flush=True)
        output_lines.append(message)
        code, status = 127, "command_not_found"

    except OSError as e:
        message = f"[HARNESS] Execution/logging error: {e}\n"
        print(message, end="", flush=True)
        output_lines.append(message)
        code, status = 1, "failed"

    elapsed = round(time.monotonic() - start, 2)
    output = "".join(output_lines)

    result = (
        f"\nEXIT: {code}\n"
        f"STATUS: {status}\n"
        f"DURATION: {elapsed}s\n"
    )

    try:
        with log_path.open("a", encoding="utf-8") as log:
            log.write(result)
    except OSError as e:
        print(f"[HARNESS] Could not finalize log: {e}", flush=True)

    print(
        f"[HARNESS] Finished: {status} "
        f"(exit={code}, {elapsed}s)\n",
        flush=True,
    )

    return {
        "status": status,
        "exit_code": code,
        "command": command,
        "duration_seconds": elapsed,
        "log": str(log_path),
        "tail": output[-1800:],
    }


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

    # Resolve the Unity project configuration.
    config_path = pathlib.Path(args.config).expanduser().resolve()
    if not config_path.exists():
        print(
            f"Missing config: {config_path}\n"
            "Copy tools/harness_config.example.json to "
            "tools/harness_config.json and edit it.",
            file=sys.stderr,
        )
        return 2

    cfg = load_config(config_path)
    root = pathlib.Path(cfg["project_root_resolved"])
    home_config = pathlib.Path(
        cfg.get(
            "home_config_resolved",
            pathlib.Path.home() / ".config" / "opencode",
        )
    )

    if not root.is_dir():
        print(f"Project root does not exist: {root}", file=sys.stderr)
        return 2

    if not home_config.is_dir():
        print(
            f"OpenCode config directory does not exist: {home_config}",
            file=sys.stderr,
        )
        return 2

    # Resolve the brief relative to the Unity project.
    brief = pathlib.Path(args.brief or cfg.get("brief_file", "BRIEF.md")).expanduser()
    if not brief.is_absolute():
        brief = root / brief
    brief = brief.resolve()

    if not brief.is_file():
        print(
            f"Missing brief: {brief}. Create BRIEF.md from your task brief first.",
            file=sys.stderr,
        )
        return 2

    # Resolve the OpenCode CLI command.
    opencode = cfg.get("opencode_command") or ["opencode", "run"]
    if isinstance(opencode, str):
        opencode = shlex.split(opencode)
    if not opencode:
        print("opencode_command is empty", file=sys.stderr)
        return 2

    max_iter = max(
        1,
        min(args.iterations or int(cfg.get("max_iterations", 5)), 10),
    )

    if args.dry_run:
        prompt_dir = home_config / "tools" / "prompts"
        initial_path = prompt_dir / "initial.md"
        continuation_path = pathlib.Path(
            cfg.get(
                "continue_prompt_file",
                "tools/prompts/continue.md",
            )
        ).expanduser()

        if not continuation_path.is_absolute():
            continuation_path = home_config / continuation_path
        continuation_path = continuation_path.resolve()

        print(json.dumps({
            "project_root": str(root),
            "home_config": str(home_config),
            "brief": str(brief),
            "opencode_command": opencode,
            "max_iterations": max_iter,
            "initial_prompt": str(initial_path),
            "initial_prompt_exists": initial_path.is_file(),
            "continuation_prompt": str(continuation_path),
            "continuation_prompt_exists": continuation_path.is_file(),
            "unity_test_configured": bool(cfg.get("unity_test_command")),
            "unity_build_configured": bool(cfg.get("unity_build_command")),
        }, indent=2))

        if not initial_path.is_file() or not continuation_path.is_file():
            print("Missing required prompt template(s).", file=sys.stderr)
            return 2

        return 0

    # All generated run artifacts belong to the Unity project.
    run_dir = root / "artifacts" / "runs"
    run_dir.mkdir(parents=True, exist_ok=True)

    timeout = int(cfg.get("timeout_seconds", 1800))

    # Shared OpenCode prompt templates belong to ~/.config/opencode.
    prompt_dir = home_config / "tools" / "prompts"
    initial_path = prompt_dir / "initial.md"

    continuation = pathlib.Path(
        cfg.get(
            "continue_prompt_file",
            "tools/prompts/continue.md",
        )
    ).expanduser()

    if not continuation.is_absolute():
        continuation = home_config / continuation
    continuation = continuation.resolve()

    if not initial_path.is_file():
        print(f"Missing initial prompt: {initial_path}", file=sys.stderr)
        return 2

    if not continuation.is_file():
        print(f"Missing continuation prompt: {continuation}", file=sys.stderr)
        return 2

    initial = initial_path.read_text()
    continuation_text = continuation.read_text()

    state = {
        "started_at": now(),
        "brief": str(brief),
        "iterations": [],
        "status": "running",
    }
    state_path = root / "artifacts" / "harness-status.json"
    prompt = initial + f"\nBrief path: {brief}\n"

    for i in range(1, max_iter + 1):
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        log = run_dir / f"opencode-{i:02d}-{stamp}.log"

        result = run_command(opencode + [prompt], root, timeout, log)
        record = {
            "iteration": i,
            "started_at": now(),
            "opencode": result,
        }
        state["iterations"].append(record)

        if result["status"] != "passed":
            state["status"] = "blocked"
            record["reason"] = (
                "OpenCode command failed; inspect its log and "
                "verify the CLI invocation syntax."
            )
            break

        checks = {}

        if cfg.get("run_static_checks", True):
            checks["git_diff_check"] = run_command(
                ["git", "diff", "--check"],
                root,
                120,
                run_dir / f"diff-check-{i:02d}.log",
            )

        if cfg.get("unity_test_command"):
            checks["unity_tests"] = run_command(
                cfg["unity_test_command"],
                root,
                timeout,
                run_dir / f"unity-tests-{i:02d}.log",
            )

        if cfg.get("unity_build_command"):
            checks["unity_build"] = run_command(
                cfg["unity_build_command"],
                root,
                timeout,
                run_dir / f"unity-build-{i:02d}.log",
            )

            artifact = cfg.get("build_artifact")
            if checks["unity_build"]["status"] == "passed" and artifact:
                artifact_path = pathlib.Path(artifact).expanduser()
                if not artifact_path.is_absolute():
                    artifact_path = root / artifact_path

                checks["build_artifact_exists"] = artifact_path.exists()

                if not checks["build_artifact_exists"]:
                    checks["unity_build"]["status"] = "failed"
                    checks["unity_build"]["tail"] += (
                        f"\nExpected artifact missing: {artifact_path}"
                    )

        record["checks"] = checks

        bad = [
            k for k, v in checks.items()
            if isinstance(v, dict)
            and v.get("status") not in ("passed", "not_configured")
        ]

        if bad:
            prompt = (
                continuation_text
                + "\nThe harness checks failed: "
                + json.dumps(
                    {k: checks[k] for k in bad},
                    ensure_ascii=False,
                )
                + "\nFix the cause and rerun checks.\n"
            )
            state["status"] = "continuing"
        else:
            task_status = root / "artifacts" / "task-status.json"
            status_text = (
                task_status.read_text(errors="replace").lower()
                if task_status.exists()
                else ""
            )
            plan = root / "artifacts" / "implementation-plan.md"

            if (
                '"status": "done"' in status_text
                and plan.exists()
                and not bad
            ):
                state["status"] = "done"
                break

            prompt = (
                continuation_text
                + "\nNo configured check failed. Inspect remaining "
                "acceptance criteria and either verify completion or "
                "make the next focused improvement. "
                "Update artifacts/task-status.json.\n"
            )
            state["status"] = "continuing"

        state_path.write_text(json.dumps(state, indent=2))

    else:
        state["status"] = "max_iterations_reached"

    state["finished_at"] = now()
    state_path.write_text(json.dumps(state, indent=2))

    print(json.dumps({
        "status": state["status"],
        "iterations": len(state["iterations"]),
        "status_file": str(state_path),
    }, indent=2))

    return 0 if state["status"] == "done" else 1

if __name__ == "__main__":
    raise SystemExit(main())
