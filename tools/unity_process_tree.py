"""Bounded cancellation of one local workflow process tree."""
import os
from pathlib import Path
import signal
import subprocess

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


