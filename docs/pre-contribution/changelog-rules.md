# Team Changelog Rules

Shared rules for keeping `CHANGELOG.md` consistent for the whole team.
Based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## 1. Purpose

- The changelog is for **people** (teammates, instructors, users), not a dump of git commits.
- Each entry says **what changed and why it matters**, not how it was coded.

## 2. File and format

- One file: `CHANGELOG.md` at the repo root.
- Markdown, **newest version at the top**.
- Dates always in **ISO format: `YYYY-MM-DD`** (avoids 02/11 vs 11/02 confusion).

## 3. Always keep an `[Unreleased]` section

- Everyone adds their changes under `## [Unreleased]` at the top.
- On release, rename it to `## [1.2.0] - 2026-11-02` and create a new empty `[Unreleased]` above it.

## 4. Use only these six categories, in this order

| Category     | Use for                            |
|--------------|------------------------------------|
| `Added`      | New features                       |
| `Changed`    | Changes to existing behavior       |
| `Deprecated` | Features that will be removed soon |
| `Removed`    | Features that were removed         |
| `Fixed`      | Bug fixes                          |
| `Security`   | Vulnerability fixes                |

Don't invent new headings ("Updates", "Misc"). Omit empty categories.

## 5. How to write an entry

- Start with a **past-tense verb or plain description**, one line if possible: `Added password reset via email.`
- Write from the user's or teammate's point of view: "Login now works with uppercase emails", not "Fixed regex in `validateEmail()`".
- End with a **reference and author**: `(#42, @github-handle)`.
- **One change per bullet.** If it has "and", split it.
- Skip noise: typo fixes, formatting, internal refactors with no behavior change, test-only changes.

## 6. Versioning (SemVer: `MAJOR.MINOR.PATCH`)

- **MAJOR** (`2.0.0`): breaking change; teammates' code or users must adapt.
- **MINOR** (`1.3.0`): new feature, backward compatible.
- **PATCH** (`1.2.4`): bug fix only.
- Start at `0.1.0` during development; go to `1.0.0` at the final submission.
  Before `1.0.0`, breaking changes bump MINOR. See the milestone plan in [knowledge.md](../reference/knowledge.md).

## 7. Breaking changes

- Prefix with `**BREAKING:**` and say what others must do:
  `**BREAKING:** Renamed /api/user to /api/users. Update all client calls.`
- Also tell the team directly. The changelog doesn't replace communication.

## 8. Team workflow

- **Every PR that changes behavior must update `[Unreleased]`.** Reviewers reject PRs missing it.
- Add your entry at the **bottom** of the right category to reduce merge conflicts.
- A rotating **release owner** cuts the version, cleans up wording, and tags it in git (`git tag v1.2.0`).
- Never edit entries of an already released version (except typos).

## 9. Version links at the bottom (optional)

```markdown
[Unreleased]: https://github.com/techo-anant/unstable-version/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/techo-anant/unstable-version/compare/v1.0.0...v1.1.0
```

## Example

```markdown
# Changelog

## [Unreleased]
### Added
- JSON output for line mappings. (#51, @MarkeKy)

## [0.2.0] - 2026-11-02
### Added
- Line mapping between two versions of a file. (#34, @techo-anant)
- Evaluation script for the line-tracking dataset. (#38, @dignesh1207)

### Changed
- **BREAKING:** `map_lines()` now returns a dict instead of a list; update all callers. (#40, @techo-anant)

### Fixed
- Blank lines are no longer matched to unrelated lines. (#41, @dignesh1207)

## [0.1.0] - 2026-10-20
### Added
- Initial project setup.
```
