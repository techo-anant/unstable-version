"""Lines a fix changed or deleted, found with LineMapper.

Runs LineMapper(before_fix, after_fix) and keeps the lines of before_fix that
were deleted (-1) or whose text changed.
"""

from collections.abc import Iterable, Sequence

from linemapper.bug_tracking.models import BuggyLine, FixCommit
from linemapper.mapping.line_mapper import LineMapper
from linemapper.mapping.sanitize import sanitize_line

# Same rule as PyDriller's _useless_line, which the git-blame baseline uses, so both
# methods judge the same lines: blank, or starting with one of these (comments in
# Java and Python). Braces are NOT skipped, because the baseline doesn't skip them.
NOISE_PREFIXES = ("//", "#", "/*", "'''", '"""', "*")


def is_noise(line: str) -> bool:
    """True if a sanitized line is blank or comment-only (PyDriller's rule)."""
    return not line or line.startswith(NOISE_PREFIXES)


def buggy_from_pairs(
    pairs: Iterable[tuple[int, int]], before: Sequence[str], after: Sequence[str]
) -> list[tuple[int, str]]:
    """(line_no, original text) of each before-line the fix deleted or edited.

    pairs are LineMapper's (old_line, new_line), 1-based, new_line -1 = deleted.
    Lines are compared sanitized, so whitespace- or case-only edits don't count.
    Noise lines (is_noise) are skipped. Sorted by line_no.
    """
    buggy = []
    for old_no, new_no in sorted(pairs):
        text = before[old_no - 1]
        clean = sanitize_line(text)
        if is_noise(clean):
            continue
        if new_no == -1 or sanitize_line(after[new_no - 1]) != clean:
            buggy.append((old_no, text))
    return buggy


def buggy_lines(
    fix: FixCommit, file: str, before: list[str], after: list[str]
) -> list[BuggyLine]:
    """Changed or deleted lines of one file, numbered in the version before the fix.

    before / after are the file's lines just before and after the fix, read like
    lm.py (newline removed, nothing else changed).
    """
    pairs = LineMapper(before, after).map()
    return [
        BuggyLine(fix.hash, file, line_no, text)
        for line_no, text in buggy_from_pairs(pairs, before, after)
    ]
