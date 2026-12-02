# Project Structure

How the repository is organized, what goes where, and how the pieces work together.

> Our package is `linemapper`. The system and the algorithm are written and tuned
> (see the status note in [architecture.md](../reference/architecture.md), which also shows how the pieces connect).

---

## 1. The layout

```
unstable-version/
├── lm.py, lm.sh               ← run line mapping from the terminal
├── compare.py                 ← evaluate line mapping on a dataset
├── src/
│   └── linemapper/            ← reusable Python code (the "library")
│       ├── __init__.py
│       ├── config.py          # paths, thresholds, weights in one place
│       ├── cli.py             # argument parsing for lm.py
│       ├── preprocessing/     # input adapter: raw → processed input
│       ├── mapping/           # the line-mapping algorithm
│       ├── formatting/        # output adapter: index pairs → file.xml
│       ├── evaluation/        # scoring against the dataset
│       └── bug_tracking/      # goal 3: bug-introducing commits
│
├── notebooks/                 ← exploration and experiments
│   ├── 01-ab-initial-exploration.ipynb
│   └── 02-cd-cleaning-tests.ipynb
│
├── tests/                     ← pytest tests, one file per module in src/
│   ├── test_read.py           #   tests for preprocessing/read.py
│   ├── test_simhash.py        #   tests for mapping/simhash.py
│   └── ...
│
├── scripts/                   ← tooling and one-off tasks (e.g. the commit message checker)
├── data/                      ← local datasets, NOT in git (see data/README.md)
│   ├── raw/                   #   original files, never edited
│   └── processed/             #   produced by our code
├── reports/                   ← optional: figures/outputs for the course submission
│   └── figures/
├── docs/                      ← team guides: pre-contribution/ + reference/
│
├── .github/                   ← CI workflow, PR template, issue templates
├── .vscode/                   ← shared editor settings + recommended extensions
├── .venv/                     ← virtual environment, created by uv, NOT in git
├── pyproject.toml             ← project settings + dependencies
├── uv.lock                    ← exact dependency versions (never edit by hand)
├── .python-version            ← Python version for everyone
├── .pre-commit-config.yaml    ← automatic commit/push checks
├── .gitattributes             ← line endings (LF everywhere), binary files
├── README.md
├── CHANGELOG.md
└── CONTRIBUTING.md
```

**Main idea:** `src/` contains **only the importable Python package**, the reusable code.
Notebooks, tests, data, and scripts live **next to** `src/`, not inside it.

---

## 2. What goes where

| Folder        | Put here                                               | Don't put here                       |
|---------------|--------------------------------------------------------|--------------------------------------|
| `src/linemapper/` | Reusable functions and classes, used by more than one notebook/script | Experiments, one-off code, data |
| `notebooks/`  | Exploration, experiments, showing results              | Functions other people need to reuse |
| `tests/`      | `pytest` tests for code in `src/`                      | Notebooks, data                      |
| `scripts/`    | Tooling, one-off tasks (e.g. download data, export report) | Core project logic               |
| `data/`       | Datasets (local only)                                  | Code                                 |
| `reports/`    | Final figures/tables for submission                    | Raw data                             |

---

## 3. Inside the package (`src/linemapper/`)

- **`config.py`**: paths (`DATA_DIR = PROJECT_ROOT / "data"`), thresholds, weights.
  Nobody hardcodes `/Users/someone/...` anywhere; everyone imports paths from here.
- **`cli.py`**: reads the command-line arguments for `lm.py`. No logic of its own.
- **`preprocessing/`**: reads raw files into lists of lines for the algorithm (`read.py`). Cleaning the lines is the algorithm's job.
- **`mapping/`**: the core logic. Takes clean input, returns pairs of `(idx_v1, idx_v2)`. Knows nothing about files or XML.
- **`formatting/`**: turns those pairs into the output format (`file.xml`). The only place that knows the XML layout.
- **`evaluation/`**: loads the given dataset and compares our output with the expected result.
- **`bug_tracking/`**: goal 3. Finds bug-fix commits, follows the lines they changed back to the commit that introduced them, and compares that with `git blame`. Who owns which file is in [architecture.md](../reference/architecture.md), section 6.

