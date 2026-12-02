"""Tests for linemapper.mapping.similarity (content and context methods)."""

import pytest

from linemapper import config
from linemapper.mapping.similarity import (
    CONTENT,
    CONTEXT,
    context_lines,
    cosine,
    damerau_levenshtein,
    damerau_levenshtein_distance,
    difflib_ratio,
    lcs,
    lcs_length,
    levenshtein,
    levenshtein_distance,
    ngram,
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


# --- Building a context -----------------------------------------------------

FILE = ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"]


def test_context_has_window_lines_on_each_side():
    assert context_lines(FILE, 4, window=2) == ["c", "d", "f", "g"]


def test_context_leaves_out_the_line_itself():
    assert "e" not in context_lines(FILE, 4, window=2)


def test_context_stops_at_start_of_file():
    assert context_lines(FILE, 0, window=2) == ["b", "c"]


def test_context_stops_at_end_of_file():
    assert context_lines(FILE, 9, window=2) == ["h", "i"]


def test_context_skips_blank_lines():
    lines = ["a", "", "b", "", "x", "", "", "c", "d"]
    assert context_lines(lines, 4, window=2) == ["a", "b", "c", "d"]


def test_context_skips_whitespace_only_lines():
    assert context_lines(["a", "  ", "x", "\t", "b"], 2, window=1) == ["a", "b"]


def test_context_of_single_line_file_is_empty():
    assert context_lines(["x"], 0) == []


def test_context_default_window_comes_from_config():
    lines = [str(i) for i in range(20)]
    assert len(context_lines(lines, 10)) == 2 * config.CONTEXT_WINDOW


def test_context_default_window_follows_changes_to_config(monkeypatch):
    monkeypatch.setattr(config, "CONTEXT_WINDOW", 1)
    assert context_lines(FILE, 4) == ["d", "f"]


# --- The CONTEXT table ------------------------------------------------------

ALL_CONTEXT_METHODS = list(CONTEXT.values())


def test_context_table_lists_cosine_and_ngram():
    assert set(CONTEXT) == {"cosine", "ngram"}


def test_default_context_method_is_in_table():
    assert config.CONTEXT_METHOD in CONTEXT


# --- Properties every context method shares --------------------------------


@pytest.mark.parametrize("method", ALL_CONTEXT_METHODS)
def test_identical_contexts_score_one(method):
    context = ["int x = 1;", "return x;"]
    assert method(context, context) == pytest.approx(1.0)


@pytest.mark.parametrize("method", ALL_CONTEXT_METHODS)
def test_contexts_with_no_shared_tokens_score_zero(method):
    assert method(["foo bar"], ["baz qux"]) == 0.0


@pytest.mark.parametrize("method", ALL_CONTEXT_METHODS)
def test_two_empty_contexts_score_one(method):
    assert method([], []) == 1.0


@pytest.mark.parametrize("method", ALL_CONTEXT_METHODS)
def test_empty_against_non_empty_context_scores_zero(method):
    assert method([], ["a"]) == 0.0
    assert method(["a"], []) == 0.0


@pytest.mark.parametrize("method", ALL_CONTEXT_METHODS)
def test_context_methods_are_symmetric(method):
    old = ["int x = 1;", "if (x) {"]
    new = ["int y = 1;", "while (y) {", "}"]
    assert method(old, new) == pytest.approx(method(new, old))


@pytest.mark.parametrize("method", ALL_CONTEXT_METHODS)
@pytest.mark.parametrize(
    ("old", "new"),
    [
        (["int x = 1;"], ["int x = 2;"]),
        (["}", "}", "}"], ["}"]),
        (["return null;", ""], ["", "return x;"]),
    ],
)
def test_context_score_is_between_zero_and_one(method, old, new):
    assert 0.0 <= method(old, new) <= 1.0


@pytest.mark.parametrize("method", ALL_CONTEXT_METHODS)
def test_more_shared_context_scores_higher(method):
    old = ["int x = 1;", "foo(x);", "return x;"]
    close = ["int x = 2;", "foo(x);", "return x;"]
    far = ["string s;", "bar(s);", "print(s);"]
    assert method(old, close) > method(old, far)


# --- Cosine -----------------------------------------------------------------


def test_cosine_score():
    # Counts a = {x: 1, y: 1}, b = {x: 1}: 1 / (sqrt(2) * 1)
    assert cosine(["x y"], ["x"]) == pytest.approx(1 / 2**0.5)


def test_cosine_counts_repeated_tokens():
    # {x: 2, y: 1} vs {x: 1, y: 1}: 3 / (sqrt(5) * sqrt(2))
    assert cosine(["x x y"], ["x y"]) == pytest.approx(3 / (5**0.5 * 2**0.5))


def test_cosine_ignores_token_order_and_line_breaks():
    assert cosine(["a b", "c"], ["c a", "b"]) == pytest.approx(1.0)


# --- N-gram -----------------------------------------------------------------


def test_ngram_size_in_config_is_a_positive_int():
    assert isinstance(config.NGRAM_SIZE, int)
    assert config.NGRAM_SIZE >= 1


def test_ngram_sees_token_order_that_cosine_misses():
    old = ["int x = y ;"]
    new = ["y = x int ;"]
    assert cosine(old, new) == pytest.approx(1.0)
    assert ngram(old, new) < 1.0


def test_ngram_sees_line_order():
    old = ["a = 1;", "return a;"]
    new = ["return a;", "a = 1;"]
    assert ngram(old, new) < 1.0


def test_ngram_score():
    # Streams with a line-end marker <eol>:
    #   "x y" -> x y <eol>   bigrams {(x,y), (y,<eol>)}
    #   "x z" -> x z <eol>   bigrams {(x,z), (z,<eol>)}
    # No shared bigram, although they share the token x.
    assert ngram(["x y"], ["x z"]) == 0.0
    # "x y z" -> {(x,y), (y,z), (z,<eol>)} vs "x y" -> {(x,y), (y,<eol>)}
    # 1 shared: 1 / (sqrt(3) * sqrt(2))
    assert ngram(["x y z"], ["x y"]) == pytest.approx(1 / (3**0.5 * 2**0.5))


def test_ngram_counts_one_token_lines():
    # Without the line-end marker, "}" alone would give no bigrams.
    assert ngram(["}"], ["}"]) == pytest.approx(1.0)
    assert ngram(["}"], [")"]) == 0.0


def test_ngram_follows_changes_to_config(monkeypatch):
    old = ["a b c d"]
    new = ["a b c e"]
    bigram_score = ngram(old, new)
    monkeypatch.setattr(config, "NGRAM_SIZE", 3)
    assert ngram(old, new) < bigram_score


def test_ngram_stream_shorter_than_n_is_one_gram(monkeypatch):
    monkeypatch.setattr(config, "NGRAM_SIZE", 5)
    # "a b" -> a b <eol> is 3 tokens, shorter than 5: one 3-token gram.
    assert ngram(["a b"], ["a b"]) == pytest.approx(1.0)
    assert ngram(["a b"], ["a c"]) == 0.0


def test_ngram_size_one_matches_cosine_plus_line_ends(monkeypatch):
    monkeypatch.setattr(config, "NGRAM_SIZE", 1)
    # With n = 1 order stops mattering, like cosine.
    assert ngram(["a b", "c"], ["c", "b a"]) == pytest.approx(1.0)
