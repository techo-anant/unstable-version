"""Tests for linemapper.mapping.similarity (content methods)."""

import pytest

from linemapper import config
from linemapper.mapping.similarity import (
    CONTENT,
    damerau_levenshtein,
    damerau_levenshtein_distance,
    difflib_ratio,
    lcs,
    lcs_length,
    levenshtein,
    levenshtein_distance,
)

ALL_METHODS = list(CONTENT.values())
DISTANCE_METHODS = [levenshtein, damerau_levenshtein, lcs]

# --- The CONTENT table ------------------------------------------------------


def test_content_table_lists_all_four_methods():
    assert set(CONTENT) == {"levenshtein", "damerau_levenshtein", "lcs", "difflib"}


def test_default_content_method_is_in_table():
    assert config.CONTENT_METHOD in CONTENT


# --- Properties every content method shares --------------------------------


@pytest.mark.parametrize("method", ALL_METHODS)
def test_identical_lines_score_one(method):
    assert method("int x = 1;", "int x = 1;") == 1.0


@pytest.mark.parametrize("method", ALL_METHODS)
def test_lines_with_nothing_in_common_score_zero(method):
    assert method("abc", "xyz") == 0.0


@pytest.mark.parametrize("method", ALL_METHODS)
def test_two_empty_lines_score_one(method):
    assert method("", "") == 1.0


@pytest.mark.parametrize("method", ALL_METHODS)
def test_empty_against_non_empty_scores_zero(method):
    assert method("", "return x;") == 0.0
    assert method("return x;", "") == 0.0


@pytest.mark.parametrize("method", ALL_METHODS)
def test_one_character_change_scores_high(method):
    assert method("int x = 1;", "int x = 2;") == pytest.approx(0.9)


@pytest.mark.parametrize("method", ALL_METHODS)
@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("public void save() {", "private void save(file f) {"),
        ("}", "};"),
        ("for (int i = 0; i < n; i++)", "while (true)"),
    ],
)
def test_score_is_between_zero_and_one(method, old, new):
    assert 0.0 <= method(old, new) <= 1.0


@pytest.mark.parametrize("method", DISTANCE_METHODS)
def test_distance_methods_are_symmetric(method):
    old, new = "if (a > b) return a;", "if (b < a) { return b; }"
    assert method(old, new) == method(new, old)


def test_difflib_is_not_always_symmetric():
    # Documented quirk of difflib.SequenceMatcher, so nobody relies on symmetry.
    assert difflib_ratio("aabaaba", "bab") != difflib_ratio("bab", "aabaaba")


# --- Levenshtein ------------------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b", "distance"),
    [
        ("kitten", "sitting", 3),
        ("", "abc", 3),
        ("abc", "abc", 0),
        ("abc", "abxc", 1),  # insert
        ("abxc", "abc", 1),  # delete
        ("ab", "ba", 2),  # a swap costs two edits
    ],
)
def test_levenshtein_distance(a, b, distance):
    assert levenshtein_distance(a, b) == distance


def test_levenshtein_score():
    assert levenshtein("kitten", "sitting") == pytest.approx(1 - 3 / 7)


# --- Damerau-Levenshtein ----------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b", "distance"),
    [
        ("kitten", "sitting", 3),
        ("ab", "ba", 1),  # a swap is one edit
        ("ca", "abc", 2),  # full version; optimal string alignment gives 3
        ("", "abc", 3),
        ("abc", "abc", 0),
    ],
)
def test_damerau_levenshtein_distance(a, b, distance):
    assert damerau_levenshtein_distance(a, b) == distance


def test_damerau_levenshtein_forgives_swapped_characters():
    assert damerau_levenshtein("retrun", "return") > levenshtein("retrun", "return")


# --- LCS --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b", "length"),
    [
        ("abcde", "ace", 3),
        ("abc", "xyz", 0),
        ("", "abc", 0),
        ("abc", "abc", 3),
    ],
)
def test_lcs_length(a, b, length):
    assert lcs_length(a, b) == length


def test_lcs_score():
    assert lcs("abcde", "ace") == pytest.approx(3 / 5)


# --- difflib ----------------------------------------------------------------


def test_difflib_ratio():
    # 3 matching characters ("bcd") out of 8 in total: 2 * 3 / 8.
    assert difflib_ratio("abcd", "bcde") == pytest.approx(0.75)
