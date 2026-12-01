"""Score our output against the dataset: % correct per file, then the average."""

import argparse
from pathlib import Path

from linemapper.cli import run
from linemapper.config import PROCESSED_DATA_DIR
from linemapper.evaluation.dataset import read_xml


def score(expected: dict[int, set[int]], ours: dict[int, set[int]]) -> int:
    """Count the expected lines we mapped to an accepted answer."""
    return sum(1 for orig, ok in expected.items() if ours.get(orig, set()) & ok)


def evaluate(dataset_dir: str | Path, out_dir: str | Path, mapper=None):
    """Return {test name: % correct}, scoring versions 2 and up.

    Version 1 maps a file to itself: it is only checked, not scored.
    """
    dataset_dir = Path(dataset_dir)
    results = {}
    for xml_path in sorted(dataset_dir.glob("*.xml")):
        name = xml_path.stem
        correct = total = 0
        for version, expected in read_xml(xml_path).items():
            out = run(
                dataset_dir / f"{name}_1.java",
                dataset_dir / f"{name}_{version}.java",
                out_dir,
                mapper,
            )
            (ours,) = read_xml(out).values()
            hits = score(expected, ours)
            if version == 1:
                if hits != len(expected):
                    print(f"WARNING: {name} version 1 is not 100% (sanity check)")
                continue
            correct += hits
            total += len(expected)
        if total:
            results[name] = 100 * correct / total
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate line mapping.")
    parser.add_argument("dataset_dir", help="folder with X.xml and X_N.java files")
    parser.add_argument(
        "--out", default=PROCESSED_DATA_DIR, help="where to write our XML output"
    )
    args = parser.parse_args()

    results = evaluate(args.dataset_dir, args.out)
    for name, pct in results.items():
        print(f"{name:35} {pct:6.1f}%")
    if results:
        print(f"{'Average':35} {sum(results.values()) / len(results):6.1f}%")
