"""Tests for bug_tracking.compare_baseline and scripts/compare_baseline.py."""

import runpy
import sys
from pathlib import Path

import pytest

from linemapper import config
from linemapper.bug_tracking.baseline import read_baseline_csv, write_baseline_csv
from linemapper.bug_tracking.compare_baseline import (
    CASES,
    DISAGREEMENTS_CSV_COLUMNS,
    classify,
    compare,
    read_ours,
    write_comparison_csv,
    write_disagreements_csv,
)
from linemapper.bug_tracking.report import BUGS_CSV_COLUMNS

SCRIPT = Path(__file__).parents[1] / "scripts" / "compare_baseline.py"


def write_bugs(path, rows):
    """bugs.csv with the agreed columns; rows are (fix, file, line_no, introducing)."""
    lines = [",".join(BUGS_CSV_COLUMNS)]
    for fix, file, line_no, introducing in rows:
        lines.append(f"{fix},2026-01-01,{file},{line_no},x;,{introducing},,1")
    path.write_text("\n".join(lines) + "\n")
    return path


@pytest.mark.parametrize(
    ("ours", "baseline", "case"),
    [
        ({"a"}, {"a"}, "agree"),
        ({"a", "b"}, {"b", "a"}, "agree"),
        (set(), set(), "agree"),  # team decision: both empty counts as agree
        ({"a", "b"}, {"a"}, "overlap"),
        ({"a"}, {"b"}, "disagree"),
        ({"a"}, set(), "ours_only"),
        (set(), {"a"}, "baseline_only"),
    ],
)
def test_classify(ours, baseline, case):
    assert classify(ours, baseline) == case


@pytest.fixture
def example(tmp_path):
    """One pair of each case, from small hand-made inputs."""
    bugs = write_bugs(
        tmp_path / "bugs.csv",
        [
            ("f1", "A.java", 3, "c1"),  # agree
            ("f1", "A.java", 7, "c1"),
            ("f1", "B.java", 2, "c1"),  # overlap: ours {c1, c2}, baseline {c1}
            ("f1", "B.java", 4, "c2"),
            ("f2", "C.java", 5, "c3"),  # disagree: ours {c3}, baseline {c4}
            ("f2", "D.java", 9, "c5"),  # ours only
            ("f3", "E.java", 1, ""),  # untraced line: ours {}, baseline {c6}
        ],
    )
    baseline = {
        "f1": {"A.java": {"c1"}, "B.java": {"c1"}},
        "f2": {"C.java": {"c4"}, "D.java": set()},
        "f3": {"E.java": {"c6"}, "F.java": set()},  # F.java: both empty -> agree
    }
    return bugs, baseline


def test_compare_counts_each_case(example):
    result = compare(*example)
    assert result["counts"] == {
        "agree": 2,
        "overlap": 1,
        "disagree": 1,
        "ours_only": 1,
        "baseline_only": 1,
    }
    assert result["total"] == 6
    assert result["agreement"] == pytest.approx(100 * 2 / 6)
    assert set(result["counts"]) == set(CASES)


def test_compare_rows_hold_both_sets_and_line_numbers(example):
    rows = {(r["fix_hash"], r["file"]): r for r in compare(*example)["rows"]}
    assert rows["f1", "B.java"] == {
        "fix_hash": "f1",
        "file": "B.java",
        "case": "overlap",
        "ours": "c1;c2",
        "baseline": "c1",
        "line_nos": "2;4",
    }
    assert rows["f3", "F.java"]["line_nos"] == ""


def test_pair_missing_from_baseline_counts_as_ours_only(tmp_path):
    bugs = write_bugs(tmp_path / "bugs.csv", [("f9", "Z.java", 1, "c1")])
    assert compare(bugs, {})["counts"]["ours_only"] == 1


def test_no_pairs_gives_zero_agreement(tmp_path):
    bugs = write_bugs(tmp_path / "bugs.csv", [])
    result = compare(bugs, {})
    assert (result["total"], result["agreement"]) == (0, 0.0)


def test_read_ours_needs_the_agreed_columns(tmp_path):
    bad = tmp_path / "bugs.csv"
    bad.write_text("fix_hash,file\nf1,A.java\n")
    with pytest.raises(ValueError, match="line_no, introducing_hash"):
        read_ours(bad)


