"""Keep Unity command timeouts distinct from verified operation failures."""

import json
import subprocess
from unity_workflow_state import record_tool, remaining_time


class UnityCommandTimeout(ValueError):
    """The Editor did not return a result before the client deadline."""


def unity_command_error(result, operation):
    output = (result.stdout or result.stderr or "").strip()
    try:
        parsed = json.loads(output)
    except json.JSONDecodeError:
        parsed = {}
    errors = parsed.get("errors", []) if isinstance(parsed, dict) else []
    codes = {error.get("code") for error in errors if isinstance(error, dict)}
    inactive = ("did not complete within" in output.lower() or "timed out" in output.lower()
                or any(code and "TIMEOUT" in code for code in codes))
    if inactive:
        return UnityCommandTimeout(f"{operation} timed out. Unity did not confirm the result. {output[:1200]}")
    return ValueError(output[:1500] or f"{operation} failed with status {result.returncode}.")


def run_editor_eval(project, code, timeout):
    record_tool("unity.script.eval")
    timeout = max(1, int(remaining_time(timeout)))
    try:
        result = subprocess.run(
            ["unity", "command", "script", "eval", "--project-path", str(project),
             "--timeout", str(timeout), "--format", "json", "--code", code],
            capture_output=True, text=True, timeout=remaining_time(timeout + 10),
        )
    except subprocess.TimeoutExpired as error:
        raise UnityCommandTimeout("Unity script eval exceeded the client deadline. Unity did not confirm the result.") from error
    if result.returncode:
        raise unity_command_error(result, "Unity script eval")
    return json.loads(result.stdout)
