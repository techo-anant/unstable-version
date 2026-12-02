"""Shared settings: data paths, similarity methods, weights, threshold, sizes."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Tuned on eclipseTest with scripts/tune.py (results in reports/tuning-*.csv).
# Starting values came from the LHDiff paper (Asaduzzaman et al., ICSM 2013);
# only CONTEXT_METHOD ("cosine") and THRESHOLD (0.45) changed. Re-run tune.py
# after changing the algorithm.

# Default similarity methods: names of entries in the CONTENT / CONTEXT tables in
# mapping/similarity.py. LineMapper uses these unless given others (to compare combos).
CONTENT_METHOD = "levenshtein"
CONTEXT_METHOD = "ngram"

# combined = CONTENT_WEIGHT * content_sim + CONTEXT_WEIGHT * context_sim
CONTENT_WEIGHT = 0.6
CONTEXT_WEIGHT = 0.4
# A candidate counts as a match only if its combined score reaches this.
THRESHOLD = 0.55
# Lines above and below a line that make up its context (for context_sim).
CONTEXT_WINDOW = 4
# Tokens per n-gram for the "ngram" context method (2 = pairs of tokens).
NGRAM_SIZE = 2
# How many SimHash-nearest candidates to score for each leftover line.
TOP_K = 15

# Step 6: merged and split lines (mapping/join_lines.py). Our addition, inspired by
# LHDiff's line-split detection. Tuned with `scripts/tune.py joins`.
# Most lines joined into one when looking for a merge or split (below 2 turns it off).
# Also sets the search window: 2 * MAX_JOIN_LINES lines around the expected spot.
MAX_JOIN_LINES = 8
# Joined lines count as a match only if their content similarity reaches this.
# Real merges score close to 1; lower values add matches nobody can check.
JOIN_THRESHOLD = 0.8

# ---------------------------------------------------------------
# Goal 3: bug-introducing commits (bug_tracking/)
# ---------------------------------------------------------------
# A commit is a bug fix if its message contains one of these (case-insensitive).
BUG_KEYWORDS = ("fix", "bug", "defect", "fixes #", "closes #", "resolves #")
# Only these files count as code; others in a fix commit are ignored.
CODE_EXTENSIONS = (".java",)
# Fix commits touching more code files than this are skipped as noise.
MAX_FILES_PER_FIX = 10
# Most versions walked back (and most commits read) for one file's history.
MAX_HISTORY_DEPTH = 200
