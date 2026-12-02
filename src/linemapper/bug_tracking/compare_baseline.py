"""Compare our bug-introducing commits with the git-blame baseline. Owner: C.

For each (fix_hash, file), our set is the distinct introducing_hash values in
reports/bugs.csv; the baseline set comes from baseline.blame_szz. Each pair is
put in one of CASES.
"""

from pathlib import Path

CASES = (
    "agree",  # our set == baseline set
    "overlap",  # some commits in common, not all
    "disagree",  # no commits in common
    "ours_only",  # we found something, baseline found nothing
    "baseline_only",  # baseline found something, we found nothing
)


def compare(ours_csv: str | Path, baseline: dict[str, dict[str, set[str]]]) -> dict:
    """Count each case and the agreement % (agree / total).

    baseline maps fix hash -> file -> introducing hashes.
    """
    raise NotImplementedError("C: compare_baseline.compare")
