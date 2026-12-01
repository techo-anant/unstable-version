"""Step 2: SimHash fingerprints for the leftover lines. Algorithm side.

Similar lines get fingerprints that differ in only a few bits, so step 3
(candidates.py) can rank candidates cheaply by Hamming distance.
"""

import hashlib
import re
from collections import Counter
from functools import lru_cache

BITS = 64
_TOKEN_RE = re.compile(r"\w+|[^\w\s]")


def tokenize(text: str) -> list[str]:
    """Split text into words and single punctuation marks: foo(x); -> foo ( x ) ;"""
    return _TOKEN_RE.findall(text)


@lru_cache(maxsize=65536)
def _token_hash(token: str) -> int:
    """Stable 64-bit hash of a token (built-in hash() changes between runs)."""
    digest = hashlib.blake2b(token.encode("utf-8"), digest_size=BITS // 8).digest()
    return int.from_bytes(digest, "big")


def simhash(text: str) -> int:
    """64-bit SimHash of a sanitized line; similar text gives close fingerprints.

    Tokens are weighted by how often they appear, and their order is ignored.
    Text with no tokens gives 0.
    """
    weights = [0] * BITS
    for token, count in Counter(tokenize(text)).items():
        token_hash = _token_hash(token)
        for bit in range(BITS):
            weights[bit] += count if (token_hash >> bit) & 1 else -count
    return sum(1 << bit for bit in range(BITS) if weights[bit] > 0)


def hamming_distance(a: int, b: int) -> int:
    """Number of bits that differ between two fingerprints."""
    return (a ^ b).bit_count()
