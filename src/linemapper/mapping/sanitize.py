"""Sanitize lines before mapping: collapse whitespace and lowercase. Algorithm side."""


def sanitize_line(line: str) -> str:
    """Collapse whitespace runs to one space, strip the ends, and lowercase."""
    return " ".join(line.split()).lower()


def sanitize(lines: list[str]) -> list[str]:
    """Sanitize each line; output has the same length and order as the input."""
    return [sanitize_line(line) for line in lines]
