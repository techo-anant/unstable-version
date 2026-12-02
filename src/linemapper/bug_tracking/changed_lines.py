"""Lines a fix changed or deleted, found with LineMapper.

Runs LineMapper(before_fix, after_fix) and keeps the lines of before_fix that
were deleted (-1) or whose text changed.
"""

from linemapper.bug_tracking.models import BuggyLine, FixCommit


def buggy_lines(
    fix: FixCommit, file: str, before: list[str], after: list[str]
) -> list[BuggyLine]:
    """Changed or deleted lines of one file, numbered in the version before the fix."""
    raise NotImplementedError("changed_lines.buggy_lines is not implemented yet")
