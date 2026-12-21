# Our line-tracking dataset

Ten pairs of file versions with their expected line mappings. It uses the same
format as the course's `eclipseTest` dataset, so `compare.py` scores the tool on it directly:

```bash
uv run python compare.py dataset
```

## What's in this folder

| File | What it is |
|---|---|
| `<name>_1.<ext>`, `<name>_2.<ext>` | The file before (v1) and after (v2) one commit. These are exact copies, byte for byte, line endings included |
| `<name>.xml` | The expected mapping: `<LOCATION ORIG="v1 line" NEW="v2 line" />`, where `NEW="-1"` means the line has no match in v2 |
| `sheets/<name>.csv` | The sheet the mappings were filled in on: `orig`, `text`, `new`, `type`, `note`. The XML is built from it |
| `sources.csv` | Where each pair comes from: repo, path, both commits, and why it was picked |

Line numbers start at 1. Only the lines on the sheets are scored, like in `eclipseTest`.

Each XML has two `<VERSION>` blocks with the same `ORIG` lines, like in `eclipseTest`:

- `NUMBER="1"` maps v1 to itself, so `NEW` always equals `ORIG`. `compare.py` only uses it as a
  sanity check: it warns if the tool doesn't get 100%, and leaves it out of the score.
- `NUMBER="2"` maps v1 to v2. These are the mappings from the sheets, and the only ones scored
  and counted in the totals below.

## How the file pairs were selected

All pairs come from public projects written by team members.

### From shorts-automation (5 pairs)

