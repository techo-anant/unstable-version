"""Step 3: top-k candidate sampling from SimHash distance. Algorithm side.

For each old line the diff left unmatched, keep the k leftover new lines whose
SimHash fingerprints are closest (smallest Hamming distance). Only these
candidates are scored in step 4, which keeps scoring cheap.

k is config.TOP_K, read when the function runs (not frozen at import), so
tuning runs can change config.TOP_K.

Ties are common: repeated lines such as "}" share one fingerprint. They are
broken by how far the new line is from the old line's position, then by index,
so the candidates kept are the ones near where the line used to be.

Indexes are 0-based. Blank lines all have fingerprint 0; whether they take
part is up to the caller (LineMapper).
"""

import heapq
from collections.abc import Mapping

from linemapper import config
from linemapper.mapping.simhash import hamming_distance


def top_k_candidates(
    old_index: int,
    old_fingerprint: int,
    new_fingerprints: Mapping[int, int],
    k: int | None = None,
) -> list[int]:
    """Indexes of the k leftover new lines closest to one old line, best first.

    new_fingerprints maps each leftover new line index to its SimHash.
    k defaults to config.TOP_K. Returns fewer than k if there are fewer lines,
    and an empty list if k <= 0.
    """
    if k is None:
        k = config.TOP_K
    if k <= 0:
        return []
    return heapq.nsmallest(
        k,
        new_fingerprints,
        key=lambda new_index: (
            hamming_distance(old_fingerprint, new_fingerprints[new_index]),
            abs(new_index - old_index),
            new_index,
        ),
    )


def all_candidates(
    old_fingerprints: Mapping[int, int],
    new_fingerprints: Mapping[int, int],
    k: int | None = None,
) -> dict[int, list[int]]:
    """top_k_candidates for every leftover old line: old index -> new indexes."""
    return {
        old_index: top_k_candidates(old_index, fingerprint, new_fingerprints, k)
        for old_index, fingerprint in old_fingerprints.items()
    }
