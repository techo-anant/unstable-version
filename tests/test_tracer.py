"""Tests for linemapper.bug_tracking.tracer.

Each test builds a tiny git repo (the git_repo fixture in conftest.py) with known
commits, and checks the traced commit is the known bug-introducing one.
"""

from linemapper import config
from linemapper.bug_tracking.models import BuggyLine
from linemapper.bug_tracking.tracer import trace

BUGGY = "        int c = a / b;"
FIXED = "        int c = b == 0 ? 0 : a / b;"


def code(*body):
    """A small Java file with the given lines inside a method."""
    return ["public class A {", "    void run() {", *body, "    }", "}"]


def date_of(git_repo, commit):
    return git_repo.git("show", "-s", "--format=%cI", commit)


def test_traces_back_past_an_unrelated_change(git_repo):
    git_repo.commit(
        "create A", {"A.java": code("        int a = 1;", "        int b = 2;")}
    )
    buggy = git_repo.commit(
        "add c", {"A.java": code("        int a = 1;", "        int b = 2;", BUGGY)}
    )
    git_repo.commit(
        "change a", {"A.java": code("        int a = 10;", "        int b = 2;", BUGGY)}
    )
    fix = git_repo.commit(
        "fix bug: divide by zero",
        {"A.java": code("        int a = 10;", "        int b = 2;", FIXED)},
    )

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 5, BUGGY))

    assert result.introducing_hash == buggy
    assert result.introducing_date == date_of(git_repo, buggy)
    assert result.steps_back == 1


def test_reindented_line_still_traces_to_where_it_was_added(git_repo):
    git_repo.commit("create A", {"A.java": code("        int a = 1;")})
    buggy = git_repo.commit("add c", {"A.java": code("        int a = 1;", BUGGY)})
    git_repo.commit(
        "reindent", {"A.java": code("        int a = 1;", "\t\tint c = a / b;")}
    )
    fix = git_repo.commit("fix bug", {"A.java": code("        int a = 1;", FIXED)})

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 4, "\t\tint c = a / b;"))

    assert result.introducing_hash == buggy


def test_moved_line_still_traces_to_where_it_was_added(git_repo):
    git_repo.commit("create A", {"A.java": code("        int a = 1;")})
    buggy = git_repo.commit("add c", {"A.java": code("        int a = 1;", BUGGY)})
    git_repo.commit(
        "add lines above",
        {
            "A.java": code(
                "        log(start);",
                "        check();",
                "        int a = 1;",
                BUGGY,
            )
        },
    )
    fix = git_repo.commit(
        "fix bug",
        {
            "A.java": code(
                "        log(start);",
                "        check();",
                "        int a = 1;",
                FIXED,
            )
        },
    )

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 6, BUGGY))

    assert result.introducing_hash == buggy
    assert result.steps_back == 1


def test_edited_line_traces_to_the_edit(git_repo):
    git_repo.commit("create A", {"A.java": code("        int a = 1;")})
    git_repo.commit(
        "add c", {"A.java": code("        int a = 1;", "        int c = a;")}
    )
    edit = git_repo.commit("edit c", {"A.java": code("        int a = 1;", BUGGY)})
    fix = git_repo.commit("fix bug", {"A.java": code("        int a = 1;", FIXED)})

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 4, BUGGY))

    assert result.introducing_hash == edit
    assert result.steps_back == 0


def test_line_from_the_first_commit_traces_to_it(git_repo):
    first = git_repo.commit("create A", {"A.java": code("        int a = 1;", BUGGY)})
    git_repo.commit("change a", {"A.java": code("        int a = 2;", BUGGY)})
    fix = git_repo.commit("fix bug", {"A.java": code("        int a = 2;", FIXED)})

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 4, BUGGY))

    assert result.introducing_hash == first
    assert result.introducing_date == date_of(git_repo, first)
    assert result.steps_back == 1


def test_traces_across_a_rename(git_repo):
    git_repo.commit("create Old", {"Old.java": code("        int a = 1;")})
    buggy = git_repo.commit("add c", {"Old.java": code("        int a = 1;", BUGGY)})
    git_repo.rename("Old.java", "New.java", "rename Old to New")
    fix = git_repo.commit("fix bug", {"New.java": code("        int a = 1;", FIXED)})

    result = trace(git_repo.path, BuggyLine(fix, "New.java", 4, BUGGY))

    assert result.introducing_hash == buggy
    assert result.file == "New.java"


def test_history_cut_off_by_max_depth_is_untraced(git_repo, monkeypatch):
    git_repo.commit("create A", {"A.java": code("        int a = 0;", BUGGY)})
    for value in range(1, 5):
        git_repo.commit(
            "change a", {"A.java": code(f"        int a = {value};", BUGGY)}
        )
    fix = git_repo.commit("fix bug", {"A.java": code("        int a = 4;", FIXED)})
    monkeypatch.setattr(config, "MAX_HISTORY_DEPTH", 3)

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 4, BUGGY))

    assert result.introducing_hash is None
    assert result.introducing_date is None


def test_result_copies_the_buggy_line(git_repo):
    git_repo.commit("create A", {"A.java": code(BUGGY)})
    fix = git_repo.commit("fix bug", {"A.java": code(FIXED)})

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 3, BUGGY))

    assert (result.fix_hash, result.file, result.line_no, result.text) == (
        fix,
        "A.java",
        3,
        BUGGY,
    )


def test_line_number_outside_the_file_is_untraced(git_repo):
    git_repo.commit("create A", {"A.java": code(BUGGY)})
    fix = git_repo.commit("fix bug", {"A.java": code(FIXED)})

    result = trace(git_repo.path, BuggyLine(fix, "A.java", 99, BUGGY))

    assert result.introducing_hash is None
    assert result.steps_back == 0


def test_file_without_history_is_untraced(git_repo):
    fix = git_repo.commit("fix bug", {"A.java": code(FIXED)})

    result = trace(git_repo.path, BuggyLine(fix, "Missing.java", 1, BUGGY))

    assert result.introducing_hash is None
