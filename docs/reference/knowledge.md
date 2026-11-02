# Team Knowledge Base

Reference notes for the team: how we version the project, and how to fix common commit mistakes.

---

## Part 1: Version Numbers

We use [Semantic Versioning (SemVer)](https://semver.org/). A version looks like:

```
MAJOR.MINOR.PATCH
  1  .  4  .  2
```

### What each number means

| Part      | Bump when...                                                        | Example change                              | Example bump        |
|-----------|---------------------------------------------------------------------|---------------------------------------------|---------------------|
| **MAJOR** | You make a **breaking change**: other code or users must adapt      | Renamed a function/API, removed a feature   | `1.4.2` → `2.0.0`   |
| **MINOR** | You **add a feature** that is backward compatible                   | New page, new endpoint, new option          | `1.4.2` → `1.5.0`   |
| **PATCH** | You **fix a bug**, nothing new, nothing breaks                      | Fixed a crash, corrected a calculation      | `1.4.2` → `1.4.3`   |

**Reset rule:** when you bump a number, everything to its right goes back to `0`.

- Bump MINOR on `1.4.2` → `1.5.0` (not `1.5.2`)
- Bump MAJOR on `1.4.2` → `2.0.0`

Multiple changes in one release? **Use the biggest one.** Three fixes + one feature = MINOR bump.

### How commits map to version bumps

| Commit type                                 | Bump    |
|---------------------------------------------|---------|
| `feat!:` or `BREAKING CHANGE:` footer       | MAJOR   |
| `feat:`                                     | MINOR   |
| `fix:`, `perf:`                             | PATCH   |
| `docs`, `style`, `refactor`, `test`, `build`, `ci`, `chore` | none (no release on their own) |

### Before 1.0.0 (development phase)

- Start the project at **`0.1.0`**.
- While the major is `0`, use the same rules as above (`feat` → MINOR, `fix` → PATCH), with one exception:
  **breaking changes bump MINOR, not MAJOR** (`0.3.0` → `0.4.0`). MAJOR stays `0` until `1.0.0`.
- Release **`1.0.0`** at the final course submission.

Our milestone plan:

| Version | Milestone                                                      |
|---------|----------------------------------------------------------------|
| `0.1.0` | Project setup                                                  |
| `0.2.0` | Goal 1: line mapping between two versions of a file            |
| `0.3.0` | Goal 2: new dataset + evaluation on the new and old datasets   |
| `0.4.0` | Goal 3: telling bug-introducing changes apart from bug fixes   |
| `1.0.0` | Final submission                                               |

Bug-fix releases in between are PATCH bumps, e.g. `0.2.0` → `0.2.1`.

### Pre-release versions (optional)

For something not final yet, add a suffix with `-`:

```
1.0.0-alpha.1  →  1.0.0-beta.1  →  1.0.0-rc.1  →  1.0.0
```

`rc` = release candidate. Pre-releases always sort **before** the final version.

### Where the version is tracked

Keep the version in **these places, always in sync**:

1. **`CHANGELOG.md`**: section heading `## [1.2.0] - 2026-11-02`
2. **Git tag**: `v1.2.0` on the release commit
3. **Code**: `pyproject.toml` is the source of truth. Change it with `uv version --bump ...`, not by hand:
   ```toml
   [project]
   name = "our-project"
   version = "1.2.0"
   ```
   Check the current version with `uv version`.

### Release steps (release owner)

```bash
git checkout main
git pull

# 1. In CHANGELOG.md: rename [Unreleased] to [1.2.0] - YYYY-MM-DD,
#    add a new empty [Unreleased] above it.
# 2. Bump the version in pyproject.toml (also updates uv.lock):
uv version --bump minor     # or: major / patch

git add CHANGELOG.md pyproject.toml uv.lock
git commit -m "chore(release): 1.2.0"

git tag -a v1.2.0 -m "Release 1.2.0"
git push
git push origin v1.2.0
```

Useful tag commands:

```bash
git tag                          # list all tags
git describe --tags --abbrev=0   # show the latest tag
git log v1.1.0..v1.2.0 --oneline # commits between two releases
git tag -d v1.2.0                # delete a local tag (mistake, not pushed yet)
git push origin --delete v1.2.0  # delete a pushed tag (tell everyone!)
```

---

## Part 2: Fixing Commit Mistakes

### ⚠️ The golden rule: pushed or not pushed?

Always check first:

```bash
git status          # "Your branch is ahead of 'origin/...' by N commits" = not pushed yet
git log --oneline -5
```

| Situation                               | Safe to rewrite history?                                      |
|-----------------------------------------|---------------------------------------------------------------|
| **Not pushed yet**                      | ✅ Yes, fix it freely                                          |
| **Pushed to your own feature branch**   | ⚠️ Yes, but you must force-push with `--force-with-lease`      |
| **Pushed to `main` / shared branch**    | ❌ **No.** Don't rewrite. Use `git revert` or a new commit      |

Always use `--force-with-lease` instead of `--force`: it refuses to overwrite if someone else pushed in the meantime.

---

### 1. Wrong message on the **last** commit

```bash
git commit --amend -m "fix(auth): reject empty passwords"
```

Or open the editor to edit the existing message:

```bash
git commit --amend
```

If it was already pushed to **your feature branch**:

```bash
git push --force-with-lease
```

---

### 2. Wrong message on an **older** commit (not the last one)

Use interactive rebase. Replace `3` with how many commits back you need to go:

```bash
git rebase -i HEAD~3
```

An editor opens listing the commits (oldest at top):

```
pick a1b2c3d feat: add login
pick d4e5f6a fixed stuff          <- the bad one
pick 0789abc docs: update readme
```

Change `pick` to `reword` (or `r`) on the bad line, save, and close. Git then opens the message for that commit so you can rewrite it:

```
reword d4e5f6a fixed stuff
```

Then, if already pushed to your feature branch:

```bash
git push --force-with-lease
```

Stuck in a rebase? Cancel it safely:

```bash
git rebase --abort
```

---

### 3. Forgot to include a file in the last commit

```bash
git add forgotten_file.py
git commit --amend --no-edit     # --no-edit keeps the same message
```

---

### 4. Committed a file by mistake (e.g. `.env`, a big dataset)

Remove it from the last commit but keep it on your disk:

```bash
git rm --cached .env
git commit --amend --no-edit
```

Then add it to `.gitignore` so it doesn't happen again.

> ⚠️ If a **secret** (password, API key) was pushed, consider it leaked: **change the key immediately**. Removing it from git does not remove it from GitHub's history or from people who already pulled.

---

### 5. Undo the last commit (not pushed)

| Command                     | What happens to the commit | What happens to your changes      |
|-----------------------------|----------------------------|-----------------------------------|
| `git reset --soft HEAD~1`   | Removed                    | Kept and **still staged**         |
| `git reset HEAD~1`          | Removed                    | Kept but **unstaged**             |
| `git reset --hard HEAD~1`   | Removed                    | ❌ **Deleted permanently**         |

Most of the time you want `--soft`: undo the commit, fix things, and commit again properly.

---

### 6. Undo a commit that is already on `main` (pushed)

Don't rewrite shared history. Create a new commit that reverses it:

```bash
git revert <commit-hash>
```

This creates a commit like `Revert "feat(ui): add dark mode"`, which is safe for everyone. Find the hash with `git log --oneline`.

---

### 7. Committed to the wrong branch (e.g. to `main` instead of a feature branch)

Not pushed yet:

```bash
git branch feat/my-feature    # create a branch that keeps your commit
git reset --hard HEAD~1       # remove the commit from main (it lives on in feat/my-feature)
git checkout feat/my-feature
```

Use `HEAD~2`, `HEAD~3`, etc. if you made more than one commit.

---

### 8. Too many messy commits ("wip", "fix", "fix again")

Combine them into one clean commit before opening the PR:

```bash
git rebase -i HEAD~4
```

Keep the first line as `pick`, change the others to `squash` (or `s`):

```
pick   a1b2c3d feat(ui): add task form
squash d4e5f6a wip
squash 0789abc fix again
squash 1234567 oops
```

Save and close. Git asks for one combined message: write a proper conventional one. Then:

```bash
git push --force-with-lease
```

Easier alternative: use **"Squash and merge"** on GitHub and edit the final commit message there so it follows the format.

---

### 9. Fix the author name/email on the last commit

```bash
git config user.name "Your Name"
git config user.email "you@example.com"
git commit --amend --reset-author --no-edit
```

---

### 10. "I broke everything and lost a commit": the safety net

Git remembers every position your branch has been at for ~90 days:

```bash
git reflog
```

Output looks like:

```
a1b2c3d HEAD@{0}: reset: moving to HEAD~1
d4e5f6a HEAD@{1}: commit: feat(auth): add login     <- the "lost" commit
```

Get it back:

```bash
git reset --hard d4e5f6a
```

or put it on a new branch to be safe:

```bash
git branch rescue d4e5f6a
```

---

## Part 3: Writing Multi-line Commit Messages

`git commit -m "..."` with a single `-m` only gives you the one-line summary. A body or a
`BREAKING CHANGE:` footer needs more lines. Use one of the options below.

The message must end up in this shape (blank lines matter):

```
<type>(<scope>): <summary>
                                    ← blank line
<optional body>
                                    ← blank line
<optional footer, e.g. BREAKING CHANGE: ... or Refs: #42>
```

### Option 1: Open an editor (recommended)

```bash
git commit
```

Git opens an editor. Write the summary on line 1, leave line 2 blank, write the rest below.
Save and close the file to finish the commit. Close it without saving, or leave the message empty, to cancel.
Lines starting with `#` are ignored.

Make VS Code the editor git opens (one-time setup):

```bash
git config --global core.editor "code --wait"
```

`--wait` makes git wait until you close the tab. Requires the `code` command:
in VS Code, open the Command Palette → **"Shell Command: Install 'code' command in PATH"**
(macOS; on Windows it is installed by default).

### Option 2: Multiple `-m` flags (works in every terminal)

Each `-m` becomes a separate paragraph, and git adds the blank lines between them for you:

```bash
git commit -m "feat(api)!: return tasks as a dict keyed by task id" \
           -m "Lookups were O(n) with the old list format." \
           -m "BREAKING CHANGE: get_tasks() now returns dict[int, Task]. Use .values() to iterate."
```

The trailing `\` continues the command on the next line (macOS/Linux/Git Bash).
In **Windows PowerShell** use a backtick `` ` `` instead of `\`, or write it all on one line.

### Option 3: Open quote and press Enter (macOS/Linux shells)

In `zsh`/`bash`, a quote that isn't closed yet lets you type several lines:

```bash
git commit -m "fix(ui): prevent double submit on task form

The button stayed enabled while the request was pending.

Refs: #57"
```

Press Enter after each line; the command runs when you close the quote and press Enter.

### Option 4: Write the message in a file

Useful for long messages or when you want to prepare the message first:

```bash
git commit -F commit-msg.txt
```

Don't commit the message file itself. Delete it afterwards.

### Check the result

```bash
git log -1              # show the full message of the last commit
```

Made a mistake? `git commit --amend` reopens the last message in your editor (see Part 2).

---

## Quick reference

| Problem                                   | Command                                           |
|-------------------------------------------|---------------------------------------------------|
| Fix last commit message                   | `git commit --amend -m "new message"`             |
| Fix an older commit message               | `git rebase -i HEAD~N` → `reword`                 |
| Add forgotten file to last commit         | `git add file && git commit --amend --no-edit`    |
| Remove file from last commit              | `git rm --cached file && git commit --amend --no-edit` |
| Undo last commit, keep changes            | `git reset --soft HEAD~1`                         |
| Undo a pushed commit on `main`            | `git revert <hash>`                               |
| Squash commits                            | `git rebase -i HEAD~N` → `squash`                 |
| Push rewritten history (own branch only)  | `git push --force-with-lease`                     |
| Cancel a rebase in progress               | `git rebase --abort`                              |
| Recover a "lost" commit                   | `git reflog` → `git reset --hard <hash>`          |
| Latest version tag                        | `git describe --tags --abbrev=0`                  |
| Write a multi-line commit message         | `git commit` (editor) or `git commit -m "..." -m "..."` |
| Use VS Code as git's editor               | `git config --global core.editor "code --wait"`   |
| See full message of last commit           | `git log -1`                                      |
