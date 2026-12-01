# Architecture

How the line-mapping tool is put together, as agreed at the team whiteboard session.
Photos of the original board are in [images/](images/).

> **Status:** the system (everything except the algorithm) is implemented and tested.
> The algorithm (`mapping/`) is not written yet, so `lm.py` and `compare.py`
> stop with `cannot import name 'LineMapper'` until it is.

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
| **Out** | `list[tuple[int, int]]`: one `(old_line, new_line)` pair for **every** line of v1. |
| **Numbering** | Line numbers start at **1**, like the dataset. `-1` means the line was deleted. |
| **Cleaning** | Sanitizing is the algorithm's job (`mapping/sanitize.py`), not the system's. |

---

## 3. Running it

```bash
uv run python lm.py <v1> <v2> <out_dir>        # or: ./lm.sh <v1> <v2> <out_dir>
# → <out_dir>/<v1>_to_<v2>.xml

uv run python compare.py data/raw/eclipseTest  # optional: --out <folder>
# → writes one XML per test/version to data/processed/, then prints:
#   SaveManager       33.3%
#   ...
#   Average           30.6%
```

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
| 0 | `mapping/sanitize.py` | Sanitize both versions (normalize lines) |
| 1 | `mapping/unix_diff.py` | Unix diff matches unchanged lines. Only the **leftover** lines go on |
| 2 | `mapping/simhash.py` | SimHash fingerprint for each leftover line |
| 3 | `mapping/candidates.py` | Keep the **top-k** (`TOP_K` = 15) closest candidates in the new version for each old line |
| 4 | `mapping/similarity.py` | Score each candidate: `combined = CONTENT_WEIGHT × content_sim + CONTEXT_WEIGHT × context_sim` |
| 5 | `mapping/line_mapper.py` | Accept the best candidate if `combined ≥ THRESHOLD`, otherwise the line is unmapped |

- **content_sim**: how similar the line itself is (default: edit distance).
- **context_sim**: how similar the surrounding lines are (default: cosine similarity).

Each kind can have several methods. `similarity.py` lists them by name in two tables,
`CONTENT` and `CONTEXT`, and `LineMapper(old, new, content="...", context="...")` picks
one of each. Without those arguments it uses the defaults from `config.py`.
To choose, run every content × context combination through `evaluate()` and compare
the scores, then tune the winner.

### Starting values (in `config.py`)

From the LHDiff paper (Asaduzzaman et al., ICSM 2013):

| Name | Value | Note |
|------|-------|------|
| `CONTENT_METHOD` | `"levenshtein"` | default content_sim method |
| `CONTEXT_METHOD` | `"cosine"` | default context_sim method |
| `CONTENT_WEIGHT` | 0.6 | weight of content_sim |
| `CONTEXT_WEIGHT` | 0.4 | weight of context_sim; the two weights must add up to 1 |
| `THRESHOLD` | 0.45 | minimum combined score to accept a match |
| `CONTEXT_WINDOW` | 4 | lines above and below that make up a line's context |
| `TOP_K` | 15 | candidates kept after SimHash |

These are starting points. Tune them using the evaluation score.

### Sanity check

Mapping a file to itself must map every line to the same line (`1 → 1, 2 → 2, …`).

---

## 5. Where each piece lives

```
lm.py                      CLI: python lm.py <v1> <v2> <out_dir>
lm.sh                      bash wrapper for lm.py
compare.py                 evaluation: python compare.py <dataset_dir>
src/linemapper/
├── config.py              paths, similarity methods, weights, THRESHOLD, sizes
├── cli.py                 run(): read → LineMapper → write XML
├── preprocessing/         input adapter (system)
│   └── read.py            file → list of lines
├── mapping/               the algorithm
│   ├── line_mapper.py     LineMapper class (runs the steps)
│   ├── sanitize.py
│   ├── unix_diff.py
│   ├── simhash.py
│   ├── candidates.py
│   └── similarity.py
├── formatting/            output adapter (system)
│   └── xml_writer.py      pairs → dataset-style XML
└── evaluation/            scoring (system)
    ├── dataset.py         read dataset-style XML
    └── compare.py         run every test, score, average
```

---

## 6. Not covered yet

- **Dataset creation** (goal 2): on the board as a heading only. Design to come.
- **Bug-introducing vs bug-fix changes** (goal 3): not designed yet.
