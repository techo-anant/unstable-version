# Unstable Version

A tool that tracks how lines move between two versions of a file.
Course project for **COMP-3110: Introduction to Software Engineering**.

## Project goals

1. **Line mapping:** given two versions of a file, report which lines of the old file match which lines of the new file.
2. **Evaluation:** contribute a new dataset with line-tracking information for at least 25 files, and evaluate the tool on both the new and the existing dataset.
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
uv run pre-commit run --all-files    # all checks pass
```

## Everyday commands

| Task                    | Command                    |
|-------------------------|----------------------------|
| Update after `git pull` | `uv sync`                  |
| Run a script            | `uv run python <file>.py`  |
| Run tests               | `uv run pytest`            |
| Add a package           | `uv add <package>`         |
| Format and lint         | `uv run ruff format . && uv run ruff check .` |

## Project structure

```
lm.py, lm.sh  run line mapping from the terminal
src/          the tool's source code (package: linemapper)
notebooks/    experiments and exploration
tests/        tests
data/         datasets (local only, not in git)
reports/      figures and results for the submission
docs/         team guides
scripts/      project tooling
```

How it all fits together: [docs/reference/architecture.md](docs/reference/architecture.md).

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first pull request.
Full guides are in [docs/](docs/README.md). Start with the **pre-contribution** ones.
