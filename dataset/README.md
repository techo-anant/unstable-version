# Our line-tracking dataset

Five pairs of file versions with line mappings that the group decided by hand. It uses the same
format as the course's `eclipseTest` dataset, so `compare.py` scores the tool on it directly:

```bash
uv run python compare.py dataset
```

## What's in this folder

| File | What it is |
|---|---|
| `<name>_1.py`, `<name>_2.py` | The file before (v1) and after (v2) one commit. These are exact copies, byte for byte, line endings included |
| `<name>.xml` | The expected mapping: `<LOCATION ORIG="v1 line" NEW="v2 line" />`, where `NEW="-1"` means the line has no match in v2 |
| `sheets/<name>.csv` | The sheet the mappings were filled in on: `orig`, `text`, `new`, `type`, `note`. The XML is built from it |
| `sources.csv` | Where each pair comes from: repo, path, both commits, and why it was picked |

Line numbers start at 1. Only the lines on the sheets are scored, like in `eclipseTest`.

## How the file pairs were selected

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

## How the expected mappings were decided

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

**Rules we followed:**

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
| **total** | **63** | **32** | **18** | **1** | **1** | **6** | **3 / 2** |

Score of our tool (`uv run python compare.py dataset`):

| Pair | Score |
|---|---|
| `cut` | 91.7% |
| `format_probe` | 100.0% |
| `gate` | 60.0% |
| `gemini_select` | 100.0% |
| `pegasus_describe` | 100.0% |
| **average** | **90.3%** |

The tool was tuned on `eclipseTest` (87.2% there) and never on this data, so this is a fair test.
It handles unchanged, re-indented and deleted lines well. It misses 7 lines: the three lines merged
into one in `gate` (81-83), the renamed function header (`gate` 54), the line split in two
(`gate` 3), a return type that also appears in the new second function (`gate` 61), and a reworded
comment (`cut` 238). Most misses are in `gate`, where one function was split in two.

## Checking and changing it

```bash
uv run python compare.py dataset              # score the tool on this dataset
uv run python -m pytest tests/test_dataset.py # check the rules and that each XML matches its sheet
```

If you change a mapping, change it in both the sheet and the XML; the tests fail until they agree.
To also check the copies byte for byte, clone shorts-automation into `data/raw/shorts-automation`
(that test is skipped otherwise).
