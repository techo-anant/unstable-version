"""Walk back through older versions to the bug-introducing commit.

Follows a buggy line backwards with LineMapper, one version at a time, until the
line first appears. Stops after config.MAX_HISTORY_DEPTH versions.
"""

from pathlib import Path

from linemapper.bug_tracking.models import BuggyLine, BugResult


def trace(repo_path: str | Path, line: BuggyLine) -> BugResult:
    """Find the commit that introduced the line (introducing_hash None if not found)."""
    raise NotImplementedError("tracer.trace is not implemented yet")
