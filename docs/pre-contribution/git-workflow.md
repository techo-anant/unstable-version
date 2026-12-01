# Git Workflow

How every team member gets changes into the project.

> **In one line:** nobody pushes to `main`. You push a **branch**, open a **pull request (PR)**,
> and it is merged into `main` after CI passes and someone approves it.

```
  main ──●───────────────────────────────●──────────►
          \                             ↗  squash-merge
           feat/login ──●──●──●── PR ── CI ✅ + review ✅
```

---

## 1. One-time setup (each team member)

You need write access to the repo first: ask the maintainer to add your GitHub username.

```bash
git clone https://github.com/techo-anant/unstable-version.git
cd unstable-version
uv sync                        # Python, .venv, and all dependencies
uv run pre-commit install      # commit + push checks
```

Then open the folder in VS Code, accept the **recommended extensions** prompt, and select `.venv`
as the interpreter. Details: [uv.md](uv.md).

---

## 2. The daily loop (every piece of work)

### Step 1: Start from an up-to-date `main`

```bash
git checkout main
git pull
uv sync
```

### Step 2: Create a branch for one task

```bash
git checkout -b feat/login-page
```

Branch names: `<type>/<short-description>`, using the commit types from
[conventional-commits.md](conventional-commits.md):

```
feat/login-page     fix/csv-encoding     docs/setup-guide     refactor/data-loader
```

### Step 3: Work and commit

```bash
git add src/... notebooks/...
git commit -m "feat(auth): add login form"
```

The pre-commit hooks run automatically:

- **A hook modified files** (formatting, notebook outputs)? Review, `git add` again, re-run the same commit.
- **The message check failed?** Fix the message. See [knowledge.md](../reference/knowledge.md), Part 2.

Commit often, in small logical steps. The commits get squashed when merged anyway.

### Step 4: Push your branch

```bash
git push -u origin feat/login-page    # first push of this branch
git push                              # every push after that
```

The push checks run: every commit message, plus lint and format. If they fail, fix and push again.

### Step 5: Open a pull request

GitHub shows a **"Compare & pull request"** button after you push (or go to the **Pull requests** tab).

- **Title:** a Conventional Commit, e.g. `feat(auth): add login page`.
  We squash-merge, so **the title becomes the commit message on `main`**.
- **Description:** fill in the template.
- **Changelog:** add your entry to `CHANGELOG.md` under `[Unreleased]`. See [changelog-rules.md](changelog-rules.md).
- Not finished but want early feedback? Open it as a **Draft pull request**.

### Step 6: CI and review

- CI runs on GitHub: **Lint, format, and file checks**, **Tests**, **Conventional Commits**
  (all commits + PR title). Results are on the PR's **Checks** tab.
- **PR title check failed?** Edit the title on GitHub and save. CI re-runs by itself.
  Don't use **Re-run jobs** for this: it re-checks the old title.
- **Another team member** reviews it.
- Changes requested? Commit on the same branch and `git push`. The PR updates automatically.
  No need to open a new PR.

### Step 7: Merge

Once CI is green and the PR is approved, click **Squash and merge**.
All your branch's commits become **one clean commit** on `main`.

### Step 8: Clean up

```bash
git checkout main
git fetch --prune                     # also forgets branches deleted on GitHub
git pull
git branch -D feat/login-page         # delete your local branch
```

Why `-D` and not `-d`: squash-merging puts a **new** commit on `main`, so git doesn't recognize
your branch as merged and `-d` refuses with "not fully merged". `-D` deletes it anyway, so only
use it once the PR shows **Merged** on GitHub.

On GitHub, click **Delete branch** on the merged PR (or the maintainer enables auto-delete).

---

## 3. When `main` moves on while you're working

Teammates merge while your branch is open. Bring their changes into your branch:

```bash
git checkout feat/login-page
git fetch origin
git merge origin/main
uv sync                               # in case dependencies changed
git push
```

Do this **at least daily** on long-running branches, and always before asking for a review.

### Resolving a merge conflict

Git stops and lists the conflicted files. For each one:

1. Open it in VS Code. Conflicts are highlighted with **Accept Current / Accept Incoming / Accept Both**,
   or use the **Merge Editor** button.
2. Keep the correct code and remove the conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`).
3. Mark it resolved and finish:

```bash
git add <file>
git commit                            # completes the merge (keep the default "Merge ..." message)
git push
```

Stuck? Cancel the merge and ask for help: `git merge --abort`.

**Special cases:**

- **Conflict in `uv.lock`:** accept either side, then run `uv lock` and `git add uv.lock`.
- **Conflict in a notebook:** notebooks merge badly. That's why only the owner (initials in the
  file name) edits a notebook. If it happens, keep one version and re-apply the other changes by hand.
- **Conflict in `CHANGELOG.md`:** usually both sides added a line. Keep **both** entries.

---

## 4. Rules

1. **Never commit to `main` directly.** Branch protection blocks it anyway.
2. **One branch = one task.** Small PRs get reviewed and merged faster.
3. **Pull `main` + `uv sync`** before starting new work.
4. **Merge `main` into your branch** at least daily if it lives longer than a day.
5. **PR title = Conventional Commit**, because it becomes the commit on `main`.
6. **Review your teammates' PRs** promptly; someone is waiting on you.
7. **Don't bypass the checks** with `--no-verify`. CI will catch it anyway.
8. **Never force-push** to someone else's branch. On your own branch, only use `--force-with-lease`.

---

## 5. Quick reference

| I want to...                         | Command                                   |
|--------------------------------------|-------------------------------------------|
| Get the latest `main`                | `git checkout main && git pull && uv sync`|
| Start a new task                     | `git checkout -b feat/<name>`             |
| See what I changed                   | `git status` / `git diff`                 |
| Commit                               | `git add <files> && git commit -m "..."`  |
| Push my branch (first time)          | `git push -u origin <branch>`             |
| Push again                           | `git push`                                |
| Update my branch with `main`         | `git fetch origin && git merge origin/main` |
| Cancel a merge                       | `git merge --abort`                       |
| Delete a merged branch (see Step 8)  | `git branch -D <branch>`                  |
| Fix a commit mistake                 | See [knowledge.md](../reference/knowledge.md), Part 2  |

---

## 6. For the maintainer (one-time GitHub setup)

**Give access:** repo **Settings** → **Collaborators** → **Add people**: `dignesh1207` and `MarkeKy`.

**Protect `main`:** **Settings** → **Rules** → **Rulesets** (or **Branches**) → rule for `main`:

- Require a pull request before merging, with **1 approval**
- Require status checks to pass: **Lint, format, and file checks**, **Tests**, **Conventional Commits**
  (they appear in the list after CI has run once)
- Block force pushes

**Merge settings:** **Settings** → **General** → **Pull Requests**:

- Allow **squash merging** only; default commit message: **Pull request title**
- Enable **Automatically delete head branches**
