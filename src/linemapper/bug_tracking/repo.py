"""Git access through PyDriller: open a repo, read files, walk history.

The only modules allowed to import PyDriller are this one and baseline.py.

Paths inside a repo are spelled with "/" (as git does), on every OS.
"""

import subprocess
from functools import lru_cache
from pathlib import Path, PurePath

from pydriller import Git

from linemapper import config
from linemapper.preprocessing.read import split_lines


def _run_git(repo_path: str | Path | None, *args: str) -> str:
    """Run a git command and return its output (raises on failure)."""
    command = ["git"] if repo_path is None else ["git", "-C", str(repo_path)]
    return subprocess.run(
        [*command, *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stdout


def _is_git_repo(path: Path) -> bool:
    try:
        _run_git(path, "rev-parse", "--git-dir")
    except subprocess.CalledProcessError:
        return False
    return True


def _repo_name(url: str) -> str:
    """Folder name for a clone: the last part of the URL, without .git."""
    name = url.rstrip("/").replace("\\", "/").rsplit("/", 1)[-1].rsplit(":", 1)[-1]
    return name.removesuffix(".git") or "repo"


def open_repo(path_or_url: str) -> Path:
    """Clone a repo URL into data/raw/ (or use a local path); return its folder.

    A local folder is used as it is and must be a git repo. Anything else is
    treated as a URL and cloned into config.RAW_DATA_DIR/<repo name>; if that
    folder already exists, the earlier clone is reused.
    """
    local = Path(path_or_url)
    if local.is_dir():
        if not _is_git_repo(local):
            raise ValueError(f"not a git repository: {local}")
        return local.resolve()

    target = Path(config.RAW_DATA_DIR) / _repo_name(path_or_url)
    if target.is_dir():
        if not _is_git_repo(target):
            raise ValueError(f"{target} exists but is not a git repository")
        return target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    _run_git(None, "clone", "--quiet", path_or_url, str(target))
    return target.resolve()


@lru_cache(maxsize=4096)
def _file_at_cached(
    repo_path: str, commit_hash: str, file: str
) -> tuple[str, ...] | None:
    git = Git(repo_path)
    try:
        tree = git.repo.commit(commit_hash).tree
        try:
            blob = tree / PurePath(file).as_posix()
        except KeyError:
            return None
        if blob.type != "blob":
            return None
        text = blob.data_stream.read().decode("utf-8", errors="replace")
    finally:
        git.clear()
    return tuple(split_lines(text))


def file_at(repo_path: str | Path, commit_hash: str, file: str) -> list[str] | None:
    """Lines of a file at a commit (read like lm.py), or None if it doesn't exist.

    Results are cached by (repo, commit, file); each call returns a new list.
    """
    lines = _file_at_cached(str(Path(repo_path).resolve()), commit_hash, file)
    return None if lines is None else list(lines)


# Starts each commit's header line in `git log` output, so headers can't be
# mistaken for file names. git writes %x00 as a NUL byte (a NUL can't be put in
# a command-line argument itself).
_HEADER = "\x00commit "
_HEADER_FORMAT = "%x00commit "


def file_history(
    repo_path: str | Path, file: str, until_hash: str
) -> list[tuple[str, str, str]]:
    """Every commit that changed the file, newest first, up to and including until_hash.

    Returns (commit hash, ISO committer date, the file's path in that commit).
    Renames are followed (git log --follow), so older entries can have an older
    path: pass that path to file_at() for that commit. At most
    config.MAX_HISTORY_DEPTH commits.
    """
    output = _run_git(
        repo_path,
        "-c",
        "core.quotepath=off",  # print non-ASCII file names as they are
        "log",
        "--follow",
        "--name-only",
        f"-n{config.MAX_HISTORY_DEPTH}",
        f"--format={_HEADER_FORMAT}%H %cI",
        until_hash,
        "--",
        PurePath(file).as_posix(),
    )
    history: list[tuple[str, str, str]] = []
    for block in output.split(_HEADER)[1:]:
        header, *names = [line for line in block.splitlines() if line.strip()]
        commit_hash, date = header.split(" ", 1)
        path = names[-1] if names else PurePath(file).as_posix()
        history.append((commit_hash, date, path))
    return history
