"""The LineMapper class: runs the full mapping pipeline. Algorithm side.

Contract with the system (see docs/reference/architecture.md):

    LineMapper(old_lines, new_lines).map() -> list[tuple[int, int]]

- old_lines, new_lines: one string per line, newline removed, nothing else
  cleaned. Blank lines are "".
- Optional keyword args content="...", context="..." pick the similarity
  methods by name (see mapping/similarity.py). They default to
  config.CONTENT_METHOD / config.CONTEXT_METHOD, so the CLI never passes them.
- Returns one (old_line, new_line) pair for EVERY line of old_lines.
  Line numbers start at 1. new_line is -1 if the line was deleted.
  A new line is used by at most one old line, except when several old lines
  were merged into one (step 6): then they all map to that new line.

Every config value is read when map() runs (not frozen at import), so tuning
runs can change config between calls.

Inside, all indexes are 0-based; they become 1-based only in the output.
"""

from collections.abc import Sequence
from typing import NamedTuple

from linemapper import config
from linemapper.mapping.candidates import all_candidates
from linemapper.mapping.join_lines import ContentSim, join_matches
from linemapper.mapping.sanitize import sanitize
from linemapper.mapping.simhash import simhash
from linemapper.mapping.similarity import CONTENT, CONTEXT, context_lines
from linemapper.mapping.unix_diff import find_unchanged_pairs

DELETED = -1


def _pick(table: dict, name: str, kind: str):
    """Look up a similarity method by name, with a clear error if it's unknown."""
    try:
        return table[name]
    except KeyError:
        raise ValueError(
            f"unknown {kind} method {name!r}; choose one of {sorted(table)}"
        ) from None


class LineMapper:
    """Map each line of an old file version to its line in the new version."""

    def __init__(
        self,
        old_lines: Sequence[str],
        new_lines: Sequence[str],
        content: str | None = None,
        context: str | None = None,
    ) -> None:
        self.old_lines = list(old_lines)
        self.new_lines = list(new_lines)
        self.content_name = content if content is not None else config.CONTENT_METHOD
        self.context_name = context if context is not None else config.CONTEXT_METHOD
        self.content_sim = _pick(CONTENT, self.content_name, "content")
        self.context_sim = _pick(CONTEXT, self.context_name, "context")

    def map(self) -> list[tuple[int, int]]:
        """Run steps 0-6 and return 1-based (old_line, new_line) pairs."""
        return choose_pairs(
            self.score_pairs(),
            config.CONTENT_WEIGHT,
            config.CONTEXT_WEIGHT,
            config.THRESHOLD,
        )

    def score_pairs(self) -> "ScoredPairs":
        """Steps 0-4: exact matches, then raw scores for every shortlisted pair.

        Nothing here depends on the weights or thresholds, so tuning can score
        once and try many weights and thresholds with choose_pairs().
        """
        # Step 0: sanitize. Never adds or removes lines, so indexes stay valid.
        old = sanitize(self.old_lines)
        new = sanitize(self.new_lines)

        # Step 1: exact, order-preserving matches.
        exact: dict[int, int] = dict(find_unchanged_pairs(old, new))
        used_new = set(exact.values())

        # Steps 2-4 only look at leftover lines. Blank leftovers all have
        # fingerprint 0, so SimHash can't tell them apart: they stay unmapped.
        old_fps = {
            i: simhash(line) for i, line in enumerate(old) if i not in exact and line
        }
        new_fps = {
            j: simhash(line) for j, line in enumerate(new) if j not in used_new and line
        }
        scores: list[tuple[int, int, float, float]] = []
        if old_fps and new_fps:
            # Step 3: top-k shortlist by SimHash distance.
            candidates = all_candidates(old_fps, new_fps)

            # Step 4: content and context score for every shortlisted pair.
            window = config.CONTEXT_WINDOW
            new_contexts: dict[int, list[str]] = {}
            for i, new_indexes in candidates.items():
                old_context = context_lines(old, i, window)
                for j in new_indexes:
                    if j not in new_contexts:
                        new_contexts[j] = context_lines(new, j, window)
                    scores.append(
                        (
                            i,
                            j,
                            self.content_sim(old[i], new[j]),
                            self.context_sim(old_context, new_contexts[j]),
                        )
                    )
        return ScoredPairs(len(old), exact, scores, old, new, self.content_sim)


class ScoredPairs(NamedTuple):
    """What score_pairs() found, before weights and thresholds are applied.

    Indexes are 0-based. scores holds (old, new, content_sim, context_sim)
    for every shortlisted pair of leftover lines. old and new are the
    sanitized files and content_sim the content method, for step 6.
    """

    old_count: int
    exact: dict[int, int]
    scores: list[tuple[int, int, float, float]]
    old: list[str]
    new: list[str]
    content_sim: ContentSim


def choose_pairs(
    scored: ScoredPairs,
    content_weight: float,
    context_weight: float,
    threshold: float,
    join_threshold: float | None = None,
    max_join_lines: int | None = None,
) -> list[tuple[int, int]]:
    """Steps 5-6: accept the best pairs, then merges and splits; 1-based pairs.

    Step 5: all shortlisted pairs whose combined score reaches threshold are
    accepted from the highest score down, skipping any whose old or new line
    is already taken, so no new line is used twice. Ties go to the pair
    closest in position, then to the earlier lines, so results are the same
    on every run.

    Step 6 (mapping/join_lines.py): among the lines still unmatched, find old
    lines merged into one new line and old lines split into several.
    join_threshold and max_join_lines default to config.JOIN_THRESHOLD and
    config.MAX_JOIN_LINES, read on every call.
    """
    if join_threshold is None:
        join_threshold = config.JOIN_THRESHOLD
    if max_join_lines is None:
        max_join_lines = config.MAX_JOIN_LINES
    combined = [
        (content_weight * content + context_weight * context, i, j)
        for i, j, content, context in scored.scores
    ]
    combined = [s for s in combined if s[0] >= threshold]
    combined.sort(key=lambda s: (-s[0], abs(s[1] - s[2]), s[1], s[2]))

    matches = dict(scored.exact)
    taken_new = set(matches.values())
    for _, i, j in combined:
        if i not in matches and j not in taken_new:
            matches[i] = j
            taken_new.add(j)

    matches = join_matches(
        scored.old,
        scored.new,
        matches,
        scored.content_sim,
        join_threshold,
        max_join_lines,
    )
    return [
        (i + 1, matches[i] + 1 if i in matches else DELETED)
        for i in range(scored.old_count)
    ]
