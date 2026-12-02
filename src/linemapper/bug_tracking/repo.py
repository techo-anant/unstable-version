"""Git access through PyDriller: open a repo, read files, walk history. Owner: A.

The only modules allowed to import PyDriller are this one and baseline.py.
PyDriller is not a dependency yet: it is added in its own pull request once the
team agrees (`uv add pydriller`).
"""

from pathlib import Path


def open_repo(path_or_url: str) -> Path:
    """Clone a repo URL into data/raw/ (or use a local path); return its folder."""
    raise NotImplementedError("A: repo.open_repo")


def file_at(repo_path: str | Path, commit_hash: str, file: str) -> list[str] | None:
    """Lines of a file at a commit (read like lm.py), or None if it doesn't exist."""
    raise NotImplementedError("A: repo.file_at")


def file_history(
    repo_path: str | Path, file: str, until_hash: str
) -> list[tuple[str, str]]:
    """(commit hash, ISO date) of every commit that changed the file, newest first,
    up to and including until_hash. At most config.MAX_HISTORY_DEPTH commits."""
    raise NotImplementedError("A: repo.file_history")
