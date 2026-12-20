# Unstable Version

A tool that tracks how lines move between two versions of a file.
Course project for **COMP-3110: Introduction to Software Engineering**.

## Project goals

1. **Line mapping:** given two versions of a file, report which lines of the old file match which lines of the new file.
2. **Evaluation:** contribute a new dataset of at least 5 file pairs with at least 50 line mappings verified by the group, and evaluate the tool on both the new and the existing dataset.
3. **Extension:** use the line mapping to tell bug-introducing changes apart from bug-fix changes.

## Team: Unstable Version

| Name              | GitHub                                        |
|-------------------|-----------------------------------------------|
| Anant Kumar Singh | [techo-anant](https://github.com/techo-anant) |
| Dignesh Solanki   | [dignesh1207](https://github.com/dignesh1207) |
| Sharmarke Kedie   | [MarkeKy](https://github.com/MarkeKy)         |

## Getting started

**You need:** [Git](https://git-scm.com/downloads), [uv](https://docs.astral.sh/uv/getting-started/installation/) (0.13.6 or newer), and [VS Code](https://code.visualstudio.com/) (recommended).
You don't need to install Python: uv installs the right version for you.

```bash
# 1. Clone the repo
git clone https://github.com/techo-anant/unstable-version.git
cd unstable-version

# 2. Install Python 3.13, create .venv, and install all dependencies
uv sync

# 3. Turn on the automatic commit/push checks
uv run pre-commit install
```

4. Open the folder in VS Code, accept the **recommended extensions** prompt,
   and select `.venv` as the interpreter (Command Palette → **Python: Select Interpreter**).

**Check it works:**

```bash
uv run python --version              # Python 3.13.x
uv run pytest                        # all tests pass
uv run pre-commit run --all-files    # all checks pass
```

## Using the tool

### Map lines between two versions of a file

```bash
uv run python lm.py <v1> <v2> <out_dir>
```

- `<v1>`: the old version of the file
- `<v2>`: the new version of the file
- `<out_dir>`: the folder to save the result in (created if missing)

It writes `<out_dir>/<v1>_to_<v2>.xml` and prints its path. Each line of `<v1>` gets one
`<LOCATION ORIG="old line" NEW="new line" />`, where `NEW="-1"` means the line was deleted.

`./lm.sh <v1> <v2> <out_dir>` does the same thing and works from any folder.

### Evaluate on the dataset

1. Get `EvaluationDataset.zip` (shared by the course), put it in `data/raw/`, and unzip it:

   ```bash
   unzip data/raw/EvaluationDataset.zip -d data/raw -x '__MACOSX/*'
   ```

2. Run the evaluation:

   ```bash
   uv run python compare.py data/raw/eclipseTest
   ```

It prints the % of lines mapped correctly for each file, then the average.
Our XML output goes to `data/processed/` (change it with `--out <folder>`).

If the folder is missing, has no `.xml` answer files, or a test's version file or `.xml` is missing
or broken, it prints `error: ...` naming the problem and exits with code 1 instead of a score.

Note: `FontData` always prints a version 1 sanity-check warning. That comes from a typo in the
dataset's answers (`ORIG="104" NEW="103"`), not from our code.

### Evaluate on our own dataset

Our dataset is committed in [dataset/](dataset/): 10 pairs of file versions (Python, JavaScript, PHP
and HTML) with their expected line mappings.
See [dataset/README.md](dataset/README.md) for how it was made.

```bash
uv run python compare.py dataset
```

Version files can have any extension (`X_1.java`, `X_1.py`, ...).

## Everyday commands

| Task                    | Command                    |
|-------------------------|----------------------------|
| Update after `git pull` | `uv sync`                  |
| Map lines of two files  | `uv run python lm.py <v1> <v2> <out_dir>` |
| Evaluate on a dataset   | `uv run python compare.py data/raw/eclipseTest` |
| Evaluate on our dataset | `uv run python compare.py dataset` |
| Tune the settings       | `uv run python scripts/tune.py methods data/raw/eclipseTest` |
| Run tests               | `uv run pytest`            |
| Run any script          | `uv run python <file>.py`  |
| Add a package           | `uv add <package>`         |
| Format and lint         | `uv run ruff format . && uv run ruff check .` |

## Project structure

```
lm.py, lm.sh  run line mapping from the terminal
compare.py    evaluate line mapping on a dataset
src/          the tool's source code (package: linemapper)
notebooks/    experiments and exploration
tests/        tests
data/         datasets (local only, not in git)
dataset/      our own line-tracking dataset (committed)
reports/      figures and results for the submission
docs/         team guides
scripts/      project tooling
```

How it all fits together: [docs/reference/architecture.md](docs/reference/architecture.md).

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first pull request.
Full guides are in [docs/](docs/README.md). Start with the **pre-contribution** ones.
