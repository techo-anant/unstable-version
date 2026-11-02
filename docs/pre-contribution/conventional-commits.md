# Conventional Commits Guide

[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) is a simple, standard format for commit messages.
Because every commit says *what kind* of change it is, tools can read the git history and
**generate the changelog and the next version number automatically**.

## Format

```
<type>(<optional scope>): <short summary>

<optional body: what and why, wrapped at ~72 chars>

<optional footer(s): BREAKING CHANGE: ..., Refs: #42>
```

Rules for the summary line:

- Lowercase type, imperative mood: "add", not "added" or "adds".
- No period at the end.
- Keep it under ~72 characters.
- Scope = the area touched, in lowercase: `auth`, `api`, `ui`, `db`. Agree on a scope list as a team.

## Types

| Type       | Meaning                                            | Changelog category | Version bump |
|------------|----------------------------------------------------|--------------------|--------------|
| `feat`     | A new feature                                      | Added              | MINOR        |
| `fix`      | A bug fix                                          | Fixed              | PATCH        |
| `docs`     | Documentation only (README, comments)              | hidden             | none         |
| `style`    | Formatting, whitespace, semicolons (no logic)      | hidden             | none         |
| `refactor` | Code restructure, no new feature or fix            | hidden             | none         |
| `perf`     | Performance improvement                            | Changed            | PATCH        |
| `test`     | Add or fix tests                                   | hidden             | none         |
| `build`    | Build system, dependencies (npm, pip, gradle)      | hidden             | none         |
| `ci`       | CI config (GitHub Actions, etc.)                   | hidden             | none         |
| `chore`    | Other maintenance that doesn't touch src or tests  | hidden             | none         |
| `revert`   | Reverts an earlier commit                          | depends            | depends      |

Any type with `!` or a `BREAKING CHANGE:` footer → **MAJOR** bump (**MINOR** while we're below `1.0.0`;
see [knowledge.md](../reference/knowledge.md)).

## Examples

```
feat(auth): add password reset via email
fix(api): handle uppercase emails on login
docs: add setup instructions to README
refactor(db): extract query helpers into module
test(auth): cover expired token case
chore: update .gitignore
```

With body and issue reference:

```
fix(ui): prevent double submit on task form

The button stayed enabled while the request was pending, so fast
clicks created duplicate tasks.

Refs: #57
```

Breaking change:

```
feat(api)!: rename /api/task to /api/tasks

BREAKING CHANGE: clients must call /api/tasks instead of /api/task.
```

Revert:

```
revert: feat(ui): add dark mode toggle

This reverts commit 1a2b3c4.
```

## Bad vs good

| Bad                 | Good                                         |
|---------------------|----------------------------------------------|
| `fixed stuff`       | `fix(auth): reject empty passwords`          |
| `Update file.js`    | `refactor(api): split routes into modules`   |
| `WIP`               | (squash before merging, or describe it)      |
| `feat: Added login.`| `feat(auth): add login page`                 |
| `feat: add login and fix nav` | two commits: one `feat`, one `fix`  |

## Team rules

1. **Every commit** on `main` follows this format. Squash-merge PRs and make the squash message conventional.
2. **One logical change per commit.** Don't mix a feature and a fix.
3. Agree on scopes as a team and list them in `CONTRIBUTING.md`.
4. Mark breaking changes with `!` **and** a `BREAKING CHANGE:` footer, and tell the team.
5. Commits are for developers; the changelog is for people. Until changelog generation is automated,
   still write the `CHANGELOG.md` entry by hand in your PR.

## Generating the changelog (later)

Once everyone follows the format, any of these can draft `CHANGELOG.md` and the version from git history:

- **[release-please](https://github.com/googleapis/release-please)** (GitHub Action): opens a "release PR"
  that updates `CHANGELOG.md` and bumps the version. Easiest for GitHub repos.
- **[git-cliff](https://git-cliff.org)**: standalone CLI, highly configurable; `git cliff -o CHANGELOG.md`.
- **[conventional-changelog-cli](https://github.com/conventional-changelog/conventional-changelog)**: Node CLI.

## How the format is enforced

Our own checker, [`scripts/check_commit_message.py`](../../scripts/check_commit_message.py), runs in three places:

| When            | What it checks                                         |
|-----------------|--------------------------------------------------------|
| `git commit`    | The message you just wrote (pre-commit `commit-msg` hook) |
| `git push`      | Every commit you're pushing (pre-commit `pre-push` hook)  |
| Pull request CI | Every commit in the PR **and the PR title**             |

The rules it enforces: the `type(scope): summary` format with the types above, a header of at most
72 characters, no period at the end, a blank second line, and the exact `BREAKING CHANGE: ` footer.
Merge and revert messages created by git are allowed; `fixup!`/`squash!` commits are allowed locally
but blocked on push.

Failed a check? See [knowledge.md](../reference/knowledge.md), Part 2, for how to fix commit messages.

## Cheat sheet

```
feat:      new feature            → MINOR
fix:       bug fix                → PATCH
feat!:     breaking change        → MAJOR (MINOR before 1.0.0)
docs/style/refactor/test/build/ci/chore → no release
```
