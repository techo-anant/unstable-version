"""Git access through PyDriller: open a repo, read files, walk history.

The only modules allowed to import PyDriller are this one and baseline.py.
"""

from pathlib import Path


def open_repo(path_or_url: str) -> Path:
    """Clone a repo URL into data/raw/ (or use a local path); return its folder."""
    raise NotImplementedError("repo.open_repo is not implemented yet")


def file_at(repo_path: str | Path, commit_hash: str, file: str) -> list[str] | None:
    """Lines of a file at a commit (read like lm.py), or None if it doesn't exist."""
    raise NotImplementedError("repo.file_at is not implemented yet")


def file_history(
    repo_path: str | Path, file: str, until_hash: str
) -> list[tuple[str, str]]:
    """(commit hash, ISO date) of every commit that changed the file, newest first,
    up to and including until_hash. At most config.MAX_HISTORY_DEPTH commits."""
    raise NotImplementedError("repo.file_history is not implemented yet")
