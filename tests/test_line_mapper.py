"""Tests for linemapper.mapping.line_mapper."""

import pytest

from linemapper import config
from linemapper.mapping.line_mapper import LineMapper, choose_pairs
from linemapper.mapping.similarity import CONTENT, CONTEXT

OLD = [
    "public class Foo {",
    "    int count = 0;",
    "",
    "    void add(int x) {",
    "        count += x;",
    "    }",
    "}",
]


def test_file_mapped_to_itself_is_identity():
    assert LineMapper(OLD, OLD).map() == [(i, i) for i in range(1, len(OLD) + 1)]


def test_one_pair_per_old_line_numbered_from_one():
    new = ["public class Foo {", "}"]
    pairs = LineMapper(OLD, new).map()
    assert [old for old, _ in pairs] == list(range(1, len(OLD) + 1))


def test_empty_old_file_gives_no_pairs():
    assert LineMapper([], ["a"]).map() == []


def test_empty_new_file_deletes_everything():
    assert LineMapper(OLD, []).map() == [(i, -1) for i in range(1, len(OLD) + 1)]


def test_whitespace_and_case_changes_still_match():
    new = ["PUBLIC   class Foo {", "\tint count = 0;"]
    pairs = LineMapper(OLD[:2], new).map()
    assert pairs == [(1, 1), (2, 2)]


def test_edited_line_is_matched_by_similarity():
    new = list(OLD)
    new[4] = "        count += x * 2;"
    assert (5, 5) in LineMapper(OLD, new).map()


def test_moved_and_inserted_lines():
    new = ["// header", *OLD]
    assert LineMapper(OLD, new).map() == [(i, i + 1) for i in range(1, len(OLD) + 1)]


def test_unrelated_line_is_deleted():
    old = ["int a = 1;", "String totallyDifferentName = compute();", "return a;"]
    new = ["int a = 1;", "x++;", "return a;"]
    assert LineMapper(old, new).map()[1] == (2, -1)


def test_blank_leftover_lines_are_not_fuzzy_matched():
    old = ["a();", "", "b();"]
    new = ["z();", "", "", "y();"]
    pairs = dict(LineMapper(old, new).map())
    assert pairs[2] in (-1, 2, 3)  # only via exact diff, never via SimHash


def test_no_new_line_is_used_twice():
    old = ["foo(a, b);", "foo(a, c);", "other();"]
    new = ["foo(a, d);", "other();"]
    used = [n for _, n in LineMapper(old, new).map() if n != -1]
    assert len(used) == len(set(used))


def test_threshold_is_read_from_config_when_mapping(monkeypatch):
    old = ["int alpha = 1;"]
    new = ["long beta = 2;"]
    monkeypatch.setattr(config, "THRESHOLD", 0.0)
    assert LineMapper(old, new).map() == [(1, 1)]
    monkeypatch.setattr(config, "THRESHOLD", 1.01)
    assert LineMapper(old, new).map() == [(1, -1)]


def test_defaults_come_from_config(monkeypatch):
    mapper = LineMapper(OLD, OLD)
    assert mapper.content_sim is CONTENT[config.CONTENT_METHOD]
    assert mapper.context_sim is CONTEXT[config.CONTEXT_METHOD]


@pytest.mark.parametrize("content", sorted(CONTENT))
@pytest.mark.parametrize("context", sorted(CONTEXT))
def test_every_method_combination_runs(content, context):
    new = list(OLD)
    new[1] = "    int count = 1;"
    pairs = LineMapper(OLD, new, content=content, context=context).map()
    assert len(pairs) == len(OLD)


def test_unknown_method_name_is_rejected():
    with pytest.raises(ValueError, match="unknown content method"):
        LineMapper(OLD, OLD, content="nope")
    with pytest.raises(ValueError, match="unknown context method"):
        LineMapper(OLD, OLD, context="nope")


def test_score_then_choose_matches_map(monkeypatch):
    new = list(OLD)
    new[1] = "    int count = 1;"
    new[4] = "        total += x;"
    for threshold in (0.0, 0.45, 0.9):
        monkeypatch.setattr(config, "THRESHOLD", threshold)
        mapper = LineMapper(OLD, new)
        chosen = choose_pairs(
            mapper.score_pairs(),
            config.CONTENT_WEIGHT,
            config.CONTEXT_WEIGHT,
            threshold,
        )
        assert chosen == mapper.map()


def test_score_pairs_does_not_depend_on_weights_or_threshold(monkeypatch):
    new = list(OLD)
    new[4] = "        count -= x;"
    before = LineMapper(OLD, new).score_pairs()
    monkeypatch.setattr(config, "THRESHOLD", 0.99)
    monkeypatch.setattr(config, "CONTENT_WEIGHT", 0.1)
    monkeypatch.setattr(config, "CONTEXT_WEIGHT", 0.9)
    assert LineMapper(OLD, new).score_pairs() == before
