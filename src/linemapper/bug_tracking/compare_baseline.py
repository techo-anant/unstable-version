"""Compare our bug-introducing commits with the git-blame baseline. Owner: C.

For each (fix_hash, file), our set is the distinct introducing_hash values in
reports/bugs.csv (untraced lines, with an empty introducing_hash, add nothing);
the baseline set comes from baseline.blame_szz / blame_all. Every pair found by
either side is compared; a side without the pair counts as an empty set. Each
pair is put in one of CASES. As in the team plan, two empty sets are equal, so
a pair where neither method found anything counts as "agree".
"""

import csv
from pathlib import Path

CASES = (
    "agree",  # our set == baseline set (including both empty)
    "overlap",  # some commits in common, not all
    "disagree",  # no commits in common
    "ours_only",  # we found something, baseline found nothing
    "baseline_only",  # baseline found something, we found nothing
)

COMPARISON_CSV_COLUMNS = ("fix_hash", "file", "case", "ours", "baseline", "line_nos")
# disagreements.csv adds a column for the manual check: ours, baseline,
# both wrong, or unclear.
DISAGREEMENTS_CSV_COLUMNS = (*COMPARISON_CSV_COLUMNS, "manual_check")

_NEEDED_COLUMNS = ("fix_hash", "file", "line_no", "introducing_hash")

Pairs = dict[str, dict[str, set[str]]]  # fix hash -> file -> introducing hashes


def classify(ours: set[str], baseline: set[str]) -> str:
    """Which of CASES one (fix_hash, file) pair falls in."""
    if ours == baseline:
        return "agree"
    if not baseline:
        return "ours_only"
    if not ours:
        return "baseline_only"
    if ours & baseline:
        return "overlap"
    return "disagree"


def read_ours(ours_csv: str | Path) -> tuple[Pairs, dict[tuple[str, str], list[int]]]:
    """Read reports/bugs.csv: our introducing hashes and buggy line numbers per pair."""
    ours: Pairs = {}
    lines: dict[tuple[str, str], list[int]] = {}
    with Path(ours_csv).open(newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in _NEEDED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{ours_csv} is missing columns: {', '.join(missing)}")
        for row in reader:
            hashes = ours.setdefault(row["fix_hash"], {}).setdefault(row["file"], set())
            if row["introducing_hash"]:
                hashes.add(row["introducing_hash"])
            lines.setdefault((row["fix_hash"], row["file"]), []).append(
                int(row["line_no"])
            )
    return ours, lines


def compare(ours_csv: str | Path, baseline: Pairs) -> dict:
    """Compare ours with the baseline for every (fix_hash, file) pair.

    baseline maps fix hash -> file -> introducing hashes. Returns:
    - "counts": number of pairs in each of CASES
    - "total": number of pairs compared
    - "agreement": agree / total, in % (0 if there are no pairs)
    - "rows": one dict per pair (COMPARISON_CSV_COLUMNS), sorted
    """
    ours, lines = read_ours(ours_csv)
    pairs = sorted(
        {(fix, file) for side in (ours, baseline) for fix in side for file in side[fix]}
    )
    counts = dict.fromkeys(CASES, 0)
    rows = []
    for fix, file in pairs:
        ours_set = ours.get(fix, {}).get(file, set())
        baseline_set = baseline.get(fix, {}).get(file, set())
        case = classify(ours_set, baseline_set)
        counts[case] += 1
        rows.append(
            {
                "fix_hash": fix,
                "file": file,
                "case": case,
                "ours": ";".join(sorted(ours_set)),
                "baseline": ";".join(sorted(baseline_set)),
                "line_nos": ";".join(map(str, sorted(lines.get((fix, file), [])))),
            }
        )
    total = len(rows)
    agreement = 100 * counts["agree"] / total if total else 0.0
    return {"counts": counts, "total": total, "agreement": agreement, "rows": rows}


def _write(rows: list[dict], columns: tuple[str, ...], out: str | Path) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=columns, lineterminator="\n", restval=""
        )
        writer.writeheader()
        writer.writerows(rows)
    return out


def write_comparison_csv(result: dict, out: str | Path) -> Path:
    """Write reports/comparison.csv: every pair compared."""
    return _write(result["rows"], COMPARISON_CSV_COLUMNS, out)


def write_disagreements_csv(result: dict, out: str | Path) -> Path:
    """Write reports/disagreements.csv: every pair except "agree", for manual checking.

    The manual_check column is left empty, to fill in by hand.
    """
    rows = [row for row in result["rows"] if row["case"] != "agree"]
    return _write(rows, DISAGREEMENTS_CSV_COLUMNS, out)
