"""Find bug-introducing commits in a repo with our line mapping.

    uv run python scripts/find_bug_introducing.py <repo-url-or-path> [--limit N]

-> reports/bugs.csv (or --out). For each bug-fix commit (oldest first), finds
the lines it changed or deleted, follows each one back to the commit that
introduced it, and writes one row per line. Progress goes to stderr.
"""

import argparse
import subprocess
import sys
from collections.abc import Callable

from linemapper.bug_tracking.changed_lines import buggy_lines
from linemapper.bug_tracking.fix_finder import find_fix_commits
from linemapper.bug_tracking.models import BugResult, FixCommit
from linemapper.bug_tracking.repo import file_at, open_repo
from linemapper.bug_tracking.report import write_bugs_csv
from linemapper.bug_tracking.tracer import trace
from linemapper.config import PROJECT_ROOT

DEFAULT_OUT = PROJECT_ROOT / "reports" / "bugs.csv"


def results_for_fix(repo, fix: FixCommit) -> list[BugResult]:
    """Trace every buggy line of one fix. A file the fix added has no buggy lines;
    a file it deleted has all its lines buggy (missing side = empty file)."""
    results = []
    for file in fix.files:
        before = file_at(repo, fix.parent_hash, file) or []
        after = file_at(repo, fix.hash, file) or []
        results += [trace(repo, line) for line in buggy_lines(fix, file, before, after)]
    return results


def find_bugs(
    repo, fixes: list[FixCommit], progress: Callable[[str], None] = lambda _: None
) -> list[BugResult]:
    """Results for every fix, in order (fixes oldest first, then file, then line)."""
    results = []
    for i, fix in enumerate(fixes, 1):
        progress(f"fix {i}/{len(fixes)} {fix.hash[:10]} ({len(fix.files)} files)")
        results += results_for_fix(repo, fix)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Find bug-introducing commits.")
    parser.add_argument("repo", help="git repo URL or local path")
    parser.add_argument(
        "--limit", type=int, help="only the first N fix commits (oldest first)"
    )
    parser.add_argument("--out", default=DEFAULT_OUT, help="CSV to write")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1")

    try:
        repo = open_repo(args.repo)
    except ValueError as error:
        parser.exit(1, f"error: {error}\n")
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"error: could not clone {args.repo}: {error.stderr.strip()}\n")

    fixes = find_fix_commits(repo)[: args.limit]

    def progress(message: str) -> None:
        print(message, file=sys.stderr)

    results = find_bugs(repo, fixes, progress)
    out = write_bugs_csv(results, {fix.hash: fix.date for fix in fixes}, args.out)

    traced = sum(r.introducing_hash is not None for r in results)
    print(f"fix commits   {len(fixes):6}")
    print(f"buggy lines   {len(results):6}")
    print(f"traced        {traced:6}")
    print(f"not traced    {len(results) - traced:6}")
    print(out, file=sys.stderr)


if __name__ == "__main__":
    main()
