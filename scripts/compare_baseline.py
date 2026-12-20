"""Compare our results with the git-blame baseline.

    uv run python scripts/compare_baseline.py <repo-path> --ours reports/bugs.csv
    uv run python scripts/compare_baseline.py <repo-path> --limit N  # same N as ours
    uv run python scripts/compare_baseline.py --baseline-csv reports/baseline.csv

With a repo path, finds the fix commits (fix_finder.find_fix_commits), runs the
baseline on them and saves reports/baseline.csv. With --baseline-csv, reuses a
saved baseline instead. Pass the same --limit as find_bug_introducing.py so both
methods see exactly the same fix commits. Then prints the count of each case and
the agreement %, and writes reports/comparison.csv and reports/disagreements.csv.
"""

import argparse
import sys

from linemapper.bug_tracking.baseline import (
    blame_all,
    read_baseline_csv,
    write_baseline_csv,
)
from linemapper.bug_tracking.compare_baseline import (
    CASES,
    compare,
    write_comparison_csv,
    write_disagreements_csv,
)
from linemapper.config import PROJECT_ROOT

REPORTS_DIR = PROJECT_ROOT / "reports"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare ours with git-blame SZZ.")
    parser.add_argument("repo_path", nargs="?", help="local path of the git repo")
    parser.add_argument(
        "--ours", default=REPORTS_DIR / "bugs.csv", help="our results (bugs.csv)"
    )
    parser.add_argument(
        "--baseline-csv", help="reuse a saved baseline.csv instead of running git blame"
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="only the first N fix commits (use the same N as find_bug_introducing.py)",
    )
    parser.add_argument("--out", default=REPORTS_DIR, help="folder for the CSVs")
    args = parser.parse_args()
    if not args.repo_path and not args.baseline_csv:
        parser.error("give a repo path, or --baseline-csv")

    if args.baseline_csv:
        baseline = read_baseline_csv(args.baseline_csv)
    else:
        from linemapper.bug_tracking.fix_finder import find_fix_commits

        fixes = find_fix_commits(args.repo_path)[: args.limit]
        baseline = blame_all(args.repo_path, fixes)
        print(write_baseline_csv(baseline, f"{args.out}/baseline.csv"), file=sys.stderr)

    try:
        result = compare(args.ours, baseline)
    except (FileNotFoundError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")

    for case in CASES:
        print(f"{case:15} {result['counts'][case]:6}")
    print(f"{'total':15} {result['total']:6}")
    print(f"{'agreement':15} {result['agreement']:5.1f}%")
    print(write_comparison_csv(result, f"{args.out}/comparison.csv"), file=sys.stderr)
    print(
        write_disagreements_csv(result, f"{args.out}/disagreements.csv"),
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
