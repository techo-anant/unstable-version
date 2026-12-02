"""Baseline for comparison: SZZ with git blame, via PyDriller. Owner: C.

For each fix commit, git blame on the version just before the fix: the commit
that last touched each deleted or changed line is the suspected bug-introducing
commit. Runs on exactly the fix commits from fix_finder.find_fix_commits and
keeps only files in fix.files, so both methods see the same input.

What PyDriller's get_commits_last_modified_lines does (version 2.12):
- looks only at the lines the fix deleted (a changed line counts as deleted +
  added), and skips blank and comment lines;
- blames them with `git blame -w` (ignoring whitespace) on the fix's first
  parent (`<fix>^`);
- reports each file by its path after the fix (before it, if the file was deleted).

The only modules allowed to import PyDriller are this one and repo.py.
"""

import csv
from collections.abc import Iterable
from pathlib import Path, PurePath

from pydriller import Git

from linemapper.bug_tracking.models import FixCommit

BASELINE_CSV_COLUMNS = ("fix_hash", "file", "introducing_hash")


def _same_path(a: str | None, b: str) -> bool:
    """True if two repo paths are the same file (ignores / vs \\ differences)."""
    return a is not None and PurePath(a).as_posix() == PurePath(b).as_posix()


def _blame(git: Git, fix: FixCommit) -> dict[str, set[str]]:
    """blame_szz on an already open repo."""
    result: dict[str, set[str]] = {file: set() for file in fix.files}
    if not fix.files:
        return result
    commit = git.get_commit(fix.hash)
    for modified in commit.modified_files:
        file = next(
            (
                f
                for f in fix.files
                if _same_path(modified.new_path, f) or _same_path(modified.old_path, f)
            ),
            None,
        )
        if file is None:
            continue  # not in fix.files: both methods must see the same files
        found = git.get_commits_last_modified_lines(commit, modified)
        for hashes in found.values():  # at most one entry: this file
            result[file].update(hashes)
    return result


def blame_szz(repo_path: str | Path, fix: FixCommit) -> dict[str, set[str]]:
    """file -> hashes of the commits that last touched the lines the fix changed.

    Every file in fix.files is a key, spelled as in fix.files (so it matches
    reports/bugs.csv); an empty set means git blame found nothing for it, e.g.
    the fix only added lines.
    """
    git = Git(str(repo_path))
    try:
        return _blame(git, fix)
    finally:
        git.clear()


def blame_all(
    repo_path: str | Path, fixes: Iterable[FixCommit]
) -> dict[str, dict[str, set[str]]]:
    """blame_szz for every fix, opening the repo once: fix hash -> file -> hashes."""
    git = Git(str(repo_path))
    try:
        return {fix.hash: _blame(git, fix) for fix in fixes}
    finally:
        git.clear()


def write_baseline_csv(
    results: dict[str, dict[str, set[str]]], out: str | Path
) -> Path:
    """Write reports/baseline.csv: one row per (fix_hash, file, introducing_hash).

    results maps fix hash -> blame_szz() output for that fix. A file where git
    blame found nothing gets one row with an empty introducing_hash, so
    read_baseline_csv() gives back exactly what was written (the comparison
    counts those files as "agree" when we found nothing either). Rows are
    sorted, so the file is the same on every run.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = sorted(
        (fix_hash, file, introducing)
        for fix_hash, files in results.items()
        for file, hashes in files.items()
        for introducing in (hashes or {""})
    )
    with out.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(BASELINE_CSV_COLUMNS)
        writer.writerows(rows)
    return out


def read_baseline_csv(path: str | Path) -> dict[str, dict[str, set[str]]]:
    """Read reports/baseline.csv back: fix hash -> file -> introducing hashes.

    A row with an empty introducing_hash means git blame found nothing for
    that file: it reads back as an empty set.
    """
    results: dict[str, dict[str, set[str]]] = {}
    with Path(path).open(newline="") as handle:
        for row in csv.DictReader(handle):
            hashes = results.setdefault(row["fix_hash"], {}).setdefault(
                row["file"], set()
            )
            if row["introducing_hash"]:
                hashes.add(row["introducing_hash"])
    return results
