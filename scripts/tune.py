"""Tune the line-mapping settings on a dataset and save every result as CSV.

    uv run python scripts/tune.py methods data/raw/eclipseTest
    uv run python scripts/tune.py sizes data/raw/eclipseTest \\
        --content levenshtein --context cosine --content-weight 0.8

methods: every content x context method, CONTENT_WEIGHT 0.5-1.0, THRESHOLD 0.30-0.70.
         -> reports/tuning-methods.csv
sizes:   for one method pair and weight, TOP_K x CONTEXT_WINDOW (x NGRAM_SIZE for
         the ngram context), each with THRESHOLD 0.30-0.70.
         -> reports/tuning-sizes.csv
joins:   step 6 (merged and split lines) with the current config settings:
         JOIN_THRESHOLD 0.40-0.95 x MAX_JOIN_LINES 0 (off), 2-10.
         -> reports/tuning-joins.csv

    uv run python scripts/tune.py joins data/raw/eclipseTest

Passes other than joins use config.JOIN_THRESHOLD and config.MAX_JOIN_LINES.

Scores are the same as compare.py: % correct per test over versions 2 and up,
averaged over tests. Each pair of methods is scored once (LineMapper.score_pairs)
and every weight and threshold (and step 6) is then applied with choose_pairs(),
the same code LineMapper.map() uses, so the numbers match compare.py exactly.

Every row records all settings, the result, the mistakes by kind, the score of
each test, and the dataset and git commit it was run on. "neighbourhood_average"
is the mean of the row and its neighbours (one step away in one swept setting):
prefer settings where it is high, not a lone peak.
"""

import argparse
import csv
import itertools
import subprocess
import sys
from datetime import date
from pathlib import Path

from linemapper import config
from linemapper.config import PROJECT_ROOT
from linemapper.evaluation.dataset import read_xml, version_file
from linemapper.mapping.line_mapper import LineMapper, choose_pairs
from linemapper.mapping.similarity import CONTENT, CONTEXT
from linemapper.preprocessing.read import read_lines

REPORTS_DIR = PROJECT_ROOT / "reports"
CONTENT_WEIGHTS = [round(w / 10, 1) for w in range(5, 11)]  # 0.5 .. 1.0
THRESHOLDS = [round(0.30 + 0.05 * k, 2) for k in range(9)]  # 0.30 .. 0.70
TOP_KS = [5, 10, 15, 25]
CONTEXT_WINDOWS = [2, 4, 6]
NGRAM_SIZES = [2, 3]
JOIN_THRESHOLDS = [round(0.40 + 0.05 * k, 2) for k in range(12)]  # 0.40 .. 0.95
MAX_JOIN_LINES = [0, 2, 3, 4, 6, 8, 10]  # 0 turns step 6 off

SETTINGS = [
    "content_method",
    "context_method",
    "content_weight",
    "context_weight",
    "threshold",
    "top_k",
    "context_window",
    "ngram_size",
    "join_threshold",
    "max_join_lines",
]
MISTAKES = [
    "deleted_but_matched",  # answer is -1, we matched it
    "wrong_line",  # we matched it to a different line
    "missed_below_threshold",  # right line was shortlisted but scored too low
    "missed_not_shortlisted",  # right line never reached the scoring step
]


def load_cases(dataset_dir: Path) -> list[tuple]:
    """(test name, old lines, new lines, expected) for every version 2 and up."""
    if not dataset_dir.is_dir():
        sys.exit(f"error: dataset folder not found: {dataset_dir}")

    def lines_of(name: str, version: int) -> list[str]:
        path = version_file(dataset_dir, name, version)  # X_N.java, X_N.py, ...
        if path is None:
            sys.exit(f"error: {name}_{version}.<ext> is missing from {dataset_dir}")
        return read_lines(path)

    cases = []
    for xml_path in sorted(dataset_dir.glob("*.xml")):
        name = xml_path.stem
        old = lines_of(name, 1)
        for version, expected in read_xml(xml_path).items():
            if version != 1:
                cases.append((name, old, lines_of(name, version), expected))
    if not cases:
        sys.exit(f"error: nothing to score in {dataset_dir}")
    return cases


def score_cases(cases, content: str, context: str) -> list:
    """Run steps 0-4 once per case with the current config sizes."""
    scored = []
    for _, old, new, _ in cases:
        result = LineMapper(old, new, content=content, context=context).score_pairs()
        shortlisted = {(i, j) for i, j, _, _ in result.scores}
        scored.append((result, shortlisted))
    return scored


