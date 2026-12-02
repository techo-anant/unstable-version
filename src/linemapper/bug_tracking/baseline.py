"""Baseline for comparison: SZZ with git blame, via PyDriller. Owner: C.

For each fix commit, git blame on the version just before the fix: the commit
that last touched each deleted or changed line is the suspected bug-introducing
commit. Runs on exactly the fix commits from fix_finder.find_fix_commits and
keeps only files in fix.files, so both methods see the same input.

The only modules allowed to import PyDriller are this one and repo.py.
"""

from pathlib import Path

from linemapper.bug_tracking.models import FixCommit

BASELINE_CSV_COLUMNS = ("fix_hash", "file", "introducing_hash")


def blame_szz(repo_path: str | Path, fix: FixCommit) -> dict[str, set[str]]:
    """file -> hashes of the commits that last touched its changed lines."""
    raise NotImplementedError("C: baseline.blame_szz")


def write_baseline_csv(
    results: dict[str, dict[str, set[str]]], out: str | Path
) -> Path:
    """Write reports/baseline.csv: one row per (fix_hash, file, introducing_hash).

    results maps fix hash -> blame_szz() output for that fix.
    """
    raise NotImplementedError("C: baseline.write_baseline_csv")
