# Data

Datasets live here **locally** and are **not committed to git** (they are too large).
Everything in this folder is ignored except this README.

## Getting the dataset

The given evaluation dataset is `EvaluationDataset.zip` (shared by the course).
Put it in `data/raw/` and unzip it there, from the project root:

```bash
unzip data/raw/EvaluationDataset.zip -d data/raw -x '__MACOSX/*'
```

This creates `data/raw/eclipseTest/`. Run the evaluation with
`uv run python compare.py data/raw/eclipseTest` (see `docs/reference/architecture.md`).

## Layout

```
data/
├── raw/          # original files, exactly as downloaded. Never edit these.
└── processed/    # cleaned/transformed data produced by our code or notebooks
```

## Rules

- Never commit data files. If `git status` shows one, stop and check `.gitignore`.
- Don't edit files in `raw/`; write any changes to `processed/` with code, so anyone can regenerate them.
- Refer to data with paths relative to the project root, e.g. `data/raw/file.csv`,
  not paths like `/Users/<name>/Downloads/...`.
- If the dataset changes (new version, new source), update this README and tell the team.
