"""Tests for linemapper.mapping.join_lines (step 6: merged and split lines)."""

from linemapper import config
from linemapper.mapping.join_lines import join_matches
from linemapper.mapping.line_mapper import LineMapper
from linemapper.mapping.sanitize import sanitize
from linemapper.mapping.similarity import levenshtein

TH = 0.55


def _join(old, new, matches, threshold=TH, max_lines=8):
    return join_matches(
        sanitize(old), sanitize(new), matches, levenshtein, threshold, max_lines
    )


# A call spread over four lines in the old file, one line in the new file.
OLD_MERGE = ["int a = 0;", "copy(", "table,", "0,", "size);", "return a;"]
NEW_MERGE = ["int a = 0;", "copy(table, 0, size);", "return a;"]


def test_merged_lines_all_map_to_the_new_line():
    result = _join(OLD_MERGE, NEW_MERGE, {0: 0, 5: 2})
    assert result == {0: 0, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2}


def test_split_line_maps_to_the_first_new_line():
    old = ["int a = 0;", "copy(table, 0, size);", "return a;"]
    new = ["int a = 0;", "copy(", "table,", "0,", "size);", "return a;"]
    assert _join(old, new, {0: 0, 2: 5}) == {0: 0, 1: 1, 2: 5}


def test_existing_matches_are_never_changed():
    matches = {0: 0, 5: 2}
    result = _join(OLD_MERGE, NEW_MERGE, matches)
    assert all(result[i] == j for i, j in matches.items())
    assert matches == {0: 0, 5: 2}  # input not modified


def test_merge_can_join_onto_the_line_of_the_neighbour_above():
    # "copy(" was matched in step 5; the rest of the call joins onto its line.
    result = _join(OLD_MERGE, NEW_MERGE, {0: 0, 1: 1, 5: 2})
    assert result == {0: 0, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2}


def test_merge_does_not_take_a_line_used_by_a_non_neighbour():
    # New line 1 belongs to old line 5, which is not next to the run.
    old = ["copy(", "table,", "0,", "size);", "x = 1;", "copy(table, 0, size);"]
    new = ["x = 1;", "copy(table, 0, size);"]
    result = _join(old, new, {4: 0, 5: 1})
    assert all(i not in result for i in range(4))


def test_join_must_beat_every_single_line():
    # "copy(table, 0, size);" alone is identical; adding "x;" only makes it
    # worse, so no merge. (One-to-one matches are step 5's job, not step 6's.)
    old = ["copy(table, 0, size);", "x;"]
    new = ["copy(table, 0, size);"]
    assert _join(old, new, {}) == {}


def test_join_below_threshold_is_rejected():
    assert _join(OLD_MERGE, NEW_MERGE, {0: 0, 5: 2}, threshold=1.01) == {0: 0, 5: 2}


def test_max_lines_limits_the_run():
    # The call needs 4 lines; with at most 2, nothing reaches the threshold.
    result = _join(OLD_MERGE, NEW_MERGE, {0: 0, 5: 2}, threshold=0.9, max_lines=2)
    assert result == {0: 0, 5: 2}


def test_max_lines_below_two_turns_step_6_off():
    assert _join(OLD_MERGE, NEW_MERGE, {0: 0, 5: 2}, max_lines=1) == {0: 0, 5: 2}


def test_blank_lines_are_never_mapped_by_a_join():
    old = ["int a = 0;", "copy(", "", "table, 0, size);", "return a;"]
    new = ["int a = 0;", "copy(table, 0, size);", "return a;"]
    result = _join(old, new, {0: 0, 4: 2})
    assert result[1] == result[3] == 1
    assert 2 not in result


def test_far_away_lines_are_not_searched():
    # The only match is far outside the window around the expected spot.
    filler = [f"line{k} = {k};" for k in range(60)]
    old = ["start;", "copy(", "table,", "0,", "size);", "end;"]
    new = ["start;", *filler, "end;", "copy(table, 0, size);"]
    result = _join(old, new, {0: 0, 5: 61})
    assert all(i not in result for i in range(1, 5))


def test_line_mapper_runs_step_6(monkeypatch):
    pairs = dict(LineMapper(OLD_MERGE, NEW_MERGE).map())
    assert [pairs[n] for n in range(2, 6)] == [2, 2, 2, 2]
    monkeypatch.setattr(config, "MAX_JOIN_LINES", 0)
    pairs = dict(LineMapper(OLD_MERGE, NEW_MERGE).map())
    assert pairs[3] == -1  # "table," alone matches nothing
