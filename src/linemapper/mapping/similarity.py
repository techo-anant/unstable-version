"""Step 4: content_sim, context_sim, combined score. Algorithm side.

Each method is a function returning a score in [0, 1] (1 = identical), listed by
name in a table so LineMapper and the combo comparison can pick one:

    CONTENT = {"levenshtein": ..., ...}  # (old_line, new_line) -> score
    CONTEXT = {"cosine": ..., ...}  # (old_context, new_context) -> score

config.CONTENT_METHOD / config.CONTEXT_METHOD name the defaults.

Content methods expect sanitized lines. The distance-based ones are scored as
1 - distance / length of the longer line, so all methods share one scale.

A context is the list of lines around a line, built with context_lines(): up to
config.CONTEXT_WINDOW non-blank lines above and below it, not the line itself.
Context methods split it into tokens with simhash.tokenize. "cosine" treats the
context as a bag of tokens, so order doesn't matter; "ngram" compares runs of
config.NGRAM_SIZE consecutive tokens, so token and line order count.
"""

import math
from collections import Counter
from collections.abc import Callable, Sequence
from difflib import SequenceMatcher

from linemapper import config
from linemapper.mapping.simhash import tokenize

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


# ---------------------------------------------------------------
# Context: the lines around a line
# ---------------------------------------------------------------


def context_lines(
    lines: Sequence[str], index: int, window: int | None = None
) -> list[str]:
    """Up to `window` non-blank lines above and below lines[index], top to bottom.

    The line itself is left out, blank lines are skipped (they don't count toward
    `window`), and the context stops at the start and end of the file.
    `index` is 0-based. Pass the whole sanitized file, matched lines included.
    `window` defaults to config.CONTEXT_WINDOW, read on every call.
    """
    if window is None:
        window = config.CONTEXT_WINDOW
    above: list[str] = []
    i = index - 1
    while i >= 0 and len(above) < window:
        if lines[i].strip():
            above.append(lines[i])
        i -= 1

    below: list[str] = []
    i = index + 1
    while i < len(lines) and len(below) < window:
        if lines[i].strip():
            below.append(lines[i])
        i += 1

    return above[::-1] + below


def _context_tokens(context: Sequence[str]) -> Counter[str]:
    """Count the tokens in all lines of a context."""
    counts: Counter[str] = Counter()
    for line in context:
        counts.update(tokenize(line))
    return counts


# Marks the end of each line in an n-gram token stream. tokenize() never returns
# whitespace, so this can't clash with a real token.
_LINE_END = "\n"


def _context_ngrams(context: Sequence[str], n: int) -> Counter[tuple[str, ...]]:
    """Count the runs of n consecutive tokens in a context.

    The lines are joined top to bottom into one token stream, with a line-end
    marker after each line, so n-grams cross line boundaries and a one-token
    line like "}" still counts. A stream shorter than n is one n-gram.
    """
    stream: list[str] = []
    for line in context:
        stream.extend(tokenize(line))
        stream.append(_LINE_END)
    if not stream:
        return Counter()
    if len(stream) < n:
        return Counter([tuple(stream)])
    return Counter(tuple(stream[i : i + n]) for i in range(len(stream) - n + 1))


def _cosine_of_counts(old_counts: Counter, new_counts: Counter) -> float:
    """Cosine similarity of two count vectors, in [0, 1].

    Both empty scores 1 (nothing differs); one empty scores 0.
    """
    if not old_counts and not new_counts:
        return 1.0
    if not old_counts or not new_counts:
        return 0.0
    dot = sum(count * new_counts[key] for key, count in old_counts.items())
    norm_old = math.sqrt(sum(count * count for count in old_counts.values()))
    norm_new = math.sqrt(sum(count * count for count in new_counts.values()))
    return min(1.0, dot / (norm_old * norm_new))  # min() guards against rounding


# ---------------------------------------------------------------
# Context methods: (old_context, new_context) -> score in [0, 1]
# ---------------------------------------------------------------


def cosine(old_context: Sequence[str], new_context: Sequence[str]) -> float:
    """Cosine similarity of token counts; the default context method.

    Token order doesn't matter. Two empty contexts score 1; one empty scores 0.
    """
    return _cosine_of_counts(_context_tokens(old_context), _context_tokens(new_context))


def ngram(old_context: Sequence[str], new_context: Sequence[str]) -> float:
    """Cosine similarity of token n-gram counts (n = config.NGRAM_SIZE).

    Like cosine, but compares runs of consecutive tokens, so the order of tokens
    and of lines counts. Two empty contexts score 1; one empty scores 0.
    """
    n = config.NGRAM_SIZE
    return _cosine_of_counts(
        _context_ngrams(old_context, n), _context_ngrams(new_context, n)
    )


CONTEXT: dict[str, Callable[[Sequence[str], Sequence[str]], float]] = {
    "cosine": cosine,
    "ngram": ngram,
}
