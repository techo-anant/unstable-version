"""Write the results to reports/bugs.csv. Owner: A.

BUGS_CSV_COLUMNS is the format C's comparison reads, so changing it needs
A and C to agree.
"""

from collections.abc import Iterable
from pathlib import Path

from linemapper.bug_tracking.models import BugResult

BUGS_CSV_COLUMNS = (
    "fix_hash",
    "fix_date",
    "file",
    "line_no",
    "text",
    "introducing_hash",
    "introducing_date",
    "steps_back",
)


def write_bugs_csv(
    results: Iterable[BugResult], fix_dates: dict[str, str], out: str | Path
) -> Path:
    """Write one row per result (columns: BUGS_CSV_COLUMNS); return the path."""
    raise NotImplementedError("A: report.write_bugs_csv")
