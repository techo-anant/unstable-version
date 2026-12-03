"""Write the results to reports/bugs.csv.

BUGS_CSV_COLUMNS is the format compare_baseline.py reads, so a change here
must be made there too.
"""

import csv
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
    """Write one row per result (columns: BUGS_CSV_COLUMNS); return the path.

    fix_dates maps fix hash -> the fix's ISO date (BugResult has no fix date).
    None is written as an empty cell, so an untraced line has an empty
    introducing_hash, as compare_baseline.read_ours expects. Rows keep the
    order of `results`; the file is UTF-8 with \\n line endings on every OS.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(BUGS_CSV_COLUMNS)
        for r in results:
            writer.writerow(
                [
                    r.fix_hash,
                    fix_dates.get(r.fix_hash, ""),
                    r.file,
                    r.line_no,
                    r.text,
                    r.introducing_hash or "",
                    r.introducing_date or "",
                    r.steps_back,
                ]
            )
    return out
