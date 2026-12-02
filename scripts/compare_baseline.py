"""Compare our results with the git-blame baseline. Owner: C.

    uv run python scripts/compare_baseline.py <repo-path> --ours reports/bugs.csv

Prints the count of each case and the agreement %, and writes
reports/comparison.csv and reports/disagreements.csv.
"""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare ours with git-blame SZZ.")
    parser.add_argument("repo_path", help="local path of the git repo")
    parser.add_argument("--ours", default="reports/bugs.csv", help="our results")
    parser.parse_args()
    raise SystemExit("not implemented yet (C)")


if __name__ == "__main__":
    main()
