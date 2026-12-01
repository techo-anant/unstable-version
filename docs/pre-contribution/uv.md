# Working with uv

We use **[uv](https://docs.astral.sh/uv/)** instead of pip. One tool handles the Python version,
the virtual environment, and all dependencies, and it is very fast.

> **Golden rule:** in this project, never run `pip install`. Use `uv add`, `uv sync`, and `uv run`.

---

## 1. The key idea (2-minute version)

| File                | What it is                                                     | Who edits it          |
|---------------------|----------------------------------------------------------------|-----------------------|
| `pyproject.toml`    | What the project **needs** (`requests>=2.32`)                  | uv (`uv add`), rarely you |
| `uv.lock`           | The **exact** version of every package, including sub-dependencies | uv only, never by hand |
| `.python-version`   | The Python version everyone uses (`3.13`)                      | Agreed by the team    |
| `.venv/`            | The virtual environment, created and updated by uv             | Nobody, and not committed |

- uv **creates `.venv` for you** and keeps it matching `uv.lock`.
- `uv run <command>` runs inside `.venv` **without activating it**, and syncs it first if needed.
- Because everyone installs from the same `uv.lock`, everyone has **identical** packages.

---

## 2. Install uv (once per computer)

**macOS / Linux:**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

or with Homebrew: `brew install uv`

**Windows (PowerShell):**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Restart the terminal, then check:

```bash
uv --version
```

Keep it updated: `uv self update` (or `brew upgrade uv` if installed with Homebrew).
The project needs uv **0.13.6 or newer**.

> You do **not** need to install Python yourself. uv downloads Python 3.13 automatically.

---

## 3. First-time setup (once per clone)

```bash
git clone https://github.com/techo-anant/unstable-version.git
cd unstable-version
uv sync                       # installs Python 3.13 if needed, creates .venv, installs everything
uv run pre-commit install     # enables the commit + push checks
```

That's it. No `venv`, no `activate`, no `pip install -r`.

**VS Code:** Command Palette (`Cmd/Ctrl + Shift + P`) → **Python: Select Interpreter** → choose `./.venv`.

---

## 4. Daily workflow

```bash
git pull
uv sync                        # update .venv to match the latest uv.lock
uv run python main.py          # run a script
uv run pytest                  # run tests
uv run ruff check .            # lint
uv run ruff format .           # format
```

`uv run` syncs automatically, so `uv sync` after pulling is optional but a good habit.

**Prefer activating?** You can, it's a normal venv:

```bash
source .venv/bin/activate      # macOS / Linux
.venv\Scripts\activate         # Windows
python main.py                 # now plain commands work
deactivate
```

---

## 5. Adding and removing packages

| Task                                   | Command                              |
|----------------------------------------|--------------------------------------|
| Add a package the project needs to run | `uv add requests`                    |
| Add with a minimum version             | `uv add "pandas>=2.2"`               |
| Add a dev-only tool (tests, linters)   | `uv add --dev pytest-cov`            |
| Remove a package                       | `uv remove requests`                 |
| Remove a dev tool                      | `uv remove --dev pytest-cov`         |
| See what's installed                   | `uv tree`                            |

`uv add` does three things at once: updates `pyproject.toml`, updates `uv.lock`, installs into `.venv`.

**Then commit both files together**, with a `build` commit:

```bash
git add pyproject.toml uv.lock
git commit -m "build: add requests for API calls"
```

> If you edit `pyproject.toml` by hand, run `uv lock` afterwards. The pre-commit hook will also
> catch it: it updates `uv.lock` and stops the commit. Just `git add uv.lock` and commit again.

---

## 6. Updating packages

```bash
uv lock --upgrade-package pandas   # upgrade one package (within pyproject.toml limits)
uv lock --upgrade                  # upgrade everything
uv sync                            # install the upgrades
```

Upgrades change `uv.lock` for **everyone**, so do them in their own PR:
`build: upgrade pandas to 2.3`. Run the tests first.

---

## 7. Jupyter notebooks

- `ipykernel` is already a dev dependency, so VS Code can run notebooks out of the box.
- Open a `.ipynb` file → **Select Kernel** (top right) → **Python Environments** → `.venv`.
- Prefer the browser instead of VS Code?

  ```bash
  uv run --with jupyter jupyter lab
  ```

  (`--with` adds Jupyter temporarily, without adding it to the project.)
- Packages your notebook needs go in the project like any other: `uv add matplotlib`.
- Don't use `!pip install` inside notebooks. Add it with `uv add` in the terminal instead.

---

## 8. Python version

- The version is set in `.python-version` (`3.13`) and the minimum in `pyproject.toml` (`requires-python`).
- uv installs it automatically. To see installed versions: `uv python list --only-installed`.
- Changing the team's Python version is a team decision:
  `uv python pin 3.14`, then `uv sync`, commit `.python-version`, and tell everyone.

---

## 9. Project version

```bash
uv version                    # show the current version (e.g. 0.1.0)
uv version --bump patch       # 0.1.0 -> 0.1.1
uv version --bump minor       # 0.1.0 -> 0.2.0
uv version --bump major       # 0.1.0 -> 1.0.0
```

See [knowledge.md](../reference/knowledge.md) for when to bump which, and the full release steps.

---

## 10. pip → uv cheat sheet

| pip way                                  | uv way                         |
|------------------------------------------|--------------------------------|
| `python -m venv .venv`                   | `uv sync` (automatic)          |
| `source .venv/bin/activate`              | not needed, use `uv run`       |
| `pip install -r requirements.txt`        | `uv sync`                      |
| `pip install requests` + edit requirements | `uv add requests`            |
| `pip uninstall requests` + edit requirements | `uv remove requests`       |
| `pip install --upgrade requests`         | `uv lock --upgrade-package requests` |
| `pip list` / `pip freeze`                | `uv tree` / `uv pip list`      |
| `python script.py`                       | `uv run script.py`             |
| `pytest`                                 | `uv run pytest`                |
| `pyenv install 3.13`                     | `uv python install 3.13` (or automatic) |

---

## 11. Troubleshooting

| Problem                                              | Fix                                                        |
|------------------------------------------------------|------------------------------------------------------------|
| `ModuleNotFoundError` after `git pull`               | `uv sync`                                                  |
| VS Code says package not found / wrong Python        | Select `./.venv` as interpreter (section 3)                |
| `.venv` seems broken                                 | Delete it (`rm -rf .venv`) and run `uv sync`               |
| Commit stopped by **uv-lock** hook                   | `git add uv.lock` and commit again                         |
| Merge conflict in `uv.lock`                          | Take either side, then run `uv lock` to regenerate it, and `git add uv.lock` |
| "Required uv version" error                          | `uv self update` (or `brew upgrade uv`)                    |
| `uv: command not found`                              | Restart the terminal after installing, or reinstall (section 2) |
| macOS: `No module named 'linemapper'` even after `uv sync` | The repo is probably in an iCloud-synced folder (Desktop/Documents), which hides `.venv`'s `.pth` file, and Python 3.13 skips hidden ones. Quick fix: `chflags nohidden .venv/lib/python3.13/site-packages/*.pth`. Lasting fix: move the repo out of iCloud (e.g. `~/code/`) |

---

## 12. Rules for the team

1. **Never** use `pip install` in this project, and never commit a `requirements.txt`.
2. **Never** edit `uv.lock` by hand.
3. Always commit `pyproject.toml` and `uv.lock` **together**.
4. Dependency changes use the `build` commit type: `build: add pandas`.
5. Run `uv sync` after every `git pull`.
6. Dev-only tools go in `--dev`; only what the app needs to run goes in normal dependencies.
7. Package upgrades and Python version changes get their own PR and a heads-up to the whole team.
