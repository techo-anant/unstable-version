"""Score our output against the dataset: % correct per file, then the average."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

from linemapper.cli import run
from linemapper.config import PROCESSED_DATA_DIR
from linemapper.evaluation.dataset import read_xml


class DatasetError(Exception):
    """The dataset folder is missing, empty, or has a broken or missing file."""


def score(expected: dict[int, set[int]], ours: dict[int, set[int]]) -> int:
    """Count the expected lines we mapped to an accepted answer."""
    return sum(1 for orig, ok in expected.items() if ours.get(orig, set()) & ok)


def evaluate(dataset_dir: str | Path, out_dir: str | Path, mapper=None):
    """Return {test name: % correct}, scoring versions 2 and up.

    Version 1 maps a file to itself: it is only checked, not scored.
    Raises DatasetError if the folder is missing or empty, an answer XML can't
    be read, or a version's .java file is missing. It stops rather than
    skipping, so a score never silently covers fewer files than expected.
    """
    dataset_dir = Path(dataset_dir)
    if not dataset_dir.is_dir():
        raise DatasetError(
            f"dataset folder not found: {dataset_dir}\n"
            "Did you unzip the dataset? See 'Evaluate on the dataset' in README.md."
        )
    xml_paths = sorted(dataset_dir.glob("*.xml"))
    if not xml_paths:
        raise DatasetError(f"no answer files (*.xml) in {dataset_dir}")

    results = {}
    for xml_path in xml_paths:
        name = xml_path.stem
        try:
            versions = read_xml(xml_path)
        except (ET.ParseError, TypeError, ValueError) as error:
            raise DatasetError(f"{xml_path.name} can't be read: {error}") from None
        correct = total = 0
        for version, expected in versions.items():
            v1 = dataset_dir / f"{name}_1.java"
            v2 = dataset_dir / f"{name}_{version}.java"
            for path in (v1, v2):
                if not path.is_file():
                    raise DatasetError(
                        f"{xml_path.name} version {version} needs {path.name}, "
                        f"which is missing from {dataset_dir}"
                    )
            out = run(v1, v2, out_dir, mapper)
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

    try:
        results = evaluate(args.dataset_dir, args.out)
    except DatasetError as error:
        parser.exit(1, f"error: {error}\n")
    if not results:
        parser.exit(1, "error: nothing to score (no versions 2 and up)\n")
    for name, pct in results.items():
        print(f"{name:35} {pct:6.1f}%")
    if results:
        print(f"{'Average':35} {sum(results.values()) / len(results):6.1f}%")
