# Architecture

How the line-mapping tool is put together, as agreed at the team whiteboard session.
Photos of the original board are in [images/](images/).

> **Status:** the system and the full algorithm (steps 0–6, run by `LineMapper`) are implemented and tested.
> The settings are tuned (see [Tuning results](#tuning-results)): `compare.py data/raw/eclipseTest`
> scores **87.2%** on average (77.3% with the LHDiff starting values, 82.8% after tuning,
> 87.2% with step 6, which matches merged and split lines).
> Goal 2: our own dataset is in `dataset/` (see [section 7](#7-goal-2-our-own-dataset-dataset));
> it gives the fair score, since nothing was tuned on it.

---

## 1. The big picture

```mermaid
flowchart TD
    CLI["lm.py v1 v2 out_dir<br/>(lm.sh makes it a terminal command)"]
    subgraph linemapper["src/linemapper/"]
        PRE["preprocessing/<br/>input adapter: raw → processed input"]
        MAP["mapping/<br/>LineMapper class + algorithm"]
        ARR["Array(idx_v1, idx_v2)"]
        FMT["formatting/<br/>output adapter: array → file.xml"]
    end
    OUT["out_dir/file.xml"]

    DS["Given dataset<br/>v1.java, v2.java, expected .xml"]
    LOAD["evaluation/dataset.py<br/>read expected .xml into the same format"]
    CMP["evaluation/compare.py"]
    RES["% correct per file → average<br/>(goal: maximize)"]

    CLI --> PRE --> MAP --> ARR --> FMT --> OUT
    DS --> LOAD --> CMP
    OUT --> CMP --> RES
    RES -. tune the algorithm .-> MAP
```

- **One job per box.** The mapping algorithm only sees clean input and only returns an array of index pairs.
  It doesn't know about files, XML, or the dataset.
- **Adapters on both sides** (the *Adapter pattern*): `preprocessing/` turns raw files into what the algorithm wants,
  `formatting/` turns the algorithm's array into the dataset's XML format.
  If the input or output format changes, only the adapter changes.
- **Evaluation reuses the same format.** Our output and the expected answer are both read into the same structure,
  so `compare.py` compares like with like.

---

## 2. The contract between the system and the algorithm

The **system** (CLI, reading files, XML, evaluation) and the **algorithm** (`LineMapper`)
only meet here:

```python
from linemapper.mapping.line_mapper import LineMapper

pairs = LineMapper(old_lines, new_lines).map()
# [(1, 1), (2, 3), (3, -1), ...]
```

| | Rule |
|---|---|
| **In** | Two `list[str]`, one string per line of v1 and v2. Only the newline is removed; nothing else is cleaned. Blank lines are `""`, spaces-only lines keep their spaces. |
| **Out** | `list[tuple[int, int]]`: one `(old_line, new_line)` pair for **every** line of v1. A new line is used by at most one old line, except when several old lines were merged into one (step 6): then they all map to it, as the dataset expects. |
| **Numbering** | Line numbers start at **1**, like the dataset. `-1` means the line was deleted. |
| **Cleaning** | Sanitizing is the algorithm's job (`mapping/sanitize.py`), not the system's. |

---

## 3. Running it

```bash
uv run python lm.py <v1> <v2> <out_dir>        # or: ./lm.sh <v1> <v2> <out_dir>
# → <out_dir>/<v1>_to_<v2>.xml

uv run python compare.py data/raw/eclipseTest  # optional: --out <folder>
# → writes one XML per test/version to data/processed/, then prints:
#   ASTResolving      77.8%
#   ...
#   Average           87.2%
```

`compare.py` stops with `error: ...` and exit code 1 (no score) if the dataset folder is missing,
has no `.xml` answer files, an answer `.xml` can't be read, or a version's `.java` file is missing.
It stops instead of skipping the test, so a score never silently covers fewer files.

**Output XML** uses the dataset's own format, so the same reader handles both:

```xml
<TEST FILE="SaveManager_1.java">
  <VERSION NUMBER="2">
    <LOCATION ORIG="1" NEW="1" />
    <LOCATION ORIG="2" NEW="-1" />
  </VERSION>
</TEST>
```

### How scoring works

- In the dataset, `X.xml` → `VERSION NUMBER="N"` maps lines of `X_1.java` (`ORIG`) to `X_N.java` (`NEW`).
  Only the listed lines are scored.
- A line is correct if our `NEW` equals the expected `NEW`. If a line is listed twice
  (only `SaveManager.xml` version 1, a typo in the dataset), either answer counts.
- **Score per test file** = correct ÷ scored lines over versions 2 and up.
  **Final score** = average of the files (each file counts equally).
- **Version 1** maps `X_1` to itself. It is run as a sanity check (a warning is printed if it isn't 100%)
  but not counted in the score.

---

## 4. The mapping algorithm (`mapping/`)

Run inside the `LineMapper` class (`mapping/line_mapper.py`), in this order:

| Step | File | What it does |
|------|------|--------------|
| 0 | `mapping/sanitize.py` | Sanitize both versions: collapse whitespace runs to one space, strip the ends, lowercase. Never adds or removes lines, so line numbers stay valid |
| 1 | `mapping/unix_diff.py` | Unix diff matches unchanged lines. Only the **leftover** lines go on |
| 2 | `mapping/simhash.py` | 64-bit SimHash fingerprint for each leftover line (`simhash()`), compared with `hamming_distance()` |
| 3 | `mapping/candidates.py` | Keep the **top-k** (`TOP_K` = 15) candidates in the new version with the smallest Hamming distance to each old line (`top_k_candidates()`, `all_candidates()`). Ties go to new lines closest to the old line's position. Blank lines all have fingerprint 0, so `LineMapper` decides whether they take part |
| 4 | `mapping/similarity.py` | Score each candidate: `combined = CONTENT_WEIGHT × content_sim + CONTEXT_WEIGHT × context_sim` |
| 5 | `mapping/line_mapper.py` | Accept the best candidate if `combined ≥ THRESHOLD`, otherwise the line is unmapped (`-1`). Pairs are accepted from the highest score down, so no new line is used twice. Blank leftover lines are not fuzzy-matched (they all share fingerprint 0) |
| 6 | `mapping/join_lines.py` | Merged and split lines, among the lines **still unmatched** after step 5. *Merge*: 2 to `MAX_JOIN_LINES` consecutive old lines joined into one new line all map to it. *Split*: one old line spread over several new lines maps to the first. Joined text is compared with spaces removed, must reach `JOIN_THRESHOLD` and beat every single line of the run. Only adds matches, never changes one (see [step 6](#step-6-merged-and-split-lines)) |

- **content_sim**: how similar the line itself is. Methods in `CONTENT`: `levenshtein` (default),
  `damerau_levenshtein`, `lcs`, `difflib`.
- **context_sim**: how similar the surrounding lines are. Methods in `CONTEXT`: `ngram` (default:
  counts of `NGRAM_SIZE` consecutive tokens, with a line-end marker after each line, so token
  and line order count) and `cosine` (token counts, order ignored). `embeddings` was considered
  and put on hold: context only moves the score by a few points, and it would add PyTorch.
  Build a line's context with `context_lines(lines, i)`:
  up to `CONTEXT_WINDOW` non-blank lines above and below line `i`, not the line itself, from the
  whole sanitized file. Blank lines are skipped and don't count toward the window.

Each kind can have several methods. `similarity.py` lists them by name in two tables,
`CONTENT` and `CONTEXT`, and `LineMapper(old, new, content="...", context="...")` picks
one of each. Without those arguments it uses the defaults from `config.py`.
`scripts/tune.py` compares them all (see [Tuning results](#tuning-results)).

### Settings (in `config.py`)

Started from the LHDiff paper (Asaduzzaman et al., ICSM 2013), then tuned on `eclipseTest`:

| Name | LHDiff start | Tuned (current) | Note |
|------|--------------|-----------------|------|
| `CONTENT_METHOD` | `"levenshtein"` | `"levenshtein"` | default content_sim method |
| `CONTEXT_METHOD` | `"cosine"` | **`"ngram"`** | default context_sim method |
| `CONTENT_WEIGHT` | 0.6 | 0.6 | weight of content_sim |
| `CONTEXT_WEIGHT` | 0.4 | 0.4 | weight of context_sim; the two weights must add up to 1 |
| `THRESHOLD` | 0.45 | **0.55** | minimum combined score to accept a match |
| `CONTEXT_WINDOW` | 4 | 4 | lines above and below that make up a line's context |
| `NGRAM_SIZE` | 2 | 2 | tokens per n-gram for `ngram` (our choice, not from LHDiff) |
| `TOP_K` | 15 | 15 | candidates kept after SimHash |
| `MAX_JOIN_LINES` | — | 8 | step 6: most lines joined into one; also sets the search window (2 × this). Below 2 turns step 6 off |
| `JOIN_THRESHOLD` | — | 0.8 | step 6: minimum content similarity of joined lines |

`MAX_JOIN_LINES` and `JOIN_THRESHOLD` are ours: LHDiff detects split lines but the paper gives no
settings for it.

Always import them from `config.py`; never type the numbers into the algorithm.
After changing the algorithm, re-run `scripts/tune.py`: the best settings may move.

### Choosing methods and tuning

Team decisions:

1. **Get Levenshtein + cosine working first**, end to end.
2. **Then compare every content × context combination.** For each pair, try `THRESHOLD`
   from 0.3 to 0.7 and save the results as a CSV in `reports/`.
3. **Tune on `eclipseTest`**, and keep our own 25-file dataset (goal 2) for the final score only,
   so the final number isn't measured on the data we tuned on.
4. **No GPU needed.** If runs get slow, switch the distances to `rapidfuzz` and run files in parallel.

### Tuning results

Run with `scripts/tune.py`, which scores each method pair once (`LineMapper.score_pairs()`) and
applies every weight and threshold with `choose_pairs()`, the same code `map()` uses, so its
numbers match `compare.py` exactly. Every row of the CSVs holds all settings, the score, mistakes
by kind, the score of each test, and the dataset and git commit it ran on.

```bash
uv run python scripts/tune.py methods data/raw/eclipseTest     # → reports/tuning-methods.csv
uv run python scripts/tune.py sizes data/raw/eclipseTest \
    --content levenshtein --context ngram --content-weight 0.6  # → reports/tuning-sizes.csv
uv run python scripts/tune.py joins data/raw/eclipseTest       # → reports/tuning-joins.csv
```

Passes 1 and 2 were first run before step 6 existed (scores below are from then), and re-run
with step 6 (`JOIN_THRESHOLD` 0.55, recorded in each row): the same setting stayed the most
stable one, so the main settings didn't change. The CSVs in `reports/` hold the re-run.

1. **Methods, weights, threshold** (432 settings: 4 content × 2 context methods,
   `CONTENT_WEIGHT` 0.5–1.0, `THRESHOLD` 0.30–0.70):
   - `ngram` beat `cosine` with every content method, by about 1.5–2 points.
   - `THRESHOLD` mattered most. With `levenshtein` + `ngram` at 0.6 / 0.4:

     | `THRESHOLD` | 0.45 | 0.50 | **0.55** | 0.60 | 0.65 | 0.70 |
     |---|---|---|---|---|---|---|
     | Average | 81.0 | 82.6 | **82.8** | 82.1 | 79.5 | 74.2 |

   - Weights from 0.5 to 0.7 score about the same, so the LHDiff 0.6 / 0.4 stays.
   - `damerau_levenshtein` gave exactly the same results as `levenshtein` on all 432 settings
     (no swapped neighbouring characters in this dataset), so the simpler, faster one stays.
2. **Sizes** around the winner (`TOP_K` 5/10/15/25 × `CONTEXT_WINDOW` 2/4/6 × `NGRAM_SIZE` 2/3):
   `CONTEXT_WINDOW` 4 is clearly best; `NGRAM_SIZE` 2 and 3 tie. `TOP_K` 25 scores 83.2%,
   about one line more than 15, which is within noise on this dataset, so 15 stays.
3. **Step 6** (84 settings: `JOIN_THRESHOLD` 0.40–0.95 × `MAX_JOIN_LINES` 0 (off), 2, 3, 4, 6, 8, 10):
   - `MAX_JOIN_LINES` must be at least 6: the merges in `DoubleCache` are 6 lines long.
     6, 8 and 10 score the same, so 8 (the middle) was chosen.
   - `JOIN_THRESHOLD` hardly changes the score, but it changes how many joins are made on lines
     the dataset doesn't score, which nobody can check:

     | `JOIN_THRESHOLD` | Correct joins | Wrong joins | Joins on unscored lines |
     |---|---|---|---|
     | 0.45 | 13 | 0 | 17 |
     | 0.55 | 12 | 0 | 4 |
     | **0.7–0.9** | **12** | **0** | **0** |

     Real merges score close to 1 once spaces are removed, so 0.8 (the middle of the safe range)
     keeps every correct join and no speculative ones.

We picked the setting with the best *neighbourhood average* (the mean of it and its neighbours one
step away), so it isn't a lone peak. `eclipseTest` has only 298 scored lines (one line ≈ 0.3%),
so small differences are noise.

| Mistakes (of 298 lines) | LHDiff start | Tuned | Tuned + step 6 |
|---|---|---|---|
| Correct | 242 | 255 | **267** |
| Deleted line, but we matched it (*spurious*) | 23 | 8 | 8 |
| Matched to the wrong line (*change*) | 14 | 10 | 10 |
| Line still exists, but we said deleted (*eliminate*) | 19 | 25 | 13 |
| Average per file (`compare.py`) | 77.3% | 82.8% | **87.2%** |

All 12 lines step 6 fixed are the two merges in `DoubleCache` (0% → 100%); no other test changed.

### Comparison with published results

The LHDiff paper (Table II) reports results on the Eclipse benchmark (Williams and Spacco),
which appears to be the same benchmark as our `eclipseTest`. The paper counts correct lines over
all lines, so our numbers below are correct / 298, not the per-file average `compare.py` prints:

| Tool | Correct |
|---|---|
| diff | 41.0% |
| Git | 45.3% |
| W_BESTI_LINE (Reiss) | 52.6% |
| ldiff (best setting) | 72.4% |
| SDiff (best setting, Java syntax tree) | 74.1% |
| LHDiff | 82.8% |
| Ours, tuned (steps 0–5) | 85.6% (255) |
| **Ours, tuned + step 6** | **89.6%** (267) |

Before step 6 our mistakes split like LHDiff's (*change* / *spurious* / *eliminate*: theirs
22.5 / 20 / 57.5%, ours 23 / 19 / 58%). Step 6 removed most *eliminate* mistakes, so now it's
32 / 26 / 42% of 31. Not a strictly fair comparison: the paper fixed some wrong answers in the
benchmark and scored 232 lines (we score 298), and we tuned on this data. Call it *comparable to
LHDiff*; the fair number will come from our own dataset (goal 2).

### Step 6: merged and split lines

Steps 1–5 map one line to one line, so they miss a statement reformatted across several lines.
On `eclipseTest`, 12 of the 25 *eliminate* mistakes were one case: a 6-line `System.arraycopy(`
call written on one line in the new version, twice in `DoubleCache`. LHDiff has the same step
("detect line split"); ours works like this (`mapping/join_lines.py`, run by `choose_pairs()`):

- **Only unmatched lines take part**, so step 6 only adds matches. One exception: a merge may join
  onto a new line already taken by the old line directly above or below the run, because that
  line is part of the same merge (its first fragment was matched in step 5).
- **Merge:** for each run of 2 to `MAX_JOIN_LINES` consecutive unmatched old lines (blank lines
  skipped), join them and compare with each candidate new line. Every old line of the run maps
  to the new line. This is the only case where a new line is used more than once.
- **Split:** the same in reverse: join consecutive unmatched new lines and compare with one old
  line. The old line maps to the first of them.
- **Joined text is compared with spaces removed**, because sanitizing keeps a space where the line
  broke: `copy(` + `table,` → `copy(table,`, which matches `copy(table, 0, size);`.
- **Accepted** if the content similarity reaches `JOIN_THRESHOLD` and beats every single line of the
  run on its own. Candidates are accepted best first; one that clashes with an accepted one is skipped.
- **Where it looks:** only in the gap between where the nearest matched lines above and below went,
  and within 2 × `MAX_JOIN_LINES` lines of where the run is expected (each neighbour's new line,
  shifted by its distance to the run). Every correct join on `eclipseTest` was within 10 lines.
  This keeps step 6 fast (about 1 s for the whole dataset) and stops far-away matches in heavily
  rewritten files.
- **Cheap pre-check:** a pair is only scored if their character counts allow reaching the threshold
  (every content method scores at most 2 × shared characters / total length).
- No split appears in `eclipseTest`'s scored lines, so the split half is covered by tests only.

### Notes on `LineMapper`

- Similarity methods and SimHash expect **sanitized** lines (step 0 first).
- Always call content methods as `method(old_line, new_line)`. `difflib` is not symmetric:
  swapping the arguments can change the score.
- The distance-based content methods share one scale, `1 - distance / length of the longer line`,
  so scores from different methods are comparable.
- SimHash treats a line as a bag of tokens, so word order doesn't change the fingerprint.
  Step 4 sees the order, so this only affects which candidates get shortlisted.
- SimHash uses `hashlib`, not Python's `hash()`, so results are the same on every run.

### Sanity check

Mapping a file to itself must map every line to the same line (`1 → 1, 2 → 2, …`).

---

## 5. Where each piece lives

```
lm.py                      CLI: python lm.py <v1> <v2> <out_dir>
lm.sh                      bash wrapper for lm.py
compare.py                 evaluation: python compare.py <dataset_dir>
scripts/tune.py            tuning: try settings on a dataset → reports/tuning-*.csv
scripts/find_bug_introducing.py   goal 3: repo → reports/bugs.csv
scripts/compare_baseline.py       goal 3: ours vs git-blame SZZ → comparison CSVs
src/linemapper/
├── config.py              paths, similarity methods, weights, THRESHOLD, sizes
├── cli.py                 run(): read → LineMapper → write XML
├── preprocessing/         input adapter (system)
│   └── read.py            file → list of lines
├── mapping/               the algorithm
│   ├── line_mapper.py     LineMapper class (runs the steps); score_pairs() + choose_pairs()
│   ├── join_lines.py      step 6: merged and split lines
│   ├── sanitize.py
│   ├── unix_diff.py
│   ├── simhash.py
│   ├── candidates.py
│   └── similarity.py
├── formatting/            output adapter (system)
│   └── xml_writer.py      pairs → dataset-style XML
├── evaluation/            scoring (system)
│   ├── dataset.py         read dataset-style XML
│   └── compare.py         run every test, score, average
└── bug_tracking/          goal 3: bug-introducing commits (see section 6)
    ├── models.py          FixCommit, BuggyLine, BugResult
    ├── repo.py            git access (PyDriller)
    ├── fix_finder.py      fix commits
    ├── changed_lines.py   buggy lines, via LineMapper
    ├── tracer.py          walk back to the introducing commit
    ├── report.py          → reports/bugs.csv
    ├── baseline.py        git-blame SZZ (PyDriller)
    └── compare_baseline.py ours vs baseline
```

---

## 6. Goal 3: bug-introducing commits

Find the commits that introduced bugs by following buggy lines back through history with our
line mapping, and compare the result with the standard method (SZZ with `git blame`).
The code lives in `src/linemapper/bug_tracking/`. Every step below is in place, so
one command finds the bug-introducing commits of a repo and a second compares them with the
baseline:

```bash
uv run python scripts/find_bug_introducing.py <repo-url-or-path> [--limit N]   # -> reports/bugs.csv
uv run python scripts/compare_baseline.py <repo-url-or-path> [--limit N]       # -> agreement %
```

```
MINING         repo → commits → keyword + noise filters → fix commits
BUGGY LINES    LineMapper(before_fix, after_fix) → changed lines in before_fix
TRACE BACK     walk older versions with LineMapper → bug-introducing commit
REPORT         results → reports/bugs.csv
BASELINE       PyDriller git-blame SZZ on the same fixes
COMPARISON     ours vs baseline → agreement % + disagreements.csv
```

| File | What it does |
|---|---|
| `models.py` | `FixCommit`, `BuggyLine`, `BugResult`: the shapes every part uses |
| `repo.py` | `open_repo()`: local path, or clone a URL into `data/raw/`; `file_at()`: a file's lines at a commit (cached); `file_history()`: `(hash, date, path)` of the commits that changed a file, newest first, following renames (done) |
| `fix_finder.py` | `find_fix_commits()`: keyword filter + noise filters, oldest first (done) |
| `changed_lines.py` | `buggy_lines()`: lines a fix changed or deleted, via `LineMapper` (done) |
| `tracer.py` | `trace()`: walk back to the bug-introducing commit (done) |
| `report.py` | `write_bugs_csv()` → `reports/bugs.csv` (done) |
| `baseline.py` | `blame_szz()` / `blame_all()`: git-blame SZZ on the same fixes; `write_baseline_csv()` → `reports/baseline.csv` (done) |
| `compare_baseline.py` | `compare()`: agree / overlap / disagree / ours only / baseline only; writes `comparison.csv`, `disagreements.csv` (done) |
| `scripts/find_bug_introducing.py` | CLI: `<repo-url-or-path> [--limit N] [--out PATH]` → `reports/bugs.csv`, prints how many lines were traced (done) |
| `scripts/compare_baseline.py` | CLI: `<repo-url-or-path> [--limit N]` (runs the baseline) or `--baseline-csv` (reuses a saved one), `--ours reports/bugs.csv` → prints counts + agreement %, writes the CSVs (done) |

Shared rules:

- Line numbers start at **1**; `-1` means deleted. Dates are ISO strings.
- Files are read like `lm.py`: newline removed, nothing else changed. Files read from git use
  the same rule (`preprocessing/read.py: split_lines()`).
- Paths inside a repo are spelled with `/`, as git does, on every OS (`FixCommit.files`,
  `file_history()` paths, `reports/bugs.csv`).
- Only `repo.py` and `baseline.py` import PyDriller (a project dependency; it needs `git`
  installed, which it already is for working on the repo).
- `reports/bugs.csv` columns (`report.BUGS_CSV_COLUMNS`): `fix_hash, fix_date, file, line_no,
  text, introducing_hash, introducing_date, steps_back`. A change here must be made in `compare_baseline.py` too.
- Settings in `config.py`:

  | Name | Value | Note |
  |------|-------|------|
  | `BUG_KEYWORDS` | `("fix", "bug", "defect", "fixes #", "closes #", "resolves #")` | a commit is a fix if its message contains one |
  | `CODE_EXTENSIONS` | `(".java",)` | only these files count as code |
  | `MAX_FILES_PER_FIX` | 10 | fixes touching more code files are skipped as noise |
  | `MAX_HISTORY_DEPTH` | 200 | most versions walked back for one file |

**Mining (`fix_finder.py`, `repo.py`).** A commit is a fix only if all of these hold:

- its message contains a keyword from `BUG_KEYWORDS` at the **start of a word**, in any case
  (`fixes`, `Bugs` count; `prefix`, `debug` don't). The whole message is checked, body included;
- it has exactly **one parent**: merges are skipped, so `parent_hash` is always the first parent,
  the version git blame uses; the repo's first commit is skipped too (nothing to compare with);
- it changes at least one code file, and at most `MAX_FILES_PER_FIX` **code** files.

`FixCommit.files` lists only the code files (a deleted file under its old path), and fixes come
oldest first. `file_history(repo, file, until_hash)` returns `(hash, ISO date, path)`: `path` is
the file's name **in that commit**, which differs from `file` before a rename. Pass it to
`file_at()` for that commit, so tracing continues past renames (where `git blame` loses lines).
`file_at()` returns `None` if the file doesn't exist at that commit.

**The run (`scripts/find_bug_introducing.py`)** takes the fixes oldest first (`--limit N` keeps
the first N). For each file in `fix.files` it reads the version at `parent_hash` and at the fix;
a missing side counts as an empty file, so a file the fix added has no buggy lines and a file it
deleted has every line buggy. Each buggy line goes to `trace()`, and `write_bugs_csv()` writes one
row per line, in that order: UTF-8, `
` line endings, `None` as an empty cell (an untraced line
has an empty `introducing_hash`, which the comparison ignores).

**The baseline (`baseline.py`)** uses PyDriller's `get_commits_last_modified_lines`, which looks
only at the lines the fix deleted (a changed line counts as deleted + added), skips blank and
comment lines, and runs `git blame -w` (whitespace ignored) on the fix's first parent. We blame
only the files in `fix.files`, so both methods see the same input. `blame_szz()` returns every
file in `fix.files`, spelled the same way (so it matches `reports/bugs.csv`); an empty set means
git blame found nothing (e.g. the fix only added lines). `reports/baseline.csv` has one row per
`(fix_hash, file, introducing_hash)`, sorted; a file where git blame found nothing gets one row
with an empty `introducing_hash`, so a saved baseline reads back exactly (`read_baseline_csv()`)
and gives the same comparison as running it live.

**The comparison (`compare_baseline.py`)** looks at every `(fix_hash, file)` pair found by either
side. Our set is the distinct `introducing_hash` values in `reports/bugs.csv` for that pair
(untraced lines, with an empty `introducing_hash`, add nothing); a side without the pair counts as
an empty set. Each pair gets one case (`compare_baseline.CASES`):

| Case | Meaning |
|---|---|
| **agree** | our set == baseline set, **including both empty** (see the decision below) |
| **overlap** | some commits in common, not all |
| **disagree** | no commits in common |
| **ours only** | we found something, the baseline found nothing |
| **baseline only** | the baseline found something, we found nothing |

Agreement % = agree ÷ all pairs. `reports/comparison.csv` lists every pair (both sets, and our
buggy line numbers); `reports/disagreements.csv` lists every pair except **agree**, with an empty
`manual_check` column to fill in (`ours`, `baseline`, `both wrong`, `unclear`).

> **Decision (team plan, confirmed by the team):** when neither method finds an introducing commit
> for a pair (e.g. the fix only added lines), it counts as **agree**, because the two sets are
> equal. The alternative was a separate "neither" case left out of the %. Keep this in mind when
> reading the agreement %: it includes pairs where neither side found anything, so report how
> many of those there are next to it (they are the **agree** rows with both sets empty in
> `comparison.csv`).

Our method is expected to do better where `git blame` is weak: lines that were moved or only
reformatted after the bug was introduced.

---

## 7. Goal 2: our own dataset (`dataset/`)

Our dataset is in `dataset/`, in the same format as `eclipseTest`: `X.xml` holds the answers for
`X_1.<ext>` → `X_2.<ext>`. It has 10 pairs of Python, JavaScript, PHP and HTML files from
the history of six projects by team members (listed in `dataset/sources.csv`).
`dataset/README.md` explains how the pairs were picked and how the mappings were made; it is
the base for the report.

```text
dataset/sources.csv       repo, path, v1 and v2 commit, reason per pair
   │  git show <commit>:<path>   (versions copied byte for byte)
   ▼
dataset/<name>_1.<ext>, _2.<ext>   +   dataset/sheets/<name>.csv  ← expected mappings
   │  XML generated from the sheets; tests/test_dataset.py checks they agree
   ▼
dataset/<name>.xml   →   compare.py dataset
```

- **Any extension:** `evaluation/dataset.py: version_file()` finds `X_N.<any ext>`, so
  `compare.py` and `scripts/tune.py` read `.java` (eclipseTest) and `.py`, `.js`, `.php` and `.html` (ours) the same way.
  Two files for one version (e.g. `A_2.java` and `A_2.py`) is an error.
- **Exact copies:** the version files in `dataset/` are excluded from Ruff, from the pre-commit hooks and from
  line-ending conversion (`.gitattributes`), so they stay identical to the source commits
  (some use CRLF). `tests/test_dataset.py` checks this for each source repo that is cloned.
- **Checks (`tests/test_dataset.py`):** a sheet row fails if a line number is outside the file, `-1` isn't typed
  `deleted` (or the other way round), a v1 line is listed twice, or two v1 lines share a v2 line
  without both being `merged`. The tests also check the task minimums (5 pairs, 50 mappings) and
  that every XML matches its sheet.
- **Fair score:** we never tuned on this dataset, so `compare.py dataset` is the honest number to
  report next to the 87.2% on `eclipseTest` (which the settings were tuned on).
