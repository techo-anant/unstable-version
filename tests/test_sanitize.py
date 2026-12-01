"""Tests for linemapper.mapping.sanitize."""

import pytest

from linemapper.mapping.sanitize import sanitize, sanitize_line


def test_extra_spaces_collapse_to_one():
    assert sanitize_line("int   x  =    1;") == "int x = 1;"


def test_leading_and_trailing_spaces_stripped():
    assert sanitize_line("    return x;   ") == "return x;"


def test_tabs_collapse_to_one_space():
    assert sanitize_line("\tif\t(x)\t\t{") == "if (x) {"


def test_mixed_spaces_and_tabs():
    assert sanitize_line(" \t foo \t\t bar \t ") == "foo bar"


def test_uppercase_converted_to_lowercase():
    assert sanitize_line("Public Static VOID Main") == "public static void main"


def test_blank_line_becomes_empty():
    assert sanitize_line("") == ""


def test_whitespace_only_line_becomes_empty():
    assert sanitize_line(" \t  \t ") == ""


def test_trailing_carriage_return_removed():
    assert sanitize_line("int x = 1;\r") == "int x = 1;"


def test_non_breaking_space_treated_as_whitespace():
    assert sanitize_line("foo\u00a0\u00a0bar\u00a0") == "foo bar"


def test_empty_list():
    assert sanitize([]) == []


def test_comments_are_kept():
    assert sanitize_line("x = 1;  // Set X") == "x = 1; // set x"


def test_non_java_text():
    lines = [
        "The Quick  Brown Fox",
        "def f(x):  # A Python comment",
        "    return   X",
        "",
        "SELECT *\tFROM users;",
    ]
    assert sanitize(lines) == [
        "the quick brown fox",
        "def f(x): # a python comment",
        "return x",
        "",
        "select * from users;",
    ]


def test_order_is_preserved():
    assert sanitize(["B", "a", "C"]) == ["b", "a", "c"]


@pytest.mark.parametrize(
    "lines",
    [
        [],
        [""],
        ["   "],
        ["\t\t", "", "  "],
        ["a", "", "b", "   ", "c"],
        ["Line One", "\r", "\u00a0", "LINE   TWO\t"],
    ],
)
def test_output_length_equals_input_length(lines):
    assert len(sanitize(lines)) == len(lines)
