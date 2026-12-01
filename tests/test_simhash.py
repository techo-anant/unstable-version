"""Tests for linemapper.mapping.simhash."""

import pytest

from linemapper.mapping.simhash import BITS, hamming_distance, simhash, tokenize

ALL_ONES = (1 << BITS) - 1


def test_tokenize_splits_words_and_punctuation():
    assert tokenize("foo(x);") == ["foo", "(", "x", ")", ";"]


def test_tokenize_ignores_whitespace():
    assert tokenize("  int   x\t= 1; ") == ["int", "x", "=", "1", ";"]


def test_same_text_gives_same_fingerprint():
    assert simhash("int x = 1;") == simhash("int x = 1;")


def test_fingerprint_is_stable_across_runs():
    # Pinned value: fails if hashing changes or uses the per-run built-in hash().
    assert simhash("int x = 1;") == 0xD2FD4027BF7AD65C


def test_fingerprint_fits_in_bits():
    for text in ["x", "int x = 1;", "public static void main(string[] args) {"]:
        assert 0 <= simhash(text) <= ALL_ONES


@pytest.mark.parametrize("text", ["", "   ", "\t"])
def test_text_without_tokens_gives_zero(text):
    assert simhash(text) == 0


def test_token_order_is_ignored():
    assert simhash("a b c") == simhash("c a b")


def test_repeated_tokens_weigh_more():
    # "a" counts twice, so it outvotes "b" on every bit.
    assert simhash("a a b") == simhash("a")


@pytest.mark.parametrize(
    ("line", "similar", "unrelated"),
    [
        ("int x = 1;", "int x = 2;", "return foo(bar);"),
        (
            "public void save(file f) {",
            "public void save(file f, int mode) {",
            "} catch (ioexception e) {",
        ),
        (
            "for (int i = 0; i < n; i++) {",
            "for (int i = 0; i <= n; i++) {",
            "system.out.println(msg);",
        ),
    ],
)
def test_similar_line_is_closer_than_unrelated_line(line, similar, unrelated):
    fingerprint = simhash(line)
    assert hamming_distance(fingerprint, simhash(similar)) < hamming_distance(
        fingerprint, simhash(unrelated)
    )


def test_hamming_distance_of_equal_values_is_zero():
    assert hamming_distance(0b1011, 0b1011) == 0


def test_hamming_distance_counts_differing_bits():
    assert hamming_distance(0b1010, 0b0110) == 2


def test_hamming_distance_is_symmetric():
    a, b = simhash("int x = 1;"), simhash("int y = 2;")
    assert hamming_distance(a, b) == hamming_distance(b, a)


def test_hamming_distance_maximum_is_bits():
    assert hamming_distance(0, ALL_ONES) == BITS