def evaluate(
    cases,
    scored,
    content_weight: float,
    threshold: float,
    join_threshold: float | None = None,
    max_join_lines: int | None = None,
) -> dict:
    """Score one weight + threshold: average, mistakes by kind, % per test."""
    correct: dict[str, int] = {}
    total: dict[str, int] = {}
    mistakes = dict.fromkeys(MISTAKES, 0)
    context_weight = round(1 - content_weight, 10)
    for (name, _, _, expected), (result, shortlisted) in zip(
        cases, scored, strict=True
    ):
        ours = dict(
            choose_pairs(
                result,
                content_weight,
                context_weight,
                threshold,
                join_threshold,
                max_join_lines,
            )
        )
        total[name] = total.get(name, 0) + len(expected)
        correct.setdefault(name, 0)
        for orig, ok in expected.items():
            got = ours.get(orig)
            if got in ok:
                correct[name] += 1
            elif -1 in ok:
                mistakes["deleted_but_matched"] += 1
            elif got != -1:
                mistakes["wrong_line"] += 1
            elif any((orig - 1, n - 1) in shortlisted for n in ok):
                mistakes["missed_below_threshold"] += 1
            else:
                mistakes["missed_not_shortlisted"] += 1
    per_test = {name: 100 * correct[name] / total[name] for name in total}
    return {
        "average": round(sum(per_test.values()) / len(per_test), 2),
        "correct": sum(correct.values()),
        "scored_lines": sum(total.values()),
        **mistakes,
        **{f"test:{name}": round(pct, 1) for name, pct in per_test.items()},
    }


def add_neighbourhood(rows: list[dict], swept: dict[str, list]) -> None:
    """Mean average of each row and the rows one step away in one swept setting."""
    by_settings = {tuple(row[s] for s in swept): row for row in rows}
    names = list(swept)
    for key, row in by_settings.items():
        values = [row["average"]]
        for pos, name in enumerate(names):
            index = swept[name].index(key[pos])
            for step in (-1, 1):
                if 0 <= index + step < len(swept[name]):
                    near = list(key)
                    near[pos] = swept[name][index + step]
                    if tuple(near) in by_settings:
                        values.append(by_settings[tuple(near)]["average"])
        row["neighbourhood_average"] = round(sum(values) / len(values), 2)


