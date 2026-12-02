"""Tests for linemapper.bug_tracking.changed_lines."""

import pytest

from linemapper.bug_tracking.changed_lines import (
    buggy_from_pairs,
    buggy_lines,
    is_noise,
)
from linemapper.bug_tracking.models import BuggyLine, FixCommit


def identity(lines):
    """Pairs that map every line to itself (1-based)."""
    return [(i, i) for i in range(1, len(lines) + 1)]


def test_deleted_line_is_buggy():
    before = ["int a = 1;", "int b = 2;", "int c = 3;"]
    after = ["int a = 1;", "int c = 3;"]
    pairs = [(1, 1), (2, -1), (3, 2)]
    assert buggy_from_pairs(pairs, before, after) == [(2, "int b = 2;")]


def test_edited_line_is_buggy():
    before = ["int a = 1;", "if (x > 0) {"]
    after = ["int a = 1;", "if (x >= 0) {"]
    assert buggy_from_pairs(identity(before), before, after) == [(2, "if (x > 0) {")]


def test_whitespace_only_edit_is_not_buggy():
    before = ["int a = 1;", "  return  a;"]
    after = ["int a = 1;", "\treturn a;   "]
    assert buggy_from_pairs(identity(before), before, after) == []


def test_case_only_edit_is_not_buggy():
    before = ["String s = FOO;"]
    after = ["string s = foo;"]
    assert buggy_from_pairs(identity(before), before, after) == []


def test_unchanged_lines_are_not_reported():
    lines = ["class A {", "int x = 1;", "}"]
    assert buggy_from_pairs(identity(lines), lines, list(lines)) == []


@pytest.mark.parametrize(
    "line",
    [
        "",
        "    ",
        "// old comment",
        "  # python-style comment",
        "/* block comment",
        "/** javadoc",
        " * javadoc body",
        " */",
        "'''docstring",
        '"""text block',
    ],
)
def test_noise_line_is_skipped_when_deleted(line):
    before = ["int a = 1;", line]
    after = ["int a = 1;"]
    assert buggy_from_pairs([(1, 1), (2, -1)], before, after) == []


def test_noise_line_is_skipped_when_edited():
    before = ["// TODO fix later", "int a = 1;"]
    after = ["// fixed", "int a = 1;"]
    assert buggy_from_pairs(identity(before), before, after) == []


@pytest.mark.parametrize("line", ["{", "}", "};", ")"])
def test_brace_only_line_is_reported_like_the_baseline(line):
    # PyDriller's git-blame baseline does not skip braces, so neither do we.
    before = ["int a = 1;", line]
    after = ["int a = 1;"]
    assert buggy_from_pairs([(1, 1), (2, -1)], before, after) == [(2, line)]


def test_line_with_trailing_comment_is_not_noise():
    before = ["x = 1; // set x"]
    after = ["x = 2; // set x"]
    assert buggy_from_pairs(identity(before), before, after) == [(1, before[0])]


def test_line_numbers_are_one_based():
    before = ["a();"]
    after = []
    assert buggy_from_pairs([(1, -1)], before, after) == [(1, "a();")]


def test_returns_original_text_not_sanitized():
    before = ["    Foo  BAR;"]
    after = []
    assert buggy_from_pairs([(1, -1)], before, after) == [(1, "    Foo  BAR;")]


def test_results_sorted_by_line_number():
    before = ["a();", "b();", "c();"]
    after = []
    pairs = [(3, -1), (1, -1), (2, -1)]
    assert buggy_from_pairs(pairs, before, after) == [
        (1, "a();"),
        (2, "b();"),
        (3, "c();"),
    ]


def test_moved_line_with_same_text_is_not_buggy():
    before = ["a();", "b();"]
    after = ["b();", "a();"]
    assert buggy_from_pairs([(1, 2), (2, 1)], before, after) == []


def test_empty_input():
    assert buggy_from_pairs([], [], []) == []


def test_is_noise_matches_pydriller_rule():
    assert is_noise("")
    assert is_noise("// x")
    assert not is_noise("}")
    assert not is_noise("x = 1; // y")


# --- buggy_lines: the real LineMapper on a small file -----------------------

FIX = FixCommit("abc123", "par456", "fix npe in save", "2026-12-01T10:00:00")
FILE = "src/Saver.java"
BEFORE = [
    "public class Saver {",
    "    // saves the file",
    "    public void save(File f) {",
    "        if (f.exists()) {",
    "            write(f);",
    "        }",
    '        log("saved");',
    "    }",
    "}",
]


def test_buggy_lines_finds_the_edited_line():
    after = [line.replace("f.exists()", "f != null && f.exists()") for line in BEFORE]
    assert buggy_lines(FIX, FILE, BEFORE, after) == [
        BuggyLine("abc123", FILE, 4, "        if (f.exists()) {")
    ]


def test_buggy_lines_finds_the_deleted_line():
    after = [line for line in BEFORE if "log(" not in line]
    assert buggy_lines(FIX, FILE, BEFORE, after) == [
        BuggyLine("abc123", FILE, 7, '        log("saved");')
    ]


def test_buggy_lines_ignores_a_fix_that_only_adds_lines():
    after = BEFORE[:4] + ["            check(f);"] + BEFORE[4:]
    assert buggy_lines(FIX, FILE, BEFORE, after) == []


def test_buggy_lines_ignores_whitespace_and_case_changes():
    after = [
        line.replace("    ", "\t").replace("write(f)", "WRITE(f)") for line in BEFORE
    ]
    assert buggy_lines(FIX, FILE, BEFORE, after) == []


def test_buggy_lines_ignores_a_changed_comment():
    after = [line.replace("saves the file", "writes it to disk") for line in BEFORE]
    assert buggy_lines(FIX, FILE, BEFORE, after) == []


def test_buggy_lines_on_identical_versions_is_empty():
    assert buggy_lines(FIX, FILE, BEFORE, list(BEFORE)) == []


def test_buggy_lines_on_empty_file_is_empty():
    assert buggy_lines(FIX, FILE, [], []) == []
