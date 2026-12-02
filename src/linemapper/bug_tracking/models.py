"""Data shapes shared by every part of goal 3. Owner: A (approved by B and C).

Rules:
- Line numbers start at 1. -1 means deleted.
- Dates are ISO format strings.
- Files are read like lm.py does: newline removed, nothing else changed.
"""

from dataclasses import dataclass, field


@dataclass
class FixCommit:
    """A commit that fixes a bug."""

    hash: str
    parent_hash: str
    message: str
    date: str  # ISO format
    files: list[str] = field(default_factory=list)  # code files changed by the fix


@dataclass
class BuggyLine:
    """A line changed or deleted by a fix, in the version just before the fix."""

    fix_hash: str
    file: str
    line_no: int  # 1-based, in the version just before the fix
    text: str


@dataclass
class BugResult:
    """Where a buggy line came from: the commit that introduced it."""

    fix_hash: str
    file: str
    line_no: int
    text: str
    introducing_hash: str | None  # None = could not trace
    introducing_date: str | None
    steps_back: int  # versions walked
