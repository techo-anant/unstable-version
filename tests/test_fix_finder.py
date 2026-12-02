"""Tests for linemapper.bug_tracking.fix_finder.

Each test builds a tiny git repo (the git_repo fixture in conftest.py).
"""

import pytest

from linemapper import config
from linemapper.bug_tracking.fix_finder import find_fix_commits, is_fix_message

A = ["class A {", "  int x = 0;", "}"]
A_FIXED = ["class A {", "  int x = 1;", "}"]


def hashes(fixes):
    return [fix.hash for fix in fixes]


# --- is_fix_message ---------------------------------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "fix null pointer",
        "Fix crash",
        "FIX: overflow",
        "fixes the parser",
        "fixed typo in loop",
        "bug in sort",
        "Bugs in the cache",
        "remove defect in login",
        "update parser, closes #12",
        "Resolves #7",
        "parser: Fixes #3",
        "bugfix for #9",
    ],
)
def test_fix_messages_match(message):
    assert is_fix_message(message)


@pytest.mark.parametrize(
    "message",
    [
        "add login page",
        "add prefix to names",
        "more debug logging",
        "refactor parser",
        "",
    ],
)
def test_other_messages_do_not_match(message):
    assert not is_fix_message(message)


def test_keywords_come_from_config(monkeypatch):
    monkeypatch.setattr(config, "BUG_KEYWORDS", ("oops",))
    assert is_fix_message("Oops, wrong sign")
    assert not is_fix_message("fix wrong sign")


# --- find_fix_commits: which commits are kept -------------------------------


def test_keeps_a_fix_commit(git_repo):
    first = git_repo.commit("add A", {"A.java": A})
    fix = git_repo.commit("fix x", {"A.java": A_FIXED})
    [found] = find_fix_commits(git_repo.path)
    assert found.hash == fix
    assert found.parent_hash == first
    assert found.message == "fix x"
    assert found.files == ["A.java"]


def test_date_is_iso_committer_date(git_repo):
    git_repo.commit("add A", {"A.java": A})
    git_repo.commit("fix x", {"A.java": A_FIXED})  # the second commit: minute 01
    [found] = find_fix_commits(git_repo.path)
    assert found.date.startswith("2026-01-01T00:01:00")


def test_skips_commits_without_a_keyword(git_repo):
    git_repo.commit("add A", {"A.java": A})
    git_repo.commit("change x", {"A.java": A_FIXED})
    assert find_fix_commits(git_repo.path) == []


def test_skips_the_first_commit_even_with_a_keyword(git_repo):
    # Nothing before it to compare with.
    git_repo.commit("fix: initial import", {"A.java": A})
    assert find_fix_commits(git_repo.path) == []


def test_skips_merge_commits(git_repo):
    git_repo.commit("add A", {"A.java": A})
    git_repo.branch("topic")
    on_branch = git_repo.commit("fix x on a branch", {"A.java": A_FIXED})
    git_repo.checkout("main")
    git_repo.commit("add B", {"B.java": ["class B {}"]})
    git_repo.merge("topic", "Merge fix for bug 12")
    assert hashes(find_fix_commits(git_repo.path)) == [on_branch]


def test_skips_fixes_that_change_no_code(git_repo):
    git_repo.commit("add A", {"A.java": A, "README.md": ["hi"]})
    git_repo.commit("fix typo in readme", {"README.md": ["hello"]})
    assert find_fix_commits(git_repo.path) == []


def test_lists_only_code_files(git_repo):
    git_repo.commit("add files", {"A.java": A, "README.md": ["hi"]})
    git_repo.commit("fix x", {"A.java": A_FIXED, "README.md": ["hello"]})
    [found] = find_fix_commits(git_repo.path)
    assert found.files == ["A.java"]


def test_files_use_forward_slashes(git_repo):
    git_repo.commit("add A", {"src/main/A.java": A})
    git_repo.commit("fix x", {"src/main/A.java": A_FIXED})
    [found] = find_fix_commits(git_repo.path)
    assert found.files == ["src/main/A.java"]


def test_deleted_code_file_counts(git_repo):
    git_repo.commit("add A and B", {"A.java": A, "B.java": ["class B {}"]})
    git_repo.commit("fix: remove broken B", delete=["B.java"])
    [found] = find_fix_commits(git_repo.path)
    assert found.files == ["B.java"]


def test_skips_fixes_touching_too_many_code_files(git_repo, monkeypatch):
    monkeypatch.setattr(config, "MAX_FILES_PER_FIX", 2)
    files = {f"F{i}.java": A for i in range(3)}
    git_repo.commit("add files", files)
    git_repo.commit("fix x everywhere", {name: A_FIXED for name in files})
    assert find_fix_commits(git_repo.path) == []


def test_limit_counts_only_code_files(git_repo, monkeypatch):
    monkeypatch.setattr(config, "MAX_FILES_PER_FIX", 1)
    docs = {f"doc{i}.md": ["x"] for i in range(5)}
    git_repo.commit("add files", {"A.java": A, **docs})
    git_repo.commit("fix x and docs", {"A.java": A_FIXED, **{d: ["y"] for d in docs}})
    [found] = find_fix_commits(git_repo.path)
    assert found.files == ["A.java"]


def test_exactly_the_limit_is_kept(git_repo, monkeypatch):
    monkeypatch.setattr(config, "MAX_FILES_PER_FIX", 2)
    files = {"A.java": A, "B.java": A}
    git_repo.commit("add files", files)
    git_repo.commit("fix x", {name: A_FIXED for name in files})
    assert len(find_fix_commits(git_repo.path)) == 1


def test_code_extensions_come_from_config(git_repo, monkeypatch):
    monkeypatch.setattr(config, "CODE_EXTENSIONS", (".py",))
    git_repo.commit("add files", {"A.java": A, "a.py": ["x = 0"]})
    git_repo.commit("fix x", {"A.java": A_FIXED, "a.py": ["x = 1"]})
    [found] = find_fix_commits(git_repo.path)
    assert found.files == ["a.py"]


def test_fixes_come_oldest_first(git_repo):
    git_repo.commit("add A", {"A.java": A})
    first = git_repo.commit("fix x", {"A.java": A_FIXED})
    second = git_repo.commit("fix x again", {"A.java": A})
    assert hashes(find_fix_commits(git_repo.path)) == [first, second]
