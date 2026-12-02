"""Walk back through older versions to the bug-introducing commit.

Follows a buggy line backwards with LineMapper, one version at a time, until the
line first appears. Stops after config.MAX_HISTORY_DEPTH versions.
"""

from collections.abc import Sequence
from pathlib import Path

from linemapper import config
from linemapper.bug_tracking.models import BuggyLine, BugResult
from linemapper.bug_tracking.repo import file_at, file_history
from linemapper.mapping.line_mapper import LineMapper
from linemapper.mapping.sanitize import sanitize_line


def _history_before_fix(
    repo_path: str | Path, line: BuggyLine
) -> tuple[list[tuple[str, str, str]], bool]:
    """(hash, date, path) of the commits before the fix that changed the file.

    Newest first. Fixes have one parent (fix_finder skips merges), so the history
    up to the fix, minus the fix itself, is the history up to its parent.
    Also returns True if file_history stopped at config.MAX_HISTORY_DEPTH, so
    older commits may be missing.
    """
    history = file_history(repo_path, line.file, line.fix_hash)
    cut_off = len(history) >= config.MAX_HISTORY_DEPTH
    if history and history[0][0] == line.fix_hash:
        history = history[1:]
    return history, cut_off


def _older_line(older: Sequence[str], newer: Sequence[str], current: int) -> int | None:
    """The line of `older` that LineMapper maps to line `current` of `newer`.

    LineMapper maps old -> new, so the pairs are searched backwards. If several
    older lines were merged into `current`, the one with the same text wins.
    """
    sources = [old for old, new in LineMapper(older, newer).map() if new == current]
    if not sources:
        return None
    target = sanitize_line(newer[current - 1])
    for old in sources:
        if sanitize_line(older[old - 1]) == target:
            return old
    return sources[0]


def trace(repo_path: str | Path, line: BuggyLine) -> BugResult:
    """Find the commit that introduced the line (introducing_hash None if not found).

    Walks the file's history before the fix, newest first. The line was introduced
    in the newest version where it has no older match, or its text (sanitized)
    differs from the older match. steps_back counts the versions walked.
    """

    def result(introducing_hash: str | None, date: str | None, steps: int):
        return BugResult(
            line.fix_hash,
            line.file,
            line.line_no,
            line.text,
            introducing_hash,
            date,
            steps,
        )

    history, cut_off = _history_before_fix(repo_path, line)
    if not history:
        return result(None, None, 0)
    newest_hash, _, newest_path = history[0]
    if not 1 <= line.line_no <= len(file_at(repo_path, newest_hash, newest_path) or []):
        return result(None, None, 0)

    current = line.line_no
    for steps, (newer, older) in enumerate(zip(history, history[1:], strict=False)):
        newer_hash, newer_date, newer_path = newer
        older_hash, _, older_path = older
        newer_lines = file_at(repo_path, newer_hash, newer_path) or []
        older_lines = file_at(repo_path, older_hash, older_path) or []

        match = _older_line(older_lines, newer_lines, current)
        if match is None or sanitize_line(older_lines[match - 1]) != sanitize_line(
            newer_lines[current - 1]
        ):
            return result(newer_hash, newer_date, steps)
        current = match

    # The oldest version reached still has the line: it's the file's first commit,
    # unless the history was cut off, in which case the real origin is unknown.
    steps = len(history) - 1
    if cut_off:
        return result(None, None, steps)
    oldest_hash, oldest_date, _ = history[-1]
    return result(oldest_hash, oldest_date, steps)
