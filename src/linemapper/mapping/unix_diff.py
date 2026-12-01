"""Step 1: Unix diff to match unchanged lines; leftovers go to later steps.

Finds exact, order-preserving matches between sanitized line sequences.
"""

from collections.abc import Sequence
from difflib import SequenceMatcher


def find_unchanged_pairs(
    old_lines: Sequence[str], new_lines: Sequence[str]
) -> list[tuple[int, int]]:
    """Return zero-based index pairs for equal lines in both sequences.

    The input is expected to be sanitized already. This function does not read
    files or normalize line content; it only identifies exact matches while
    preserving their order. Unmatched indexes are omitted for later mapping
    stages to handle.

    ``autojunk=False`` keeps frequently repeated lines, such as blank lines or
    braces, eligible for matching. ``SequenceMatcher`` provides a deterministic
    diff-style alignment, though it does not guarantee the maximum possible
    number of matches when repeated lines admit multiple alignments.
    """
    matcher = SequenceMatcher(a=old_lines, b=new_lines, autojunk=False)
    pairs: list[tuple[int, int]] = []

    for old_start, new_start, size in matcher.get_matching_blocks():
        pairs.extend((old_start + offset, new_start + offset) for offset in range(size))

    return pairs
