"""Tests for linemapper.mapping.unix_diff."""

from linemapper.mapping.unix_diff import find_unchanged_pairs


def assert_valid_pairs(old, new, pairs):
    """Every pair links equal lines, each index is used once, order is kept."""
    for old_idx, new_idx in pairs:
        assert old[old_idx] == new[new_idx]
    old_idxs = [o for o, _ in pairs]
    new_idxs = [n for _, n in pairs]
    assert old_idxs == sorted(set(old_idxs))
    assert new_idxs == sorted(set(new_idxs))


def test_file_mapped_to_itself_maps_every_line_to_itself():
    lines = ["class a {", "int x = 1;", "", "}", "}"]
    assert find_unchanged_pairs(lines, lines) == [(i, i) for i in range(len(lines))]


def test_both_empty():
    assert find_unchanged_pairs([], []) == []


def test_old_empty():
    assert find_unchanged_pairs([], ["a", "b"]) == []


def test_new_empty():
    assert find_unchanged_pairs(["a", "b"], []) == []


def test_inserted_line_shifts_later_lines():
    old = ["a", "b", "c"]
    new = ["a", "x", "b", "c"]
    assert find_unchanged_pairs(old, new) == [(0, 0), (1, 2), (2, 3)]


def test_deleted_line_is_left_out():
    old = ["a", "b", "c"]
    new = ["a", "c"]
    assert find_unchanged_pairs(old, new) == [(0, 0), (2, 1)]


def test_changed_line_is_left_for_later_steps():
    old = ["a", "int x = 1;", "c"]
    new = ["a", "int x = 2;", "c"]
    assert find_unchanged_pairs(old, new) == [(0, 0), (2, 2)]


def test_no_lines_in_common():
    assert find_unchanged_pairs(["a", "b"], ["c", "d"]) == []


def test_moved_line_matches_only_once_in_order():
    old = ["a", "b", "c"]
    new = ["b", "c", "a"]
    pairs = find_unchanged_pairs(old, new)
    assert pairs == [(1, 0), (2, 1)]
    assert_valid_pairs(old, new, pairs)


def test_repeated_lines_are_matched_validly():
    old = ["if (x) {", "foo();", "}", "", "if (y) {", "bar();", "}"]
    new = ["if (x) {", "foo();", "}", "", "baz();", "", "if (y) {", "bar();", "}"]
    pairs = find_unchanged_pairs(old, new)
    assert_valid_pairs(old, new, pairs)
    assert len(pairs) == len(old)


def test_returns_zero_based_indexes():
    pairs = find_unchanged_pairs(["a"], ["a"])
    assert pairs == [(0, 0)]


def test_accepts_tuples():
    assert find_unchanged_pairs(("a", "b"), ("a", "b")) == [(0, 0), (1, 1)]
