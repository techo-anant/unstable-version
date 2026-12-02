"""Find bug-fix commits: keyword filter + noise filters.

Settings: config.BUG_KEYWORDS, config.CODE_EXTENSIONS, config.MAX_FILES_PER_FIX.
"""

from pathlib import Path

from linemapper.bug_tracking.models import FixCommit


def is_fix_message(message: str) -> bool:
    """True if the commit message contains one of config.BUG_KEYWORDS."""
    raise NotImplementedError("fix_finder.is_fix_message is not implemented yet")


def find_fix_commits(repo_path: str | Path) -> list[FixCommit]:
    """Every bug-fix commit in the repo, after the keyword and noise filters.

    FixCommit.files keeps only code files (config.CODE_EXTENSIONS); commits
    touching more than config.MAX_FILES_PER_FIX of them are skipped as noise.
    """
    raise NotImplementedError("fix_finder.find_fix_commits is not implemented yet")