The step-by-step algorithm is in [architecture.md](../reference/architecture.md).

### Why `src/` and not the package at the root?

With `src/`, code can only be imported once the package is **installed**. uv does this automatically on
`uv sync`. This guarantees that tests and notebooks use the code exactly like a real user would,
and avoids "works on my machine" import bugs.

---

## 4. Notebooks vs `src/`: the workflow

| | `notebooks/` | `src/` |
|---|---|---|
| Purpose | Explore, try ideas, show results | Reusable, tested code |
| Quality bar | Can be messy | Clean, reviewed, tested |
| Imported by others? | Never | Yes: by notebooks, tests, scripts |

**The cycle:**

1. Experiment in a notebook.
2. When a piece of code is useful (e.g. a cleaning function), **move it into `src/`** and add a test.
3. Import it back into the notebook:

   ```python
   from linemapper.preprocessing.read import read_lines
   ```

Everyone then uses the same tested function instead of copy-pasting cells.
Notebooks stay short; the real code lives in `src/`.

### Notebook naming

```
<number>-<initials>-<short-description>.ipynb
01-ab-initial-exploration.ipynb
02-cd-cleaning-tests.ipynb
```

- The number keeps them in order.
- The initials show who owns it, so **only the owner edits it**. Notebooks merge badly in git.
  Want to build on someone's notebook? Copy it with your own number and initials.

---

## 5. Working with Jupyter notebooks

### The notebook vs the "instance" (kernel)

- The **notebook file** (`.ipynb`) goes in `notebooks/`.
- The **kernel** (the Python process that runs the cells) is the project's **`.venv`**, at the project root.
  **Do not** create a separate environment or Jupyter install inside `notebooks/`.
  One project = one `.venv` = the same packages for code, tests, and notebooks.

### Option A: VS Code (recommended)

1. Create the file: right-click `notebooks/` → **New File** → `03-xy-my-experiment.ipynb`
   (or Command Palette → **Create: New Jupyter Notebook**, then save it into `notebooks/`).
2. Top right → **Select Kernel** → **Python Environments** → `.venv`.
3. Run cells. No `jupyter` command needed; VS Code runs the kernel itself (via `ipykernel`, already installed).

### Option B: Jupyter Lab in the browser

Run it **from the project root**, not from inside `notebooks/`:

```bash
uv run --with jupyter jupyter lab
```

Then open `notebooks/` in the file browser on the left.

### File paths inside notebooks

By default a notebook's working directory is the folder it is in (`notebooks/`).
Our `.vscode/settings.json` changes this so **VS Code runs notebooks from the project root**,
but Jupyter Lab and other tools don't. Avoid `"../data/raw/file.csv"`; it's fragile.

Always use the paths from `config.py`, which work everywhere:

```python
from linemapper.config import RAW_DATA_DIR

df = pd.read_csv(RAW_DATA_DIR / "file.csv")
```

### Adding packages for notebooks

```bash
uv add matplotlib        # in the terminal, from the project root
```

Never use `!pip install` inside a notebook. It bypasses `uv.lock`, so your teammates won't get the package.

### Outputs

Outputs are stripped automatically on commit (`nbstripout`). Notebooks in git contain **code only**.
If a result matters for the submission, save it as a file in `reports/figures/`.

---

## 6. Tests

- Tests live in `tests/`, and file names start with `test_`.
- Mirror the package: code in `src/linemapper/preprocessing/read.py` → tests in `tests/test_read.py`.
- Run them with:

  ```bash
  uv run pytest
  ```

- Any function moved from a notebook into `src/` should get at least one test.

---

## 7. Quick rules

1. Reusable code → `src/`. Experiments → `notebooks/`. Never the other way round.
2. Notebooks import from `src/`; `src/` **never** imports from notebooks.
3. One `.venv` at the project root for everything. No extra environments.
4. Paths come from `config.py`, never hardcoded.
5. Only edit notebooks with your initials on them.
6. Data stays in `data/` and never goes into git.
