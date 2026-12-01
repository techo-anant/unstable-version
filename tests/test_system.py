from linemapper.cli import run
from linemapper.evaluation.compare import evaluate, score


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
