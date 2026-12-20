import pytest

from linemapper.evaluation.dataset import read_xml, version_file
from linemapper.formatting.xml_writer import write_xml


def test_write_then_read_gives_same_pairs(tmp_path):
    out = tmp_path / "out.xml"
    write_xml([(1, 1), (2, 3), (3, -1)], out, file_name="A_1.java")
    assert read_xml(out) == {2: {1: {1}, 2: {3}, 3: {-1}}}


def test_line_listed_twice_keeps_both_answers(tmp_path):
    f = tmp_path / "X.xml"
    f.write_text(
        '<TEST FILE="X.java"><VERSION NUMBER="1">'
        '<LOCATION ORIG="7" NEW="7" /><LOCATION ORIG="7" NEW="8" />'
        "</VERSION></TEST>"
    )
    assert read_xml(f) == {1: {7: {7, 8}}}


def test_version_file_any_extension(tmp_path):
    (tmp_path / "A_1.java").write_text("a\n")
    (tmp_path / "B_1.py").write_text("b\n")
    assert version_file(tmp_path, "A", 1) == tmp_path / "A_1.java"
    assert version_file(tmp_path, "B", 1) == tmp_path / "B_1.py"


def test_version_file_missing_is_none(tmp_path):
    (tmp_path / "A_10.java").write_text("a\n")  # version 10, not 1
    (tmp_path / "A_1.xml").write_text("<TEST />")  # answers, not a version
    assert version_file(tmp_path, "A", 1) is None


def test_version_file_two_matches_is_an_error(tmp_path):
    (tmp_path / "A_1.java").write_text("a\n")
    (tmp_path / "A_1.py").write_text("a\n")
    with pytest.raises(ValueError, match="A_1.java, A_1.py"):
        version_file(tmp_path, "A", 1)
