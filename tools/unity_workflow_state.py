"""Durable, local workflow claims and measured resource accounting."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time

_lock_depth = 0


class WorkflowBudgetExceeded(ValueError):
    """A measured workflow resource limit has been exhausted."""


def state_root():
    root = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "opencode/moduforge/workflows"
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    return root


@contextmanager
def workflow_lock():
    global _lock_depth
    if _lock_depth:
        yield
        return
    # The shared Ollama service is also shared across Unity projects.
    with (state_root() / "execution.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Another integrated workflow owns the local execution lock.") from error
        _lock_depth += 1
        try:
            yield
        finally:
            _lock_depth -= 1


def new_evidence():
    return Path(tempfile.mkdtemp(prefix="m6-", dir=state_root()))


def existing_evidence(identifier):
    if not re.fullmatch(r"m6-[a-z0-9_]{8}", identifier):
        raise ValueError("Provide a valid M6 checkpoint identifier.")
    path = state_root() / identifier
    if not (path / "result.json").is_file():
        raise ValueError("Workflow checkpoint not found.")
    return path


def atomic_json(path, data):
    temporary = path.with_suffix(".pending.json")
    with temporary.open("w") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    descriptor = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def usage_total(path):
    records = []
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                # A concurrently appended record may be incomplete.
                continue
            records.append(row)
    return sum((row.get("input") or 0) + (row.get("output") or 0) for row in records), len(records)


def asset_fingerprints(project, paths):
    result = {}
    for relative in sorted({path for path in paths if path}):
        if not relative or not str(relative).startswith("Assets/"):
            continue
        for name in (relative, relative + ".meta"):
            path = project / name
            if not path.resolve().is_relative_to(project / "Assets"):
                raise ValueError("Checkpoint asset escapes the project.")
            result[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    return result


def verify_fingerprints(project, fingerprints):
    for relative, expected in fingerprints.items():
        file = project / relative
        if not file.resolve().is_relative_to(project / "Assets"):
            raise ValueError("Checkpoint asset escapes the project.")
        current = hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else None
        if current != expected:
            raise ValueError(f"Checkpoint asset changed since the last verified stage: {relative}")


def remaining_time(default):
    deadline = os.environ.get("MODUFORGE_WORKFLOW_DEADLINE")
    if not deadline or os.environ.get("MODUFORGE_RESTORE_SCOPE"):
        return default
    remaining = float(deadline) - time.monotonic()
    if remaining <= 0:
        raise WorkflowBudgetExceeded("Workflow time budget exhausted.")
    return min(default, remaining)


def check_token_budget():
    limit = os.environ.get("MODUFORGE_WORKFLOW_TOKENS")
    usage = os.environ.get("MODUFORGE_USAGE_JSONL")
    if limit and usage and usage_total(Path(usage))[0] >= int(limit):
        raise WorkflowBudgetExceeded("Workflow measured token budget exhausted.")


def tool_total():
    path = os.environ.get("MODUFORGE_TOOL_LEDGER")
    if not path or not Path(path).exists():
        return 0
    return len(Path(path).read_text().splitlines())


@contextmanager
def restore_scope():
    previous = os.environ.get("MODUFORGE_RESTORE_SCOPE")
    os.environ["MODUFORGE_RESTORE_SCOPE"] = "1"
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("MODUFORGE_RESTORE_SCOPE", None)
        else:
            os.environ["MODUFORGE_RESTORE_SCOPE"] = previous


def record_tool(name):
    path = os.environ.get("MODUFORGE_TOOL_LEDGER")
    if not path:
        return
    if not os.environ.get("MODUFORGE_RESTORE_SCOPE"):
        check_token_budget()
        remaining_time(1)
        if tool_total() >= int(os.environ["MODUFORGE_WORKFLOW_TOOLS"]):
            raise WorkflowBudgetExceeded("Workflow tool-call budget exhausted.")
    with Path(path).open("a") as stream:
        stream.write(json.dumps({"tool": name, "restore": bool(os.environ.get("MODUFORGE_RESTORE_SCOPE"))}) + "\n")
