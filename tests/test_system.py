import sys

import pytest

from linemapper.cli import run
from linemapper.evaluation import compare
from linemapper.evaluation.compare import DatasetError, evaluate, score


class SameNumberMapper:
    """Fake algorithm: maps line i to line i if v2 is long enough, else -1."""

    def __init__(self, old_lines, new_lines):
        self.old, self.new = old_lines, new_lines

    def map(self):
        n = len(self.new)
        return [(i, i if i <= n else -1) for i in range(1, len(self.old) + 1)]


def test_run_writes_named_xml(tmp_path):
    (tmp_path / "A_1.java").write_text("a\nb\n")
    (tmp_path / "A_2.java").write_text("a\n")
    out = run(
        tmp_path / "A_1.java", tmp_path / "A_2.java", tmp_path / "out", SameNumberMapper
    )
    assert out.name == "A_1_to_A_2.xml"
    assert out.exists()


def test_score_accepts_either_answer():
    expected = {1: {1}, 2: {2, 3}, 3: {-1}}
    ours = {1: {1}, 2: {3}, 3: {5}}
    assert score(expected, ours) == 2


def test_evaluate_skips_version_1(tmp_path):
    (tmp_path / "A_1.java").write_text("a\nb\n")
    (tmp_path / "A_2.java").write_text("a\nb\n")
    (tmp_path / "A.xml").write_text(
        '<TEST FILE="A.java">'
        '<VERSION NUMBER="1"><LOCATION ORIG="1" NEW="2" /></VERSION>'
        '<VERSION NUMBER="2"><LOCATION ORIG="1" NEW="1" />'
        '<LOCATION ORIG="2" NEW="-1" /></VERSION>'
        "</TEST>"
    )
    # version 1 is wrong on purpose: it must not count towards the score
    assert evaluate(tmp_path, tmp_path / "out", SameNumberMapper) == {"A": 50.0}


def _write_test(folder, versions=(1, 2), xml=None):
    """One dataset test "A": A_1.java ... and an A.xml asking for `versions`."""
    for version in versions:
        (folder / f"A_{version}.java").write_text("a\n")
    if xml is None:
        xml = "".join(
            f'<VERSION NUMBER="{v}"><LOCATION ORIG="1" NEW="1" /></VERSION>'
            for v in versions
        )
        xml = f'<TEST FILE="A.java">{xml}</TEST>'
    (folder / "A.xml").write_text(xml)


def test_evaluate_missing_folder_says_to_unzip(tmp_path):
    with pytest.raises(DatasetError, match="(?s)not found.*unzip"):
        evaluate(tmp_path / "nope", tmp_path / "out", SameNumberMapper)


def test_evaluate_folder_without_xml_is_an_error(tmp_path):
    (tmp_path / "A_1.java").write_text("a\n")
    with pytest.raises(DatasetError, match=r"no answer files"):
        evaluate(tmp_path, tmp_path / "out", SameNumberMapper)


def test_evaluate_missing_java_file_names_it(tmp_path):
    _write_test(tmp_path)
    (tmp_path / "A_2.java").unlink()
    with pytest.raises(DatasetError, match=r"A.xml version 2 needs A_2\.<ext>"):
        evaluate(tmp_path, tmp_path / "out", SameNumberMapper)


def test_evaluate_any_extension(tmp_path):
    _write_test(tmp_path)
    for n in (1, 2):  # same test with .py files instead of .java
        java = tmp_path / f"A_{n}.java"
        java.rename(java.with_suffix(".py"))
    assert evaluate(tmp_path, tmp_path / "out", SameNumberMapper)


def test_evaluate_two_files_for_one_version(tmp_path):
    _write_test(tmp_path)
    (tmp_path / "A_2.py").write_text("x\n")
    with pytest.raises(DatasetError, match="more than one file for A version 2"):
        evaluate(tmp_path, tmp_path / "out", SameNumberMapper)


@pytest.mark.parametrize(
    "xml",
    [
        "<TEST><VERSION",  # cut off
        '<TEST><VERSION><LOCATION ORIG="1" NEW="1" /></VERSION></TEST>',  # no NUMBER
        '<TEST><VERSION NUMBER="x"></VERSION></TEST>',  # not a number
    ],
)
def test_evaluate_broken_xml_names_the_file(tmp_path, xml):
    _write_test(tmp_path, xml=xml)
    with pytest.raises(DatasetError, match="A.xml can't be read"):
        evaluate(tmp_path, tmp_path / "out", SameNumberMapper)


def _run_main(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["compare.py", *map(str, args)])
    with pytest.raises(SystemExit) as exit_info:
        compare.main()
    return exit_info.value.code


def test_main_reports_error_without_traceback(tmp_path, monkeypatch, capsys):
    assert _run_main(monkeypatch, tmp_path / "nope") == 1
    assert capsys.readouterr().err.startswith("error: dataset folder not found")


def test_main_with_only_version_1_has_nothing_to_score(tmp_path, monkeypatch, capsys):
    _write_test(tmp_path, versions=(1,))
    monkeypatch.setattr(compare, "evaluate", lambda *a: {})
    assert _run_main(monkeypatch, tmp_path, "--out", tmp_path / "out") == 1
    assert "nothing to score" in capsys.readouterr().err
