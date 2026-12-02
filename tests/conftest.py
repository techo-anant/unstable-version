"""Shared test helpers: tiny git repos built in a temp folder.

Use the `git_repo` fixture: each test gets an empty repo and makes commits
with known content, so it knows exactly which commit did what.
"""

import os
import subprocess

import pytest

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


class GitRepo:
    """A git repo in a temp folder. commit(), merge() etc. return the new hash.

    Commits get dates one minute apart (2026-01-01T00:00, 00:01, ...), so
    their order and dates are known.
    """

    def __init__(self, path):
        self.path = path
        self.path.mkdir(parents=True)
        self._minutes = 0
        self.git("init", "-q", "-b", "main")

    def git(self, *args):
        """Run git in the repo and return its output."""
        stamp = f"2026-01-01T00:{self._minutes:02d}:00"
        env = {**GIT_ENV, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        return subprocess.run(
            ["git", "-c", "commit.gpgsign=false", "-C", str(self.path), *args],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def _commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        self._minutes += 1
        return self.git("rev-parse", "HEAD")

    def write(self, files):
        """Write files: name -> list of lines (written with \\n endings)."""
        for name, lines in files.items():
            path = self.path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("".join(line + "\n" for line in lines))

    def commit(self, message, files=None, delete=(), raw=None):
        """Write `files` (lines) and `raw` (name -> bytes), delete `delete`, commit."""
        self.write(files or {})
        for name, data in (raw or {}).items():
            (self.path / name).write_bytes(data)
        for name in delete:
            (self.path / name).unlink()
        return self._commit(message)

    def rename(self, old, new, message):
        """Rename a file with git mv and commit."""
        self.git("mv", old, new)
        return self._commit(message)

    def branch(self, name):
        self.git("checkout", "-q", "-b", name)

    def checkout(self, name):
        self.git("checkout", "-q", name)

    def merge(self, branch, message):
        """Merge `branch` into the current branch with a merge commit."""
        self.git("merge", "-q", "--no-ff", "-m", message, branch)
        self._minutes += 1
        return self.git("rev-parse", "HEAD")

    def head(self):
        return self.git("rev-parse", "HEAD")


@pytest.fixture
def git_repo(tmp_path):
    """An empty git repo in a temp folder (see GitRepo)."""
    return GitRepo(tmp_path / "repo")
