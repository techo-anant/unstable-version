# Architecture

How the line-mapping tool is put together, as agreed at the team whiteboard session.
Photos of the original board are in [images/](images/).

> **Status:** the folders and files exist, but nothing is implemented yet.
> Each file has a one-line docstring saying what it will hold.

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

## 2. The mapping algorithm (`mapping/`)

Run inside the `LineMapper` class (`mapping/line_mapper.py`), in this order:

| Step | File | What it does |
|------|------|--------------|
| 0 | `preprocessing/sanitize.py` | Sanitize both versions (normalize lines) |
| 1 | `mapping/unix_diff.py` | Unix diff matches unchanged lines. Only the **leftover** lines go on |
| 2 | `mapping/simhash.py` | SimHash fingerprint for each leftover line |
| 3 | `mapping/candidates.py` | Keep the **top-k** (k = 15) closest candidates in the new version for each old line |
| 4 | `mapping/similarity.py` | Score each candidate: `combined = CONTENT × content_sim + CONTEXT × context_sim` |
| 5 | `mapping/line_mapper.py` | Accept the best candidate if `combined ≥ THRESHOLD`, otherwise the line is unmapped |

- **content_sim**: how similar the line itself is (edit distance).
- **context_sim**: how similar the surrounding lines are (cosine similarity).

### Starting values (in `config.py`)

| Name | Value | Note |
|------|-------|------|
| `THRESHOLD` | 0.5 | minimum combined score to accept a match |
| `CONTENT` | 0.6 | weight of content_sim |
| `CONTEXT` | 0.4 | weight of context_sim; `CONTENT + CONTEXT` must equal 1 |
| top-k | 15 | candidates kept after SimHash |

These are starting points. Tune them using the evaluation score.

### Sanity check

Mapping a file to itself must map every line to the same line (`1 → 1, 2 → 2, …`).

---

## 3. Where each piece lives

```
lm.py                      CLI: python lm.py <v1> <v2> <out_dir>
lm.sh                      bash wrapper for lm.py
src/linemapper/
├── config.py              THRESHOLD, weights, top-k, paths
├── cli.py                 argument parsing for lm.py
├── preprocessing/         input adapter
│   └── sanitize.py
├── mapping/               the algorithm
│   ├── line_mapper.py     LineMapper class (runs the steps)
│   ├── unix_diff.py
│   ├── simhash.py
│   ├── candidates.py
│   └── similarity.py
├── formatting/            output adapter
│   └── xml_writer.py
└── evaluation/            scoring against the dataset
    ├── dataset.py
    └── compare.py
```

---

## 4. Not covered yet

- **Dataset creation** (goal 2): on the board as a heading only. Design to come.
- **Bug-introducing vs bug-fix changes** (goal 3): not designed yet.
