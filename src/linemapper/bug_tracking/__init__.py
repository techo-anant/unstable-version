"""Goal 3: find the commits that introduced bugs, using our line mapping.

Pipeline (see docs/reference/architecture.md, section 6):

    MINING       repo -> commits -> keyword + noise filters -> fix commits
    BUGGY LINES  LineMapper(before_fix, after_fix) -> changed lines in before_fix
    TRACE BACK   walk older versions with LineMapper -> bug-introducing commit
    REPORT       results -> reports/bugs.csv
    BASELINE     PyDriller git-blame SZZ on the same fixes
    COMPARISON   ours vs baseline -> agreement % + disagreements.csv

Shared data shapes are in models.py. Only repo.py and baseline.py import PyDriller.
"""
