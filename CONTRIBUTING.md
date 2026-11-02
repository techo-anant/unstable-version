# Contributing

Thanks for contributing! Please follow these rules so the history stays consistent for the whole team.

This page is the short version. The full guides are in [docs/](docs/README.md); start with
[docs/pre-contribution/git-workflow.md](docs/pre-contribution/git-workflow.md) for the day-to-day branch → PR → merge flow.

## Setup (once per clone)

We use [uv](https://docs.astral.sh/uv/) to manage Python, the virtual environment, and dependencies.
Install uv first: https://docs.astral.sh/uv/getting-started/installation/

```bash
uv sync                            # installs Python 3.13 if needed, creates .venv, installs everything
uv run pre-commit install          # installs the commit + push checks
```

In VS Code:
- Accept the **"Install recommended extensions"** prompt (Python, Jupyter, Ruff). The list is in `.vscode/extensions.json`.
- Select the `.venv` interpreter (Command Palette → **Python: Select Interpreter**).
- Shared editor settings (format on save with Ruff, etc.) live in `.vscode/settings.json`.
  Put personal preferences in your *User* settings, not in this file.
Run anything with `uv run`, e.g. `uv run pytest`. No activation needed.

## Automatic checks (pre-commit)

| When         | What runs                                                                            |
|--------------|--------------------------------------------------------------------------------------|
| `git commit` | Ruff lint + format (auto-fix), notebook output stripping, file hygiene, message check |
| `git push`   | Every commit message being pushed, Ruff lint + format (check only)                   |

If a hook **modifies files** on commit, review the changes, `git add` them, and commit again.
If a check **fails** on push, fix it (see [docs/reference/knowledge.md](docs/reference/knowledge.md)) and push again.
Do not bypass hooks with `--no-verify`.

Run all checks manually: `uv run pre-commit run --all-files`

## Dependencies

- Runtime packages: `uv add <package>`
- Dev tools (linters, test tools): `uv add --dev <package>`
- Remove: `uv remove <package>` (add `--dev` for dev tools)
- Never edit `uv.lock` by hand, and never use `pip install` in this project.
- Always commit `pyproject.toml` **and** `uv.lock` together.
- After pulling changes, run `uv sync` (`uv run` also syncs automatically).

## Workflow

1. Create a branch from `main`: `feat/short-description`, `fix/short-description`, or `docs/short-description`.
2. Make your changes using [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) for every commit.
3. If your change affects behavior, add an entry to the `[Unreleased]` section of [CHANGELOG.md](CHANGELOG.md).
4. Open a pull request and fill in the template. The **PR title must follow Conventional Commits**:
   we squash-merge, so the title becomes the commit message on `main`.
5. **CI must pass** (lint/format, tests, commit messages, PR title). See the *Checks* tab on the PR.
6. At least one **other team member** reviews and approves it.

Found a bug or have an idea? Open an issue using the **Bug report** or **Feature request** template.

## Commit messages

Format:

```
<type>(<optional scope>): <short summary>
```

| Type       | Use for                                          | Changelog category |
|------------|--------------------------------------------------|--------------------|
| `feat`     | A new feature                                    | Added              |
| `fix`      | A bug fix                                        | Fixed              |
| `docs`     | Documentation only                               | (none)             |
| `style`    | Formatting, whitespace (no code behavior change) | (none)             |
| `refactor` | Code change that neither fixes nor adds anything | (none)             |
| `perf`     | Performance improvement                          | Changed            |
| `test`     | Adding or fixing tests                           | (none)             |
| `build`    | Build system or dependencies                     | (none)             |
| `ci`       | CI configuration                                 | (none)             |
| `chore`    | Other maintenance                                | (none)             |
| `revert`   | Reverts a previous commit                        | depends            |

Examples:

```
feat(auth): add password reset via email
fix(api): handle uppercase emails on login
docs: update setup steps in README
```

Breaking changes: add `!` after the type and a `BREAKING CHANGE:` footer:

```
feat(api)!: rename /api/task to /api/tasks

BREAKING CHANGE: clients must call /api/tasks instead of /api/task.
```

## Changelog

- Every PR that changes behavior **must** update `[Unreleased]` in `CHANGELOG.md`. Reviewers should request changes if it is missing.
- Use only these categories, in this order: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`.
- One change per bullet, written for people, ending with `(#PR, @github-handle)`.
- Do not edit entries of already released versions (except typos).

## Versioning

We use [Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

- **MAJOR**: breaking change (`feat!` / `BREAKING CHANGE`). Before `1.0.0`, breaking changes bump MINOR instead.
- **MINOR**: new feature (`feat`)
- **PATCH**: bug fix (`fix`)

The rotating release owner moves `[Unreleased]` into a new version section, dates it, and tags the release (`git tag v0.2.0`).
