# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!--
How to add an entry:
- Add it under [Unreleased], in the right category, at the BOTTOM of that category.
- Categories (in this order, omit empty ones): Added, Changed, Deprecated, Removed, Fixed, Security.
- One change per bullet, written for people (what changed, not how).
- End with a reference and author: (#PR, @github-handle).
- Breaking changes start with **BREAKING:** and say what others must do.
- Dates use YYYY-MM-DD.
-->

## [Unreleased]

### Added

- Git-blame SZZ baseline for goal 3: for each bug-fix commit, finds the commits that last touched the lines it changed, and saves them to `reports/baseline.csv`. (#21, @techo-anant)
- `scripts/compare_baseline.py` compares our bug-introducing commits with the git-blame baseline: prints how often they agree, overlap or differ, and saves `reports/comparison.csv` and `reports/disagreements.csv` for manual checking. (#22, @techo-anant)
- Finding the lines a bug fix deleted or edited, from a line mapping of the file before and after the fix; blank and comment lines are skipped the same way as in the git-blame baseline. (#24, #25, @dignesh1207)
- Bug-fix commits are now found in a git repo (by keyword, skipping merges and commits that touch no code or too much code), and goal 3 can read any file at any commit and follow a file's history back through renames. (#26, @MarkeKy)
- Each buggy line is now followed back through the file's history to the commit that introduced it, even if it was moved, re-indented or its file renamed since. (#27, @dignesh1207)
- `scripts/find_bug_introducing.py <repo> [--limit N]` runs goal 3 end to end: finds the bug-fix commits, follows each line they changed back to the commit that introduced it, and saves one row per line to `reports/bugs.csv`, ready for `compare_baseline.py`. (#28, @MarkeKy)
- Our own line-tracking dataset in `dataset/`: pairs of Python file versions from a real project's history, with line mappings decided and checked by hand, scored with `compare.py dataset` (90.3%). `tests/test_dataset.py` checks the mapping rules, the task minimums, and that every XML matches its sheet. (#29, @MarkeKy)
- `compare.py` and `scripts/tune.py` accept version files with any extension (`X_1.java`, `X_1.py`, ...), not only `.java`. (#29, @MarkeKy)
- Five more pairs in `dataset/`, adding JavaScript, PHP and HTML files: 10 pairs and 148 mappings in total (average score 92.2%). (#31, @dignesh1207)

### Fixed

- `lm.py` now prints the mapping as a table (old file line, new file line, -1 for no match) before the path of the saved XML, instead of only the path. (#32, @dignesh1207)
- `scripts/compare_baseline.py` accepts `--limit N`, so the baseline runs on the same first N bug-fix commits as `find_bug_introducing.py --limit N` and the two results can be compared fairly. (#32, @dignesh1207)
- Every XML in `dataset/` now also has version 1 (the old file mapped to itself), like `eclipseTest`, so `compare.py` runs its sanity check on our dataset too. Scores don't change. (#33, @dignesh1207)
- `scripts/compare_baseline.py` accepts a repo URL as well as a local path, like `find_bug_introducing.py`, and prints a clear error for a wrong path or URL instead of a traceback. (#34, @dignesh1207)

## [0.2.0] - 2026-12-01

### Added

- Unchanged lines between two file versions are now matched exactly before the fuzzy matching steps. (#6, @MarkeKy)
- `lm.py <v1> <v2> <out_dir>` maps lines of v1 to v2 and saves the result as dataset-style XML. (#4, @techo-anant)
- `compare.py <dataset_dir>` scores the mapping on every test in a dataset and prints % correct per file and the average. (#4, @techo-anant)
- Starting algorithm settings from the LHDiff paper in `config.py` (weights, threshold, context window, top-k), and a choice of content and context similarity method by name, so method combinations can be compared. (#4, @techo-anant)
- Sanitize lines before mapping: collapse whitespace and lowercase. (#5, @dignesh1207)
- SimHash fingerprints for lines, so similar lines can be found quickly. (#8, @dignesh1207)
- Four content similarity methods to choose from by name: Levenshtein (default), Damerau-Levenshtein, LCS, and difflib ratio. (#9, @dignesh1207)
- Cosine context similarity, which compares the lines around a line and can be chosen by name. (#11, @MarkeKy)
- Each changed line is compared only with the most similar new lines (top-k by SimHash), which keeps matching fast. (#12, @MarkeKy)
- N-gram context similarity, which also takes the order of the surrounding code into account and can be chosen by name. (#13, @MarkeKy)
- Full line mapping with `LineMapper`: every line of v1 is now mapped to its line in v2, or marked deleted (-1), so `lm.py` and `compare.py` run end to end. (#14, @techo-anant)
- `scripts/tune.py` tries every similarity method, weight, threshold and size on a dataset and saves all settings and results as CSV in `reports/`. (#16, @techo-anant)
- Lines merged into one (or one line split into several) between versions are now matched, so a statement reformatted across several lines is no longer reported as deleted. Average score on `eclipseTest`: 82.8% to 87.2%. (#17, @techo-anant)
- `scripts/tune.py joins` tunes the merged-and-split-line settings. (#17, @techo-anant)

### Changed

- Default settings are now tuned on `eclipseTest`: n-gram context similarity instead of cosine and a match threshold of 0.55 instead of 0.45, raising the average score from 77.3% to 82.8%. (#16, @techo-anant)

### Fixed

- `compare.py` now prints a clear error and stops when the dataset folder is missing, has no answer files, or has a missing or broken file, instead of printing nothing or a traceback. (#15, @techo-anant)

## [0.1.0] - 2026-11-02

### Added

- Initial project setup. (@techo-anant)

[Unreleased]: https://github.com/techo-anant/unstable-version/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/techo-anant/unstable-version/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/techo-anant/unstable-version/releases/tag/v0.1.0
