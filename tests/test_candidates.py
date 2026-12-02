"""Tests for linemapper.mapping.candidates."""

from linemapper import config
from linemapper.mapping.candidates import all_candidates, top_k_candidates
from linemapper.mapping.simhash import simhash

# Fingerprints chosen by hand so the Hamming distances are obvious:
# 0b0000 vs 0b0001 -> 1 bit, 0b0011 -> 2 bits, 0b0111 -> 3 bits, 0b1111 -> 4 bits.


def test_closest_fingerprint_comes_first():
    new = {0: 0b0111, 1: 0b0001, 2: 0b0011}
    assert top_k_candidates(0, 0b0000, new, k=3) == [1, 2, 0]


def test_returns_at_most_k():
    new = {i: 0b0001 << i for i in range(10)}
    assert len(top_k_candidates(0, 0, new, k=4)) == 4


def test_fewer_lines_than_k_returns_all():
    new = {3: 0b0001, 7: 0b0011}
    assert top_k_candidates(0, 0, new, k=15) == [3, 7]


def test_no_leftover_new_lines_returns_empty():
    assert top_k_candidates(0, 0, {}, k=5) == []


def test_k_zero_returns_empty():
    assert top_k_candidates(0, 0, {0: 0, 1: 0}, k=0) == []


def test_negative_k_returns_empty():
    assert top_k_candidates(0, 0, {0: 0}, k=-1) == []


def test_only_leftover_indexes_are_returned():
    new = {2: 0b0001, 5: 0b0011, 9: 0b1111}
    assert set(top_k_candidates(0, 0, new, k=10)) == {2, 5, 9}


def test_identical_line_has_distance_zero_and_wins():
    new = {0: simhash("int y = 2;"), 1: simhash("int x = 1;")}
    assert top_k_candidates(0, simhash("int x = 1;"), new, k=1) == [1]


# --- Ties -------------------------------------------------------------------


def test_ties_broken_by_distance_to_old_position():
    # Every new line looks identical (like many "}" lines). Old line was at 50.
    new = {i: 0b0001 for i in range(100)}
    assert top_k_candidates(50, 0b0001, new, k=3) == [50, 49, 51]


def test_ties_keep_lines_near_old_position_not_top_of_file():
    new = {i: 0 for i in range(100)}
    picked = top_k_candidates(80, 0, new, k=5)
    assert all(abs(i - 80) <= 2 for i in picked)


def test_equal_distance_and_position_broken_by_index():
    # 4 and 6 are both 1 line from 5; the lower index comes first.
    new = {4: 0, 6: 0}
    assert top_k_candidates(5, 0, new, k=2) == [4, 6]


def test_fingerprint_distance_beats_position():
    new = {10: 0b0000, 90: 0b1111}
    assert top_k_candidates(90, 0b0000, new, k=1) == [10]


# --- k comes from config ----------------------------------------------------


def test_default_k_is_config_top_k():
    new = {i: 0 for i in range(config.TOP_K + 10)}
    assert len(top_k_candidates(0, 0, new)) == config.TOP_K


def test_default_k_follows_changes_to_config(monkeypatch):
    monkeypatch.setattr(config, "TOP_K", 3)
    new = {i: 0 for i in range(10)}
    assert len(top_k_candidates(0, 0, new)) == 3


def test_explicit_k_overrides_config(monkeypatch):
    monkeypatch.setattr(config, "TOP_K", 3)
    new = {i: 0 for i in range(10)}
    assert len(top_k_candidates(0, 0, new, k=7)) == 7


# --- all_candidates ---------------------------------------------------------


def test_all_candidates_covers_every_old_line():
    old = {1: 0b0000, 4: 0b1111}
    new = {0: 0b0001, 2: 0b1110}
    result = all_candidates(old, new, k=2)
    assert set(result) == {1, 4}


def test_all_candidates_ranks_each_old_line_separately():
    old = {1: 0b0000, 4: 0b1111}
    new = {0: 0b0001, 2: 0b1110}
    assert all_candidates(old, new, k=1) == {1: [0], 4: [2]}


def test_all_candidates_with_no_old_lines_is_empty():
    assert all_candidates({}, {0: 0}) == {}


def test_all_candidates_default_k_follows_config(monkeypatch):
    monkeypatch.setattr(config, "TOP_K", 2)
    new = {i: 0 for i in range(10)}
    assert len(all_candidates({0: 0}, new)[0]) == 2
