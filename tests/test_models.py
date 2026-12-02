"""Tests for linemapper.bug_tracking.models."""

from linemapper.bug_tracking.models import BuggyLine, BugResult, FixCommit


def test_fix_commit_files_default_to_a_new_empty_list():
    a = FixCommit("h1", "p1", "fix npe", "2026-01-01T00:00:00")
    b = FixCommit("h2", "p2", "fix typo", "2026-01-02T00:00:00")
    a.files.append("A.java")
    assert b.files == []


def test_bug_result_can_be_untraced():
    result = BugResult("h1", "A.java", 3, "x = 1;", None, None, 0)
    assert result.introducing_hash is None


def test_buggy_line_fields():
    line = BuggyLine(fix_hash="h1", file="A.java", line_no=1, text="int a;")
    assert (line.fix_hash, line.file, line.line_no, line.text) == (
        "h1",
        "A.java",
        1,
        "int a;",
    )