def git_commit() -> str:
    """Short commit hash, with -dirty if tracked files have uncommitted changes."""
    git = ["git", "-C", str(PROJECT_ROOT)]
    commit = subprocess.run(
        [*git, "rev-parse", "--short", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    dirty = subprocess.run([*git, "diff", "--quiet", "HEAD"]).returncode != 0
    return commit + ("-dirty" if dirty else "") if commit else "unknown"


def row_for(
    content, context, content_weight, threshold, result, join=(None, None)
) -> dict:
    join_threshold, max_join_lines = join
    return {
        "content_method": content,
        "context_method": context,
        "content_weight": content_weight,
        "context_weight": round(1 - content_weight, 1),
        "threshold": threshold,
        "top_k": config.TOP_K,
        "context_window": config.CONTEXT_WINDOW,
        "ngram_size": config.NGRAM_SIZE,
        "join_threshold": (
            config.JOIN_THRESHOLD if join_threshold is None else join_threshold
        ),
        "max_join_lines": (
            config.MAX_JOIN_LINES if max_join_lines is None else max_join_lines
        ),
        **result,
    }


def tune_methods(cases) -> tuple[list[dict], dict]:
    rows = []
    for content, context in itertools.product(sorted(CONTENT), sorted(CONTEXT)):
        print(f"scoring {content} + {context} ...", file=sys.stderr)
        scored = score_cases(cases, content, context)
        for weight, threshold in itertools.product(CONTENT_WEIGHTS, THRESHOLDS):
            result = evaluate(cases, scored, weight, threshold)
            rows.append(row_for(content, context, weight, threshold, result))
    swept = {
        "content_method": sorted(CONTENT),
        "context_method": sorted(CONTEXT),
        "content_weight": CONTENT_WEIGHTS,
        "threshold": THRESHOLDS,
    }
    # Methods are names, not an ordered scale: only weights and threshold
    # count as neighbours, so compare within one method pair.
    for pair in itertools.product(swept["content_method"], swept["context_method"]):
        add_neighbourhood(
            [r for r in rows if (r["content_method"], r["context_method"]) == pair],
            {"content_weight": CONTENT_WEIGHTS, "threshold": THRESHOLDS},
        )
    return rows, swept


def tune_sizes(cases, content, context, weight) -> tuple[list[dict], dict]:
    ngram_sizes = NGRAM_SIZES if context == "ngram" else [config.NGRAM_SIZE]
    saved = (config.TOP_K, config.CONTEXT_WINDOW, config.NGRAM_SIZE)
    rows = []
    try:
        for top_k, window, ngram in itertools.product(
            TOP_KS, CONTEXT_WINDOWS, ngram_sizes
        ):
            print(
                f"scoring top_k={top_k} window={window} ngram={ngram} ...",
                file=sys.stderr,
            )
            config.TOP_K, config.CONTEXT_WINDOW, config.NGRAM_SIZE = (
                top_k,
                window,
                ngram,
            )
            scored = score_cases(cases, content, context)
            for threshold in THRESHOLDS:
                result = evaluate(cases, scored, weight, threshold)
                rows.append(row_for(content, context, weight, threshold, result))
    finally:
        config.TOP_K, config.CONTEXT_WINDOW, config.NGRAM_SIZE = saved
    swept = {
        "top_k": TOP_KS,
        "context_window": CONTEXT_WINDOWS,
        "ngram_size": ngram_sizes,
        "threshold": THRESHOLDS,
    }
    add_neighbourhood(rows, swept)
    return rows, swept


def tune_joins(cases) -> tuple[list[dict], dict]:
    content, context = config.CONTENT_METHOD, config.CONTEXT_METHOD
    weight, threshold = config.CONTENT_WEIGHT, config.THRESHOLD
    print(f"scoring {content} + {context} ...", file=sys.stderr)
    scored = score_cases(cases, content, context)
    rows = []
    for join_threshold, max_lines in itertools.product(JOIN_THRESHOLDS, MAX_JOIN_LINES):
        result = evaluate(cases, scored, weight, threshold, join_threshold, max_lines)
        join = (join_threshold, max_lines)
        rows.append(row_for(content, context, weight, threshold, result, join))
    swept = {"join_threshold": JOIN_THRESHOLDS, "max_join_lines": MAX_JOIN_LINES}
    add_neighbourhood(rows, swept)
    return rows, swept


def write_csv(rows: list[dict], out: Path, dataset_dir: Path) -> None:
    run_info = {
        "dataset": str(dataset_dir),
        "git_commit": git_commit(),
        "run_date": date.today().isoformat(),
    }
    head = [*SETTINGS, "average", "neighbourhood_average", "correct", "scored_lines"]
    tests = sorted(k for k in rows[0] if k.startswith("test:"))
    columns = [*head, *MISTAKES, *tests, *run_info]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, **run_info})


def print_top(rows: list[dict], key: str, n: int = 10) -> None:
    print(f"\nTop {n} by {key}:")
    print(f"{'average':>8} {'neighb.':>8}  settings")
    for row in sorted(rows, key=lambda r: -r[key])[:n]:
        settings = ", ".join(f"{s}={row[s]}" for s in SETTINGS)
        print(f"{row['average']:8.2f} {row['neighbourhood_average']:8.2f}  {settings}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tune line-mapping settings.")
    sub = parser.add_subparsers(dest="mode", required=True)
    methods = sub.add_parser("methods", help="methods x weights x threshold")
    methods.add_argument("dataset_dir", type=Path)
    methods.add_argument("--out", type=Path, default=REPORTS_DIR / "tuning-methods.csv")
    sizes = sub.add_parser("sizes", help="TOP_K x CONTEXT_WINDOW (x NGRAM_SIZE)")
    sizes.add_argument("dataset_dir", type=Path)
    sizes.add_argument("--content", required=True, choices=sorted(CONTENT))
    sizes.add_argument("--context", required=True, choices=sorted(CONTEXT))
    sizes.add_argument("--content-weight", required=True, type=float)
    sizes.add_argument("--out", type=Path, default=REPORTS_DIR / "tuning-sizes.csv")
    joins = sub.add_parser("joins", help="JOIN_THRESHOLD x MAX_JOIN_LINES (step 6)")
    joins.add_argument("dataset_dir", type=Path)
    joins.add_argument("--out", type=Path, default=REPORTS_DIR / "tuning-joins.csv")
    args = parser.parse_args()

    cases = load_cases(args.dataset_dir)
    if args.mode == "methods":
        rows, _ = tune_methods(cases)
    elif args.mode == "joins":
        rows, _ = tune_joins(cases)
    else:
        rows, _ = tune_sizes(cases, args.content, args.context, args.content_weight)
    write_csv(rows, args.out, args.dataset_dir)
    print_top(rows, "average")
    print_top(rows, "neighbourhood_average")
    print(f"\n{len(rows)} settings saved to {args.out}")


if __name__ == "__main__":
    main()