The source is [techo-anant/shorts-automation](https://github.com/techo-anant/shorts-automation),
a Python project written by one of our team members, used with his permission. It has 26 commits of
real development. It isn't the code our tool was tuned on, and it's in a different language from
`eclipseTest` (Python instead of Java).

1. For every Python file under `src/`, we listed how often it changed and how many lines each
   commit added and removed.
2. We kept commits with a **moderate mix** of changes: enough to be interesting (at least 3 lines
   added and 3 removed), but not so many that the file was effectively rewritten.
3. We looked for lines removed in one place and added back elsewhere, to find **moved** code.
4. From those, we picked pairs so that together they cover every kind of change:

| Pair | Lines v1 → v2 | Main kind of change |
|---|---|---|
| `pegasus_describe` | 242 → 256 | code wrapped in `try` blocks: many lines re-indented (modified), plus added error handling |
| `gate` | 313 → 336 | a new feature: many additions, plus deletions and edits |
| `format_probe` | 226 → 233 | typed exceptions replace generic ones: many small modified lines |
| `gemini_select` | 348 → 306 | a refactor that drops a feature: a large deletion |
| `cut` | 253 → 261 | a real bug fix (facecam zoom): small targeted edits |

v1 is the file at the commit's parent and v2 is the file at the commit. Both hashes are in `sources.csv`.

### From five other projects (5 pairs)

These add JavaScript, PHP and HTML. We listed the single commits that changed a file of 60 to 500
lines by a moderate amount (at least 5 lines added and 5 removed, without rewriting the file), then
picked five from different projects, languages and kinds of change. They were picked before
running our tool on them. Here too, v1 is the file at the commit's parent.

| Pair | Source | Language | Lines v1 → v2 | Main kind of change |
|---|---|---|---|---|
| `ChatPipelineFix` | [AI-Chatbot](https://github.com/dignesh1207/AI-Chatbot) | Python | 98 → 107 | several fixes: edited conditions and added lines |
| `BrewProduct` | [BrewLeaf](https://github.com/dignesh1207/BrewLeaf) | PHP | 196 → 201 | comments reworded, a form re-indented inside a new condition |
| `LifeDb` | [Lifetracker](https://github.com/dignesh1207/Lifetracker) | JavaScript | 95 → 94 | a new table added, comments and blank lines removed |
| `PortfolioProjects` | [Portfolio-Website](https://github.com/dignesh1207/Portfolio-Website) | JavaScript | 186 → 230 | many similar entries added in the middle of a list |
| `TrackerIndex` | [work-hours-tracker](https://github.com/dignesh1207/work-hours-tracker) | HTML | 197 → 196 | two panels swapped, their wrapper removed |

## How the expected mappings were decided

### The shorts-automation pairs

No tool decided a mapping. Our line mapper, `git diff` and similar tools were not used to choose
any `new` value.

1. Both versions were copied straight from the commits (`git show <commit>:<path>`), so they
   match the source byte for byte. Each pair got a sheet listing candidate v1 lines: the lines
   near each change, plus one unchanged line in every 40 as a control, with blank lines left out.
   The `new` and `type` columns started empty. Not every candidate was mapped; rows left blank
   aren't in the XML.
2. A group member read v1 and v2 side by side (two separate numbered listings, not aligned by any
   tool). For each chosen v1 line, they wrote the v2 line it became, or `-1`, and the type of
   change, with a note when the choice wasn't obvious.
3. A second group member checked every filled row. Disagreements were discussed and settled, and
   the note says why.
4. The XML files were generated from the filled sheets. `tests/test_dataset.py` checks that every
   XML matches its sheet, and rejects rows that can't be right: a line number outside the file,
   `-1` without type `deleted`, a v1 line listed twice, or two v1 lines sharing a v2 line unless
   both are `merged`.

### The pairs from the other projects

1. Each sheet lists up to 16 v1 lines in or next to a change, plus one line in every 40 as a
   control. A diff was used only to find where the changes are.
2. The mappings follow the rules below. Our line mapper was not used to choose any `new` value.
3. The XML files are generated from the sheets, as above.
4. Two group members checked every mapping by hand.

Some of these could reasonably go either way:

- `TrackerIndex` 91-99: two panels swapped places. "Busiest Week" counts as the one that moved.
- `PortfolioProjects` 29, 40, 62 and 73: the `id` lines follow their own project entry, even though
  another entry now has the old number.

### Rules we followed

- A v1 line maps to the v2 line that does **the same job**: the same statement, possibly edited,
  re-indented or moved.
- `unchanged`: same text, same place among its neighbours. A line whose number only changed
  because lines were added or removed above it is unchanged.
- `modified`: same place, text changed. A change that only touches indentation counts as modified.
- `moved`: same text (ignoring indentation), but now somewhere else relative to its neighbours.
- `moved+modified`: moved, and the text changed too.
- `deleted` (`new = -1`): no v2 line does the same job.
- `merged`: several v1 lines became one v2 line, so they all get that line.
  `split`: one v1 line became several v2 lines, so it gets the first of them.
- Added lines are the v2 lines that no v1 line maps to. They aren't listed in the XML, the same
  way as in `eclipseTest`.

## Summary

| Pair | Mappings | unchanged | modified | moved | moved+modified | deleted | merged / split |
|---|---|---|---|---|---|---|---|
| `pegasus_describe` | 11 | 7 | 3 | 0 | 0 | 1 | 0 / 0 |
| `gate` | 15 | 5 | 3 | 1 | 1 | 0 | 3 / 2 |
| `format_probe` | 12 | 6 | 6 | 0 | 0 | 0 | 0 / 0 |
| `gemini_select` | 13 | 8 | 0 | 0 | 0 | 5 | 0 / 0 |
| `cut` | 12 | 6 | 6 | 0 | 0 | 0 | 0 / 0 |
| `ChatPipelineFix` | 18 | 10 | 8 | 0 | 0 | 0 | 0 / 0 |
| `BrewProduct` | 19 | 7 | 12 | 0 | 0 | 0 | 0 / 0 |
| `LifeDb` | 15 | 13 | 0 | 0 | 0 | 2 | 0 / 0 |
| `PortfolioProjects` | 19 | 12 | 7 | 0 | 0 | 0 | 0 / 0 |
| `TrackerIndex` | 14 | 3 | 5 | 3 | 1 | 2 | 0 / 0 |
| **total** | **148** | **77** | **50** | **4** | **2** | **10** | **3 / 2** |

Score of our tool (`uv run python compare.py dataset`):

| Pair | Score |
|---|---|
| `cut` | 91.7% |
| `format_probe` | 100.0% |
| `gate` | 60.0% |
| `gemini_select` | 100.0% |
| `pegasus_describe` | 100.0% |
| `ChatPipelineFix` | 100.0% |
| `BrewProduct` | 100.0% |
| `LifeDb` | 100.0% |
| `PortfolioProjects` | 84.2% |
| `TrackerIndex` | 85.7% |
| **average** | **92.2%** |

The tool was tuned on `eclipseTest` (87.2% there) and never on this data, so this is a fair test.
It handles unchanged, re-indented and deleted lines well. In the shorts-automation pairs
(90.3% on average) it misses 7 lines: the three lines merged
into one in `gate` (81-83), the renamed function header (`gate` 54), the line split in two
(`gate` 3), a return type that also appears in the new second function (`gate` 61), and a reworded
comment (`cut` 238). Most misses are in `gate`, where one function was split in two.

In the other five pairs (94.0% on average) it misses 5 lines: three `id` lines in
`PortfolioProjects` (29, 62, 73), matched to the entry that now has the same number, and two closing
tags in `TrackerIndex` (94, 100).

## Checking and changing it

```bash
uv run python compare.py dataset              # score the tool on this dataset
uv run python -m pytest tests/test_dataset.py # check the rules and that each XML matches its sheet
```

If you change a mapping, change it in both the sheet and the XML; the tests fail until they agree.
To also check the copies byte for byte, clone each source repo into `data/raw/<repo name>`
(the test is skipped for repos that aren't there).
