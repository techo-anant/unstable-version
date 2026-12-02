"""Goal 3: find the commits that introduced bugs, using our line mapping.

Pipeline (owner in brackets; see docs/reference/architecture.md, section 6):

    MINING       (A)  repo -> commits -> keyword + noise filters -> fix commits
    BUGGY LINES  (B)  LineMapper(before_fix, after_fix) -> changed lines in before_fix
    TRACE BACK   (B)  walk older versions with LineMapper -> bug-introducing commit
    REPORT       (A)  results -> reports/bugs.csv
    BASELINE     (C)  PyDriller git-blame SZZ on the same fixes
    COMPARISON   (C)  ours vs baseline -> agreement % + disagreements.csv

Shared data shapes are in models.py. Only repo.py and baseline.py import PyDriller.
"""
