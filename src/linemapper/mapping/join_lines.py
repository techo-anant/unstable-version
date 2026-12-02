"""Step 6: match merged and split lines among the lines still unmatched. Algorithm side.

Steps 1-5 map one line to one line, so they miss statements that were
reformatted across several lines:

- merge: several old lines became one new line. Every old line of the run is
  mapped to that new line (the only case where a new line is used twice).
- split: one old line became several new lines. The old line is mapped to the
  first of them (an old line can only have one new line).

Only lines still unmatched after step 5 take part, so step 6 only adds matches
and never changes one. One exception: a merge may join onto a new line that is
already taken by the old line directly above or below the run, because that
line is part of the same merge (e.g. the first fragment was matched in step 5).

Lines are joined with their spaces removed, because sanitizing keeps a space
where the line breaks were: "foo(" + "a," -> "foo(a," matches "foo(a, b)" as
"foo(a,b)". A join is accepted if its content similarity reaches
JOIN_THRESHOLD and beats every single line of the run on its own.

Where to look: only in the gap between where the nearest matched old lines
above and below the run went, and within 2 * MAX_JOIN_LINES lines of where
the run is expected (each neighbour's new line, shifted by the distance from
that neighbour to the run). Real merges and splits stay close to where they
were; on eclipseTest every correct one was within 10 lines. The window keeps
step 6 fast and stops matches far away in heavily rewritten files.
Indexes are 0-based.
"""

from collections import Counter
from collections.abc import Callable, Sequence

ContentSim = Callable[[str, str], float]


def _squash(lines: Sequence[str]) -> str:
    """Join lines with every space removed."""
    return "".join("".join(line.split()) for line in lines)


def _could_reach(a: Counter, b: Counter, threshold: float) -> bool:
    """Cheap check on character counts: can a and b score threshold at all?

    Every content method scores at most 2 * shared / (len(a) + len(b)), where
    shared is the number of characters the two have in common (counted with
    repeats), so pairs below that bound are skipped without computing a
    distance. a and b are the character counts of the two strings.
    """
    total = a.total() + b.total()
    return total > 0 and 2 * (a & b).total() / total >= threshold


def _search_range(
    index: int,
    last: int,
    matches: dict[int, int],
    old_count: int,
    new_count: int,
    width: int,
) -> tuple[int, list[int]]:
    """Where to look for the new line(s) of the old run index..last.

    Returns (high, candidates): high is the last new line of the gap between
    where the nearest matched old lines above and below went (included, for
    the neighbour exception); candidates are the new lines in that gap within
    width of where the run is expected from either neighbour.
    """
    above = next((i for i in range(index - 1, -1, -1) if i in matches), None)
    below = next((i for i in range(last + 1, old_count) if i in matches), None)
    low = matches[above] if above is not None else 0
    high = matches[below] if below is not None else new_count - 1
    expected = []
    if above is not None:
        expected.append(matches[above] + (index - above))
    if below is not None:
        expected.append(matches[below] - (below - index))
    if not expected:  # nothing matched at all: the whole file is the gap
        return high, list(range(low, high + 1))
    near = set()
    for spot in expected:
        near.update(range(max(low, spot - width), min(high, spot + width) + 1))
    return high, sorted(near)


def join_matches(
    old: Sequence[str],
    new: Sequence[str],
    matches: dict[int, int],
    content_sim: ContentSim,
    threshold: float,
    max_lines: int,
) -> dict[int, int]:
    """Return matches plus the merges and splits found among unmatched lines.

    old and new are the sanitized files; matches maps old index -> new index
    after step 5. max_lines is the most lines joined into one (2 or more,
    otherwise nothing is joined).
    """
    if max_lines < 2:
        return dict(matches)
    width = 2 * max_lines
    taken = set(matches.values())
    owner = {j: i for i, j in matches.items()}  # new line -> old line using it
    free_old = [i for i, line in enumerate(old) if line and i not in matches]

    # Each candidate: (score, kind, old lines, new lines, target new line)
    found: list[tuple[float, str, tuple[int, ...], tuple[int, ...], int]] = []

    squashed_new = [_squash([line]) for line in new]
    counts_new = [Counter(line) for line in squashed_new]

    # Merges: runs of 2+ consecutive unmatched old lines (blank lines skipped).
    for start_pos, start in enumerate(free_old):
        run = [start]
        for i in free_old[start_pos + 1 :]:
            if len(run) == max_lines:
                break
            between = range(run[-1] + 1, i)
            if any(old[k] or k in matches for k in between):
                break  # a non-blank or matched line ends the run
            run.append(i)
            _, near = _search_range(start, i, matches, len(old), len(new), width)
            above = _neighbour(old, matches, start, -1)
            below = _neighbour(old, matches, i, +1)
            for j in near:
                if not new[j]:
                    continue
                lines = list(run)
                if j in taken:
                    # Neighbour exception: only the line right next to the run.
                    if owner[j] == above:
                        lines = [above, *run]
                    elif owner[j] == below:
                        lines = [*run, below]
                    else:
                        continue
                joined = _squash([old[k] for k in lines])
                if not _could_reach(Counter(joined), counts_new[j], threshold):
                    continue
                target = squashed_new[j]
                score = content_sim(joined, target)
                if score >= threshold and score > max(
                    content_sim(_squash([old[k]]), target) for k in lines
                ):
                    found.append((score, "merge", tuple(run), (j,), j))

    # Splits: one unmatched old line vs 2+ consecutive unmatched new lines.
    for i in free_old:
        high, near = _search_range(i, i, matches, len(old), len(new), width)
        source = _squash([old[i]])
        source_counts = Counter(source)
        for first in near:
            if not new[first] or first in taken:
                continue
            run = [first]
            for j in range(first + 1, high + 1):
                if len(run) == max_lines or j in taken:
                    break
                if not new[j]:
                    continue
                run.append(j)
                joined_counts = sum((counts_new[k] for k in run), Counter())
                if not _could_reach(source_counts, joined_counts, threshold):
                    continue
                joined = "".join(squashed_new[k] for k in run)
                score = content_sim(source, joined)
                if score >= threshold and score > max(
                    content_sim(source, squashed_new[k]) for k in run
                ):
                    found.append((score, "split", (i,), tuple(run), first))

    # Accept the best first; skip any that clash with one already accepted.
    found.sort(key=lambda f: (-f[0], f[1], f[2], f[3]))
    result = dict(matches)
    used_new = set(taken)
    for _, kind, old_run, new_run, target in found:
        if any(i in result for i in old_run):
            continue
        if kind == "merge":
            if target in used_new and target not in taken:
                continue  # already given to another merge or split
            if target in taken and result.get(owner[target]) != target:
                continue
        elif any(j in used_new for j in new_run):
            continue
        for i in old_run:
            result[i] = target
        used_new.update(new_run)
    return result


def _neighbour(
    old: Sequence[str], matches: dict[int, int], index: int, step: int
) -> int | None:
    """The nearest non-blank old line from index in direction step, if matched."""
    i = index + step
    while 0 <= i < len(old) and not old[i]:
        i += step
    return i if 0 <= i < len(old) and i in matches else None
