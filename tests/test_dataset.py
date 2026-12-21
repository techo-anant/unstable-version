"""Checks for our own dataset in dataset/."""

import csv
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from linemapper.evaluation.dataset import read_xml, version_file
from linemapper.preprocessing.read import read_lines

ROOT = Path(__file__).parents[1]
DATASET = ROOT / "dataset"
TYPES = {
    "unchanged",
    "modified",
    "moved",
    "moved+modified",
    "deleted",
    "merged",
    "split",
}

with (DATASET / "sources.csv").open(encoding="utf-8") as f:
    SOURCES = list(csv.DictReader(f))
NAMES = [s["name"] for s in SOURCES]


def sheet_rows(name):
    """A sheet's filled rows as (orig, new, type), skipping rows with no `new`."""
    with (DATASET / "sheets" / f"{name}.csv").open(encoding="utf-8-sig") as f:
        return [
            (int(r["orig"]), int(r["new"]), r["type"].strip())
            for r in csv.DictReader(f)
            if r["new"].strip()
        ]


def test_every_pair_has_both_versions_a_sheet_and_an_xml():
    assert len(SOURCES) >= 5
    for name in NAMES:
        for version in (1, 2):
            assert version_file(DATASET, name, version), name
        assert (DATASET / "sheets" / f"{name}.csv").is_file(), name
        assert (DATASET / f"{name}.xml").is_file(), name
    assert sorted(p.stem for p in DATASET.glob("*.xml")) == sorted(NAMES)


def test_meets_the_task_minimums():
    mappings = sum(len(read_xml(DATASET / f"{n}.xml")[2]) for n in NAMES)
    assert len(NAMES) >= 5, "at least 5 file pairs"
    assert mappings >= 50, "at least 50 verified mappings"


@pytest.mark.parametrize("name", NAMES)
def test_sheet_follows_the_rules(name):
    old = len(read_lines(version_file(DATASET, name, 1)))
    new = len(read_lines(version_file(DATASET, name, 2)))
    rows = sheet_rows(name)
    for orig, new_line, kind in rows:
        assert kind in TYPES, f"orig {orig}: unknown type {kind!r}"
        assert 1 <= orig <= old, f"orig {orig} is not a line of v1"
        assert new_line == -1 or 1 <= new_line <= new, f"orig {orig}: bad new line"
        assert (new_line == -1) == (kind == "deleted"), f"orig {orig}: -1 iff deleted"
    origs = Counter(orig for orig, _, _ in rows)
    assert not [o for o, c in origs.items() if c > 1], "a v1 line is listed twice"
    shared = Counter(n for _, n, _ in rows if n != -1)
    for line, count in shared.items():
        if count > 1:
            kinds = {k for _, n, k in rows if n == line}
            assert kinds == {"merged"}, f"v2 line {line} shared but not merged"


@pytest.mark.parametrize("name", NAMES)
def test_xml_matches_its_sheet(name):
    expected = {orig: {new_line} for orig, new_line, _ in sheet_rows(name)}
    itself = {orig: {orig} for orig in expected}  # version 1 is v1 against itself
    assert read_xml(DATASET / f"{name}.xml") == {1: itself, 2: expected}


@pytest.mark.parametrize("source", SOURCES, ids=NAMES)
def test_versions_are_exact_copies_of_the_commits(source):
    repo_name = source["repo"].rsplit("/", 1)[-1]
    repo = ROOT / "data" / "raw" / repo_name
    if not (repo / ".git").exists():
        pytest.skip(f"{repo_name} not cloned into data/raw/")
    for version in (1, 2):
        expected = subprocess.run(
            ["git", "show", f"{source[f'v{version}_commit']}:{source['path']}"],
            cwd=repo,
            capture_output=True,
            check=True,
        ).stdout
        path = version_file(DATASET, source["name"], version)
        assert path.read_bytes() == expected, path.name


def test_compare_runs_on_the_dataset(tmp_path):
    out = subprocess.run(
        ["uv", "run", "python", "compare.py", str(DATASET), "--out", str(tmp_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "Average" in out
    for name in NAMES:
        assert name in out
