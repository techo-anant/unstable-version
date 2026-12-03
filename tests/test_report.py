"""Tests for bug_tracking.report and scripts/find_bug_introducing.py."""

import csv
import runpy
import sys
from pathlib import Path

import pytest

from linemapper.bug_tracking.compare_baseline import read_ours
from linemapper.bug_tracking.models import BugResult
from linemapper.bug_tracking.report import BUGS_CSV_COLUMNS, write_bugs_csv

SCRIPT = Path(__file__).parents[1] / "scripts" / "find_bug_introducing.py"

TRACED = BugResult("f1", "src/A.java", 3, "int x = 0;", "c1", "2026-01-01T00:01", 2)
UNTRACED = BugResult("f1", "src/A.java", 7, "return x;", None, None, 0)
OTHER_FIX = BugResult("f2", "B.java", 1, "class B {}", "c2", "2026-01-01T00:02", 1)
FIX_DATES = {"f1": "2026-01-01T00:05", "f2": "2026-01-01T00:06"}


def read_rows(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


# --- write_bugs_csv ---------------------------------------------------------


def test_header_is_the_agreed_columns(tmp_path):
    out = write_bugs_csv([], FIX_DATES, tmp_path / "bugs.csv")
    assert out.read_text(encoding="utf-8") == ",".join(BUGS_CSV_COLUMNS) + "\n"


def test_one_row_per_result_in_order(tmp_path):
    out = write_bugs_csv([TRACED, UNTRACED, OTHER_FIX], FIX_DATES, tmp_path / "b.csv")
    rows = read_rows(out)
    assert [(r["fix_hash"], r["line_no"]) for r in rows] == [
        ("f1", "3"),
        ("f1", "7"),
        ("f2", "1"),
    ]
    assert rows[0] == {
        "fix_hash": "f1",
        "fix_date": "2026-01-01T00:05",
        "file": "src/A.java",
        "line_no": "3",
        "text": "int x = 0;",
        "introducing_hash": "c1",
        "introducing_date": "2026-01-01T00:01",
        "steps_back": "2",
    }


def test_untraced_line_has_empty_cells(tmp_path):
    [row] = read_rows(write_bugs_csv([UNTRACED], FIX_DATES, tmp_path / "bugs.csv"))
    assert row["introducing_hash"] == ""
    assert row["introducing_date"] == ""
    assert row["steps_back"] == "0"


def test_text_with_commas_quotes_and_non_ascii_survives(tmp_path):
    text = '  s = "a, b"; // café — ünïcode'
    line = BugResult("f1", "A.java", 1, text, "c1", "2026-01-01", 1)
    [row] = read_rows(write_bugs_csv([line], FIX_DATES, tmp_path / "bugs.csv"))
    assert row["text"] == text


def test_creates_the_folder_and_uses_unix_newlines(tmp_path):
    out = write_bugs_csv([TRACED], FIX_DATES, tmp_path / "new" / "dir" / "bugs.csv")
    assert out == tmp_path / "new" / "dir" / "bugs.csv"
    assert b"\r" not in out.read_bytes()


def test_compare_baseline_can_read_it(tmp_path):
    out = write_bugs_csv([TRACED, UNTRACED, OTHER_FIX], FIX_DATES, tmp_path / "b.csv")
    ours, lines = read_ours(out)
    # The untraced line adds no hash but its line number is still listed.
    assert ours == {"f1": {"src/A.java": {"c1"}}, "f2": {"B.java": {"c2"}}}
    assert lines == {("f1", "src/A.java"): [3, 7], ("f2", "B.java"): [1]}


# --- scripts/find_bug_introducing.py ----------------------------------------


def run_script(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["find_bug_introducing.py", *map(str, args)])
    runpy.run_path(str(SCRIPT), run_name="__main__")


CLASS_V1 = ["class A {", "  int size() {", "    return 0;", "  }", "}"]
CLASS_V2 = [
    "class A {",
    "  int size() {",
    "    int total = items.length - 1;",
    "    return total;",
    "  }",
    "}",
]
CLASS_FIXED = [
    "class A {",
    "  int size() {",
    "    int total = items.length;",
    "    return total;",
    "  }",
    "}",
]


@pytest.fixture
def buggy_repo(git_repo):
    """add A -> introduce the bug -> unrelated commit -> fix it."""
    git_repo.commit("add A", {"A.java": CLASS_V1})
    introducing = git_repo.commit("count items", {"A.java": CLASS_V2})
    git_repo.commit("add notes", {"notes.txt": ["hello"]})
    fix = git_repo.commit("fix off-by-one in size", {"A.java": CLASS_FIXED})
    return git_repo, introducing, fix


def test_script_finds_the_introducing_commit(buggy_repo, tmp_path, monkeypatch, capsys):
    repo, introducing, fix = buggy_repo
    out = tmp_path / "reports" / "bugs.csv"
    run_script(monkeypatch, repo.path, "--out", out)
    [row] = read_rows(out)
    assert row["fix_hash"] == fix
    assert row["file"] == "A.java"
    assert row["line_no"] == "3"
    assert row["text"] == "    int total = items.length - 1;"
    assert row["introducing_hash"] == introducing
    assert row["fix_date"].startswith("2026-01-01T00:03")
    printed = capsys.readouterr().out
    assert "buggy lines        1" in printed
    assert "traced             1" in printed


def test_script_limit_keeps_the_oldest_fixes(buggy_repo, tmp_path, monkeypatch):
    repo, _, first_fix = buggy_repo
    repo.commit("fix size again", {"A.java": [*CLASS_FIXED[:3], "    return 0;", "}"]})
    out = tmp_path / "bugs.csv"
    run_script(monkeypatch, repo.path, "--limit", 1, "--out", out)
    assert {row["fix_hash"] for row in read_rows(out)} == {first_fix}


def test_script_fix_that_deletes_a_file(git_repo, tmp_path, monkeypatch):
    added = git_repo.commit("add Old", {"Old.java": ["class Old {", "  int x;", "}"]})
    git_repo.commit("add A", {"A.java": CLASS_V1})
    fix = git_repo.commit("fix: remove broken Old", delete=["Old.java"])
    out = tmp_path / "bugs.csv"
    run_script(monkeypatch, git_repo.path, "--out", out)
    rows = read_rows(out)
    assert [r["line_no"] for r in rows] == ["1", "2", "3"]
    assert {(r["fix_hash"], r["file"], r["introducing_hash"]) for r in rows} == {
        (fix, "Old.java", added)
    }


def test_script_fix_that_only_adds_a_file_has_no_rows(git_repo, tmp_path, monkeypatch):
    git_repo.commit("add A", {"A.java": CLASS_V1})
    git_repo.commit("fix: add missing B", {"B.java": ["class B {}"]})
    out = tmp_path / "bugs.csv"
    run_script(monkeypatch, git_repo.path, "--out", out)
    assert read_rows(out) == []


def test_script_rejects_a_folder_that_is_not_a_repo(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit) as exit_info:
        run_script(monkeypatch, tmp_path, "--out", tmp_path / "bugs.csv")
    assert exit_info.value.code == 1
    assert "not a git repository" in capsys.readouterr().err


def test_script_rejects_a_limit_below_one(git_repo, monkeypatch):
    with pytest.raises(SystemExit) as exit_info:
        run_script(monkeypatch, git_repo.path, "--limit", 0)
    assert exit_info.value.code == 2
