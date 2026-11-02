"""Check that commit messages follow Conventional Commits.

Used by pre-commit in two stages:
- commit-msg: git passes the message file path; checks that one message.
- pre-push:   no arguments; checks every commit being pushed that is not
              already on the remote.

Also used by CI, which sets PRE_COMMIT_FROM_REF / PRE_COMMIT_TO_REF to check
every commit in a pull request.
"""

import os
import re
import subprocess
import sys

TYPES = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
)
HEADER_RE = re.compile(
    rf"^(?P<type>{'|'.join(TYPES)})"  # type
    r"(\((?P<scope>[a-z0-9][a-z0-9-]*)\))?"  # optional (scope)
    r"(?P<breaking>!)?"  # optional !
    r": (?P<summary>\S.*)$"  # ": summary"
)
MAX_HEADER_LENGTH = 72
# Messages git creates itself; always allowed.
GIT_GENERATED_RE = re.compile(r'^(Merge |Revert ")')
# Temporary commits for `git rebase --autosquash`; allowed locally, not on push.
AUTOSQUASH_RE = re.compile(r"^(fixup|squash|amend)! ")
SCISSORS = "# ------------------------ >8 ------------------------"


def check_message(message: str, allow_autosquash: bool) -> list[str]:
    """Return a list of problems with the message (empty if valid)."""
    lines = message.splitlines()
    if not lines:
        return []  # empty message: git aborts the commit itself
    header = lines[0]

    if GIT_GENERATED_RE.match(header):
        return []
    if AUTOSQUASH_RE.match(header):
        if allow_autosquash:
            return []
        return ["fixup!/squash! commits must be squashed before pushing"]

    errors = []
    match = HEADER_RE.match(header)
    if not match:
        errors.append(
            "header must look like: <type>(<scope>): <summary>\n"
            f"      allowed types: {', '.join(TYPES)}\n"
            "      scope is optional, lowercase, e.g. (auth), (api)"
        )
    else:
        if match["summary"].endswith("."):
            errors.append("summary must not end with a period")
        if match["summary"] != match["summary"].strip():
            errors.append("summary has extra whitespace")
    if len(header) > MAX_HEADER_LENGTH:
        errors.append(f"header is {len(header)} characters (max {MAX_HEADER_LENGTH})")
    if len(lines) > 1 and lines[1].strip():
        errors.append("second line must be blank (separates header from body)")
    mentions_breaking = re.search(
        r"^breaking[ -]change:", message, re.IGNORECASE | re.MULTILINE
    )
    has_valid_footer = re.search(r"^BREAKING[ -]CHANGE: ", message, re.MULTILINE)
    if mentions_breaking and not has_valid_footer:
        errors.append("breaking change footer must be exactly 'BREAKING CHANGE: '")
    return errors


def clean(raw: str) -> str:
    """Remove git comment lines, like git does when it saves the message."""
    raw = raw.split(SCISSORS)[0]
    lines = [line for line in raw.splitlines() if not line.startswith("#")]
    return "\n".join(lines).strip()


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, check=True
    ).stdout


def commits_to_push() -> list[str]:
    """Commits in FROM_REF..TO_REF, or (without FROM_REF) not on any remote."""
    from_ref = os.environ.get("PRE_COMMIT_FROM_REF")
    to_ref = os.environ.get("PRE_COMMIT_TO_REF", "HEAD")
    try:
        git("rev-parse", "--verify", "--quiet", f"{to_ref}^{{commit}}")
    except subprocess.CalledProcessError:
        return []  # no commits yet (e.g. a manual run in a fresh repo)
    if from_ref:
        return git("rev-list", "--reverse", f"{from_ref}..{to_ref}").split()
    return git("rev-list", "--reverse", to_ref, "--not", "--remotes").split()


def report(label: str, message: str, errors: list[str]) -> None:
    print(f"\n✗ {label}")
    print(f"  message: {message.splitlines()[0] if message else '(empty)'}")
    for error in errors:
        print(f"    - {error}")


def main() -> int:
    failed = False

    if len(sys.argv) > 1:  # commit-msg stage
        with open(sys.argv[1], encoding="utf-8") as f:
            message = clean(f.read())
        errors = check_message(message, allow_autosquash=True)
        if errors:
            report(
                "Commit message does not follow Conventional Commits", message, errors
            )
            failed = True
    else:  # pre-push stage
        for sha in commits_to_push():
            message = git("log", "-1", "--format=%B", sha).strip()
            errors = check_message(message, allow_autosquash=False)
            if errors:
                report(f"Commit {sha[:7]}", message, errors)
                failed = True

    if failed:
        print(
            "\nSee docs/pre-contribution/conventional-commits.md for the format and\n"
            "docs/reference/knowledge.md (Part 2) for how to fix commit messages."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
