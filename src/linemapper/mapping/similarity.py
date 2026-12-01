"""Step 4: content_sim, context_sim, combined score. Algorithm side.

Each method is a function returning a score in [0, 1] (1 = identical), listed by
name in a table so LineMapper and the combo comparison can pick one:

    CONTENT = {"levenshtein": ..., ...}  # (old_line, new_line) -> score
    CONTEXT = {"cosine": ..., ...}  # (old_context, new_context) -> score

config.CONTENT_METHOD / config.CONTEXT_METHOD name the defaults.

Content methods expect sanitized lines. The distance-based ones are scored as
1 - distance / length of the longer line, so all methods share one scale.
"""

from collections.abc import Callable
from difflib import SequenceMatcher

# ---------------------------------------------------------------
# Distances (number of edits)
# ---------------------------------------------------------------


def levenshtein_distance(a: str, b: str) -> int:
    """Fewest single-character inserts, deletes or replacements to turn a into b."""
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, 1):
        current = [i]
        for j, char_b in enumerate(b, 1):
            current.append(
                min(
                    previous[j] + 1,  # delete
                    current[j - 1] + 1,  # insert
                    previous[j - 1] + (char_a != char_b),  # replace
                )
            )
        previous = current
    return previous[-1]


def damerau_levenshtein_distance(a: str, b: str) -> int:
    """Like Levenshtein, but swapping two adjacent characters counts as one edit.

    This is the full (unrestricted) version, not optimal string alignment:
    "ca" -> "abc" is 2 edits, not 3.
    """
    far = len(a) + len(b)  # larger than any real distance
    # d[i + 1][j + 1] = distance between a[:i] and b[:j]; row/column 0 hold `far`.
    d = [[far] * (len(b) + 2) for _ in range(len(a) + 2)]
    for i in range(len(a) + 1):
        d[i + 1][1] = i
    for j in range(len(b) + 1):
        d[1][j + 1] = j

    last_row_with: dict[str, int] = {}  # char -> last row of a it appeared in
    for i in range(1, len(a) + 1):
        last_match_col = 0
        for j in range(1, len(b) + 1):
            swap_row = last_row_with.get(b[j - 1], 0)
            swap_col = last_match_col
            if a[i - 1] == b[j - 1]:
                cost = 0
                last_match_col = j
            else:
                cost = 1
            d[i + 1][j + 1] = min(
                d[i][j] + cost,  # replace (or keep)
                d[i + 1][j] + 1,  # insert
                d[i][j + 1] + 1,  # delete
                d[swap_row][swap_col]  # swap, plus edits in between
                + (i - swap_row - 1)
                + 1
                + (j - swap_col - 1),
            )
        last_row_with[a[i - 1]] = i
    return d[len(a) + 1][len(b) + 1]


def lcs_length(a: str, b: str) -> int:
    """Length of the longest common subsequence (characters in order, gaps allowed)."""
    previous = [0] * (len(b) + 1)
    for char_a in a:
        current = [0]
        for j, char_b in enumerate(b, 1):
            if char_a == char_b:
                current.append(previous[j - 1] + 1)
            else:
                current.append(max(previous[j], current[j - 1]))
        previous = current
    return previous[-1]


# ---------------------------------------------------------------
# Content methods: (old_line, new_line) -> score in [0, 1]
# ---------------------------------------------------------------


def _score(distance: int, a: str, b: str) -> float:
    """Turn a distance into a similarity: 1 - distance / longer length."""
    longest = max(len(a), len(b))
    return 1.0 if longest == 0 else 1 - distance / longest


def levenshtein(old_line: str, new_line: str) -> float:
    """Levenshtein similarity; the default content method."""
    return _score(levenshtein_distance(old_line, new_line), old_line, new_line)


def damerau_levenshtein(old_line: str, new_line: str) -> float:
    """Damerau-Levenshtein similarity; forgives swapped neighbouring characters."""
    distance = damerau_levenshtein_distance(old_line, new_line)
    return _score(distance, old_line, new_line)


def lcs(old_line: str, new_line: str) -> float:
    """LCS similarity: common subsequence length / longer length."""
    distance = max(len(old_line), len(new_line)) - lcs_length(old_line, new_line)
    return _score(distance, old_line, new_line)


def difflib_ratio(old_line: str, new_line: str) -> float:
    """difflib's ratio: 2 * matching characters / total characters.

    Not always symmetric: swapping the arguments can change the score slightly.
    """
    return SequenceMatcher(None, old_line, new_line, autojunk=False).ratio()


CONTENT: dict[str, Callable[[str, str], float]] = {
    "levenshtein": levenshtein,
    "damerau_levenshtein": damerau_levenshtein,
    "lcs": lcs,
    "difflib": difflib_ratio,
}
