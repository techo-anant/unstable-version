"""Read a file into one string per line, for the algorithm."""

from pathlib import Path


def read_lines(path: str | Path) -> list[str]:
    """Return the file's lines with only the newline removed.

    Blank lines become "", so list position + 1 is always the line number.
    """
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = text.split("\n")  # not splitlines(): it also splits on form feeds
    if lines[-1] == "":  # the file ended with a newline
        lines.pop()
    return lines
