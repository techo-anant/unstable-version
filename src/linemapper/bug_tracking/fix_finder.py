"""Find bug-fix commits: keyword filter + noise filters.

Settings: config.BUG_KEYWORDS, config.CODE_EXTENSIONS, config.MAX_FILES_PER_FIX,
read on every call.

A commit is kept only if all of these hold:
- its message contains a keyword at the start of a word, in any case
  ("fixes", "Bugs" count; "prefix", "debug" don't);
- it has exactly one parent: merges are skipped (so parent_hash is the first
  parent, the version git blame uses), and so is the first commit (nothing
  before it to compare with);
- it changes at least one code file (config.CODE_EXTENSIONS);
- it changes at most config.MAX_FILES_PER_FIX code files.

FixCommit.files lists only the code files, spelled with "/" as git does. A
deleted code file is listed under its old path.
"""

import re
from pathlib import Path, PurePath

from pydriller import Repository

from linemapper import config
from linemapper.bug_tracking.models import FixCommit


def is_fix_message(message: str) -> bool:
    """True if the commit message contains one of config.BUG_KEYWORDS.

    Case-insensitive, and the keyword must start a word.
    """
    return any(
        re.search(r"\b" + re.escape(keyword), message, re.IGNORECASE)
        for keyword in config.BUG_KEYWORDS
    )


def _is_code_file(path: str) -> bool:
    return path.lower().endswith(tuple(ext.lower() for ext in config.CODE_EXTENSIONS))


def find_fix_commits(repo_path: str | Path) -> list[FixCommit]:
    """Every bug-fix commit in the repo, after the keyword and noise filters.

    Oldest first. FixCommit.files keeps only code files (config.CODE_EXTENSIONS);
    commits touching more than config.MAX_FILES_PER_FIX of them are skipped as noise.
    """
    fixes: list[FixCommit] = []
    for commit in Repository(str(repo_path), only_no_merge=True).traverse_commits():
        if len(commit.parents) != 1 or not is_fix_message(commit.msg):
            continue
        files: list[str] = []
        for modified in commit.modified_files:
            path = PurePath(modified.new_path or modified.old_path).as_posix()
            if _is_code_file(path) and path not in files:
                files.append(path)
        if not files or len(files) > config.MAX_FILES_PER_FIX:
            continue
        fixes.append(
            FixCommit(
                hash=commit.hash,
                parent_hash=commit.parents[0],
                message=commit.msg,
                date=commit.committer_date.isoformat(),
                files=files,
            )
        )
    return fixes
