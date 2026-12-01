# Team Docs

Guides for working on this project. The short version of all of this is in [CONTRIBUTING.md](../CONTRIBUTING.md).

```
docs/
├── pre-contribution/   ← read these BEFORE your first contribution
└── reference/          ← look things up when you need them
```

## Pre-contribution: read before your first PR

New to the team? Read them in this order:

| # | Guide | What it covers |
|---|-------|----------------|
| 1 | [uv.md](pre-contribution/uv.md) | Installing uv, setting up the project, managing packages, notebooks |
| 2 | [project-structure.md](pre-contribution/project-structure.md) | What goes where: `src/`, `notebooks/`, `tests/`, `data/` |
| 3 | [git-workflow.md](pre-contribution/git-workflow.md) | Branches, commits, pull requests, CI, reviews, merge conflicts |
| 4 | [conventional-commits.md](pre-contribution/conventional-commits.md) | The commit message format and how it's checked |
| 5 | [changelog-rules.md](pre-contribution/changelog-rules.md) | How to write `CHANGELOG.md` entries for your PR |

## Reference: when you need it

| Guide | What it covers |
|-------|----------------|
| [architecture.md](reference/architecture.md) | How the line-mapping tool is built: pipeline, algorithm steps, where each piece lives |
| [knowledge.md](reference/knowledge.md) | Version numbers and releases, fixing commit mistakes (amend, rebase, revert, reflog), multi-line commit messages |

---

Something unclear or out of date? Fix it in a PR (`docs: ...`).
New guide? Put it in `pre-contribution/` if everyone must read it before contributing,
otherwise in `reference/`, and add it to this index.
