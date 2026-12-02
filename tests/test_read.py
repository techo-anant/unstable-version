from linemapper.preprocessing.read import read_lines


def test_keeps_blank_and_space_only_lines(tmp_path):
    f = tmp_path / "a.java"
    f.write_text("class A {\n\n    \n}\n")
    assert read_lines(f) == ["class A {", "", "    ", "}"]


def test_no_trailing_newline_and_windows_endings(tmp_path):
    f = tmp_path / "a.java"
    f.write_bytes(b"one\r\ntwo")
    assert read_lines(f) == ["one", "two"]


def test_empty_file(tmp_path):
    f = tmp_path / "a.java"
    f.write_text("")
    assert read_lines(f) == []


def test_split_lines_matches_read_lines(tmp_path):
    from linemapper.preprocessing.read import split_lines

    data = b"one\r\n\r\n  two  \rthree\nfour\x0cfive"
    f = tmp_path / "a.java"
    f.write_bytes(data)
    assert split_lines(data.decode()) == read_lines(f)
    assert split_lines(data.decode()) == ["one", "", "  two  ", "three", "four\x0cfive"]
