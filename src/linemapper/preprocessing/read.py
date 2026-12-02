"""Read a file into one string per line, for the algorithm."""

from pathlib import Path


def split_lines(text: str) -> list[str]:
    """Split text into lines exactly like read_lines() does with a file.

    Line endings are \\n, \\r\\n or \\r (as when Python reads a file in text
    mode); only they are removed. Blank lines become "", and a final newline
    doesn't add an empty last line. Used for files read from git, so they are
    read the same way as files on disk.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")  # not splitlines(): it also splits on form feeds
    if lines[-1] == "":  # the text ended with a newline
        lines.pop()
    return lines


def read_lines(path: str | Path) -> list[str]:
    """Return the file's lines with only the newline removed.

    Blank lines become "", so list position + 1 is always the line number.
    """
    return split_lines(Path(path).read_text(encoding="utf-8", errors="replace"))
