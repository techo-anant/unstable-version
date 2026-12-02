"""Tests for linemapper.bug_tracking.baseline.

Each test builds a tiny git repo in a temp folder, so we know exactly which
commit introduced which line.
"""

import os
import subprocess

import pytest

from linemapper.bug_tracking.baseline import (
    BASELINE_CSV_COLUMNS,
    blame_all,
    blame_szz,
    write_baseline_csv,
)
from linemapper.bug_tracking.models import FixCommit

ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00",
}


class ToyRepo:
    """A git repo in a temp folder; commit() writes files and returns the hash."""

    def __init__(self, path):
        self.path = path
        self.path.mkdir(parents=True)
        self._git("init", "-q")

    def _git(self, *args):
        return subprocess.run(
            ["git", "-c", "commit.gpgsign=false", "-C", str(self.path), *args],
            env=ENV,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def commit(self, message, files):
        for name, lines in files.items():
            path = self.path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("".join(line + "\n" for line in lines))
        self._git("add", "-A")
        self._git("commit", "-q", "-m", message)
        return self._git("rev-parse", "HEAD")

    def fix(self, message, files, fix_files):
        parent = self._git("rev-parse", "HEAD")
        hash_ = self.commit(message, files)
        return FixCommit(hash_, parent, message, "2026-01-01T00:00:00", fix_files)


A_V1 = [
    "class A {",
    "  int size = 0;",
    "  int div(int x) {",
    "    return x / 0;",
    "  }",
    "}",
]
B_V1 = ["class B {", "  int b = 1;", "}"]


@pytest.fixture
def repo(tmp_path):
    return ToyRepo(tmp_path / "repo")


def test_finds_the_commit_that_introduced_the_buggy_line(repo):
    buggy = repo.commit("add A", {"A.java": A_V1})
    repo.commit("add B", {"B.java": B_V1})
    fixed = A_V1.copy()
    fixed[3] = "    return x / 2;"
    fix = repo.fix("fix division", {"A.java": fixed}, ["A.java"])
    assert blame_szz(repo.path, fix) == {"A.java": {buggy}}


def test_lines_from_different_commits_give_both(repo):
    first = repo.commit("add A", {"A.java": A_V1})
    changed = A_V1.copy()
    changed[1] = "  int size = 10;"
    second = repo.commit("change size", {"A.java": changed})
    fixed = changed.copy()
    fixed[1] = "  int size = 1;"
    fixed[3] = "    return x / 2;"
    fix = repo.fix("fix two bugs", {"A.java": fixed}, ["A.java"])
    assert blame_szz(repo.path, fix) == {"A.java": {first, second}}


def test_only_files_in_fix_files_are_included(repo):
    repo.commit("add A and B", {"A.java": A_V1, "B.java": B_V1})
    fixed_a, fixed_b = A_V1.copy(), B_V1.copy()
    fixed_a[3] = "    return x / 2;"
    fixed_b[1] = "  int b = 2;"
    fix = repo.fix("fix both", {"A.java": fixed_a, "B.java": fixed_b}, ["A.java"])
    assert set(blame_szz(repo.path, fix)) == {"A.java"}


def test_fix_that_only_adds_lines_finds_nothing(repo):
    repo.commit("add A", {"A.java": A_V1})
    added = [*A_V1[:5], "  int zero() { return 0; }", A_V1[5]]
    fix = repo.fix("fix missing method", {"A.java": added}, ["A.java"])
    assert blame_szz(repo.path, fix) == {"A.java": set()}


def test_files_are_keyed_as_in_fix_files(repo):
    buggy = repo.commit("add A", {"src/main/A.java": A_V1})
    fixed = A_V1.copy()
    fixed[3] = "    return x / 2;"
    fix = repo.fix("fix", {"src/main/A.java": fixed}, ["src/main/A.java"])
    assert blame_szz(repo.path, fix) == {"src/main/A.java": {buggy}}


def test_blame_all_matches_blame_szz(repo):
    buggy = repo.commit("add A", {"A.java": A_V1})
    fixed = A_V1.copy()
    fixed[3] = "    return x / 2;"
    fix = repo.fix("fix", {"A.java": fixed}, ["A.java"])
    assert blame_all(repo.path, [fix]) == {fix.hash: {"A.java": {buggy}}}


def test_write_baseline_csv_one_sorted_row_per_commit(tmp_path):
    # C.java: nothing found -> one row with an empty introducing_hash
    results = {
        "f2": {"B.java": {"c3"}},
        "f1": {"A.java": {"c2", "c1"}, "C.java": set()},
    }
    out = write_baseline_csv(results, tmp_path / "reports" / "baseline.csv")
    assert out.read_bytes().decode().splitlines() == [
        ",".join(BASELINE_CSV_COLUMNS),
        "f1,A.java,c1",
        "f1,A.java,c2",
        "f1,C.java,",
        "f2,B.java,c3",
    ]
    assert b"\r" not in out.read_bytes()