def test_disagreements_csv_leaves_out_agree_and_has_manual_check(example, tmp_path):
    result = compare(*example)
    out = write_disagreements_csv(result, tmp_path / "disagreements.csv")
    lines = out.read_text().splitlines()
    assert lines[0] == ",".join(DISAGREEMENTS_CSV_COLUMNS)
    assert len(lines) == 1 + 4  # header + every case except the 2 agree
    assert all(",agree," not in line for line in lines)
    assert all(line.endswith(",") for line in lines[1:])  # manual_check empty


def test_comparison_csv_has_every_pair(example, tmp_path):
    out = write_comparison_csv(compare(*example), tmp_path / "comparison.csv")
    assert len(out.read_text().splitlines()) == 1 + 6
    assert b"\r" not in out.read_bytes()


def test_baseline_csv_round_trip(tmp_path):
    results = {"f1": {"A.java": {"c1", "c2"}, "B.java": set()}}
    path = write_baseline_csv(results, tmp_path / "baseline.csv")
    assert read_baseline_csv(path) == results  # empty sets survive the round trip


def run_script(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["compare_baseline.py", *map(str, args)])
    runpy.run_path(str(SCRIPT), run_name="__main__")


def test_script_with_saved_baseline(example, tmp_path, monkeypatch, capsys):
    bugs, baseline = example
    saved = write_baseline_csv(baseline, tmp_path / "baseline.csv")
    out = tmp_path / "reports"
    run_script(monkeypatch, "--baseline-csv", saved, "--ours", bugs, "--out", out)
    printed = capsys.readouterr().out
    # Same as running live: 6 pairs, 2 agree (F.java: both empty)
    assert "33.3%" in printed
    assert (out / "comparison.csv").exists()
    assert (out / "disagreements.csv").exists()


def test_script_needs_a_repo_or_saved_baseline(monkeypatch):
    with pytest.raises(SystemExit) as exit_info:
        run_script(monkeypatch)
    assert exit_info.value.code == 2


def test_script_reports_missing_ours_csv(tmp_path, monkeypatch, capsys):
    saved = write_baseline_csv({}, tmp_path / "baseline.csv")
    with pytest.raises(SystemExit) as exit_info:
        run_script(
            monkeypatch, "--baseline-csv", saved, "--ours", tmp_path / "nope.csv"
        )
    assert exit_info.value.code == 1
    assert capsys.readouterr().err.startswith("error:")


@pytest.mark.parametrize("as_url", [False, True], ids=["path", "url"])
def test_script_accepts_a_path_or_url(git_repo, tmp_path, monkeypatch, capsys, as_url):
    monkeypatch.setattr(config, "RAW_DATA_DIR", tmp_path / "raw")
    bug = git_repo.commit("add A", {"A.java": ["class A {", "  int x = 1;", "}"]})
    fix = git_repo.commit("fix x", {"A.java": ["class A {", "  int x = 2;", "}"]})
    ours = write_bugs(tmp_path / "bugs.csv", [(fix, "A.java", 2, bug)])
    repo = Path(git_repo.path)
    run_script(
        monkeypatch,
        repo.as_uri() if as_url else repo,
        "--ours",
        ours,
        "--out",
        tmp_path / "out",
    )
    assert "agreement       100.0%" in capsys.readouterr().out
    assert (tmp_path / "raw").exists() == as_url  # only a URL is cloned


def test_script_wrong_path_is_a_clear_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "RAW_DATA_DIR", tmp_path / "raw")
    with pytest.raises(SystemExit) as exit_info:
        run_script(monkeypatch, tmp_path / "nope", "--out", tmp_path / "out")
    assert exit_info.value.code == 1
    assert "error: could not clone" in capsys.readouterr().err


def test_script_folder_that_is_not_a_repo_is_a_clear_error(
    tmp_path, monkeypatch, capsys
):
    with pytest.raises(SystemExit) as exit_info:
        run_script(monkeypatch, tmp_path, "--out", tmp_path / "out")
    assert exit_info.value.code == 1
    assert "not a git repository" in capsys.readouterr().err
