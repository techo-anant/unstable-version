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

Every config value is read when map() runs (not frozen at import), so tuning
runs can change config between calls.

Inside, all indexes are 0-based; they become 1-based only in the output.
"""

from collections.abc import Sequence

from linemapper import config
from linemapper.mapping.candidates import all_candidates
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
        """Run steps 0-5 and return 1-based (old_line, new_line) pairs."""
        # Step 0: sanitize. Never adds or removes lines, so indexes stay valid.
        old = sanitize(self.old_lines)
        new = sanitize(self.new_lines)

        # Step 1: exact, order-preserving matches.
        matches: dict[int, int] = dict(find_unchanged_pairs(old, new))
        used_new = set(matches.values())

        # Steps 2-5 only look at leftover lines. Blank leftovers all have
        # fingerprint 0, so SimHash can't tell them apart: they stay unmapped.
        old_fps = {
            i: simhash(line) for i, line in enumerate(old) if i not in matches and line
        }
        new_fps = {
            j: simhash(line) for j, line in enumerate(new) if j not in used_new and line
        }
        if old_fps and new_fps:
            matches.update(self._fuzzy_matches(old, new, old_fps, new_fps))

        return [
            (i + 1, matches[i] + 1 if i in matches else DELETED)
            for i in range(len(old))
        ]

    def _fuzzy_matches(
        self,
        old: list[str],
        new: list[str],
        old_fps: dict[int, int],
        new_fps: dict[int, int],
    ) -> dict[int, int]:
        """Steps 3-5: shortlist, score, then accept the best non-clashing pairs.

        All candidate pairs scoring at least THRESHOLD are accepted from the
        highest score down, skipping any whose old or new line is already
        taken, so no new line is ever used twice.
        """
        # Step 3: top-k shortlist by SimHash distance.
        candidates = all_candidates(old_fps, new_fps)

        # Step 4: combined score for every shortlisted pair.
        window = config.CONTEXT_WINDOW
        content_weight = config.CONTENT_WEIGHT
        context_weight = config.CONTEXT_WEIGHT
        threshold = config.THRESHOLD
        new_contexts: dict[int, list[str]] = {}

        scored: list[tuple[float, int, int]] = []
        for i, new_indexes in candidates.items():
            old_context = context_lines(old, i, window)
            for j in new_indexes:
                if j not in new_contexts:
                    new_contexts[j] = context_lines(new, j, window)
                score = content_weight * self.content_sim(
                    old[i], new[j]
                ) + context_weight * self.context_sim(old_context, new_contexts[j])
                if score >= threshold:
                    scored.append((score, i, j))

        # Step 5: best score first; ties go to the pair closest in position,
        # then to the earlier lines, so results are the same on every run.
        scored.sort(key=lambda s: (-s[0], abs(s[1] - s[2]), s[1], s[2]))
        accepted: dict[int, int] = {}
        taken_new: set[int] = set()
        for _, i, j in scored:
            if i not in accepted and j not in taken_new:
                accepted[i] = j
                taken_new.add(j)
        return accepted
