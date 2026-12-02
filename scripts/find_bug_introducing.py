"""Find bug-introducing commits in a repo with our line mapping.

    uv run python scripts/find_bug_introducing.py <repo-url-or-path>

-> reports/bugs.csv
"""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Find bug-introducing commits.")
    parser.add_argument("repo", help="git repo URL or local path")
    parser.parse_args()
    raise SystemExit("not implemented yet")


if __name__ == "__main__":
    main()
