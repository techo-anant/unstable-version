from linemapper.evaluation.dataset import read_xml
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
