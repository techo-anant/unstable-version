"""Tests for linemapper.bug_tracking.repo.

Each test builds a tiny git repo (the git_repo fixture in conftest.py).
"""

import pytest

from linemapper import config
from linemapper.bug_tracking.repo import file_at, file_history, open_repo

A_V1 = ["class A {", "", "  int x = 0;", "}"]
A_V2 = ["class A {", "", "  int x = 1;", "}"]


# --- file_at ----------------------------------------------------------------


def test_file_at_reads_lines_at_each_commit(git_repo):
    first = git_repo.commit("add A", {"A.java": A_V1})
    second = git_repo.commit("change A", {"A.java": A_V2})
    assert file_at(git_repo.path, first, "A.java") == A_V1
    assert file_at(git_repo.path, second, "A.java") == A_V2


def test_file_at_reads_like_lm_py(git_repo):
    # Windows endings and a missing final newline, as read_lines() handles them.
    commit = git_repo.commit("add A", raw={"A.java": b"one\r\n\r\n  two  \r\nthree"})
    assert file_at(git_repo.path, commit, "A.java") == ["one", "", "  two  ", "three"]


def test_file_at_missing_file_is_none(git_repo):
    commit = git_repo.commit("add A", {"A.java": A_V1})
    assert file_at(git_repo.path, commit, "B.java") is None


def test_file_at_before_the_file_existed_is_none(git_repo):
    first = git_repo.commit("add A", {"A.java": A_V1})
    git_repo.commit("add B", {"B.java": ["class B {}"]})
    assert file_at(git_repo.path, first, "B.java") is None


def test_file_at_a_folder_is_none(git_repo):
    commit = git_repo.commit("add A", {"src/A.java": A_V1})
    assert file_at(git_repo.path, commit, "src") is None


def test_file_at_subfolder_path(git_repo):
    commit = git_repo.commit("add A", {"src/main/A.java": A_V1})
    assert file_at(git_repo.path, commit, "src/main/A.java") == A_V1


def test_file_at_empty_file(git_repo):
    commit = git_repo.commit("add A", raw={"A.java": b""})
    assert file_at(git_repo.path, commit, "A.java") == []


def test_file_at_returns_a_new_list_each_time(git_repo):
    commit = git_repo.commit("add A", {"A.java": A_V1})
    lines = file_at(git_repo.path, commit, "A.java")
    lines.append("changed by the caller")
    assert file_at(git_repo.path, commit, "A.java") == A_V1


# --- file_history -----------------------------------------------------------


def test_history_is_newest_first(git_repo):
    first = git_repo.commit("add A", {"A.java": A_V1})
    second = git_repo.commit("change A", {"A.java": A_V2})
    third = git_repo.commit("change A back", {"A.java": A_V1})
    history = file_history(git_repo.path, "A.java", third)
    assert [h for h, _, _ in history] == [third, second, first]


def test_history_has_dates_and_paths(git_repo):
    first = git_repo.commit("add A", {"A.java": A_V1})
    [(commit, date, path)] = file_history(git_repo.path, "A.java", first)
    assert commit == first
    assert date.startswith("2026-01-01T00:00:00")
    assert path == "A.java"


def test_history_skips_commits_that_did_not_change_the_file(git_repo):
    first = git_repo.commit("add A", {"A.java": A_V1})
    git_repo.commit("add B", {"B.java": ["class B {}"]})
    third = git_repo.commit("change A", {"A.java": A_V2})
    assert [h for h, _, _ in file_history(git_repo.path, "A.java", third)] == [
        third,
        first,
    ]


def test_history_stops_at_until_hash(git_repo):
    first = git_repo.commit("add A", {"A.java": A_V1})
    second = git_repo.commit("change A", {"A.java": A_V2})
    git_repo.commit("change A back", {"A.java": A_V1})
    assert [h for h, _, _ in file_history(git_repo.path, "A.java", second)] == [
        second,
        first,
    ]


def test_history_from_a_commit_that_did_not_change_the_file(git_repo):
    first = git_repo.commit("add A", {"A.java": A_V1})
    later = git_repo.commit("add B", {"B.java": ["class B {}"]})
    assert [h for h, _, _ in file_history(git_repo.path, "A.java", later)] == [first]


def test_history_follows_renames(git_repo):
    first = git_repo.commit("add Old", {"Old.java": A_V1})
    second = git_repo.commit("change Old", {"Old.java": A_V2})
    renamed = git_repo.rename("Old.java", "New.java", "rename Old to New")
    history = file_history(git_repo.path, "New.java", renamed)
    assert history == [
        (renamed, history[0][1], "New.java"),
        (second, history[1][1], "Old.java"),
        (first, history[2][1], "Old.java"),
    ]


def test_history_path_works_with_file_at(git_repo):
    git_repo.commit("add Old", {"Old.java": A_V1})
    renamed = git_repo.rename("Old.java", "New.java", "rename Old to New")
    for commit, _, path in file_history(git_repo.path, "New.java", renamed):
        assert file_at(git_repo.path, commit, path) == A_V1


def test_history_is_capped_by_config(git_repo, monkeypatch):
    for i in range(5):
        last = git_repo.commit(f"change {i}", {"A.java": [f"x = {i};"]})
    monkeypatch.setattr(config, "MAX_HISTORY_DEPTH", 3)
    assert len(file_history(git_repo.path, "A.java", last)) == 3


def test_history_of_unknown_file_is_empty(git_repo):
    commit = git_repo.commit("add A", {"A.java": A_V1})
    assert file_history(git_repo.path, "Nope.java", commit) == []


# --- open_repo --------------------------------------------------------------


def test_open_repo_local_path(git_repo):
    git_repo.commit("add A", {"A.java": A_V1})
    assert open_repo(str(git_repo.path)) == git_repo.path.resolve()


def test_open_repo_folder_that_is_not_a_repo(tmp_path):
    folder = tmp_path / "plain"
    folder.mkdir()
    with pytest.raises(ValueError, match="not a git repository"):
        open_repo(str(folder))


def test_open_repo_clones_a_url_into_raw_data(git_repo, tmp_path, monkeypatch):
    commit = git_repo.commit("add A", {"A.java": A_V1})
    monkeypatch.setattr(config, "RAW_DATA_DIR", tmp_path / "raw")
    url = git_repo.path.resolve().as_uri() + "/"  # file:///.../repo/
    cloned = open_repo(url)
    assert cloned == (tmp_path / "raw" / "repo").resolve()
    assert file_at(cloned, commit, "A.java") == A_V1


def test_open_repo_reuses_an_existing_clone(git_repo, tmp_path, monkeypatch):
    git_repo.commit("add A", {"A.java": A_V1})
    monkeypatch.setattr(config, "RAW_DATA_DIR", tmp_path / "raw")
    url = git_repo.path.resolve().as_uri()
    first = open_repo(url)
    marker = first / "marker.txt"
    marker.write_text("kept")  # a fresh clone would not have this
    assert open_repo(url) == first
    assert marker.exists()


def test_open_repo_strips_dot_git_from_the_folder_name(git_repo, tmp_path, monkeypatch):
    git_repo.commit("add A", {"A.java": A_V1})
    bare = tmp_path / "project.git"
    git_repo.git("clone", "-q", "--bare", str(git_repo.path), str(bare))
    monkeypatch.setattr(config, "RAW_DATA_DIR", tmp_path / "raw")
    assert open_repo(bare.as_uri()).name == "project"
