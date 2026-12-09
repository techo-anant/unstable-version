"""Score our output against the dataset: % correct per file, then the average."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

from linemapper.cli import run
from linemapper.config import PROCESSED_DATA_DIR
from linemapper.evaluation.dataset import read_xml, version_file


class DatasetError(Exception):
    """The dataset folder is missing, empty, or has a broken or missing file."""


def score(expected: dict[int, set[int]], ours: dict[int, set[int]]) -> int:
    """Count the expected lines we mapped to an accepted answer."""
    return sum(1 for orig, ok in expected.items() if ours.get(orig, set()) & ok)


def _file_for(dataset_dir: Path, xml_path: Path, n: int, version: int) -> Path:
    """X_<n>.<ext> for the test in xml_path, or DatasetError if missing/ambiguous."""
    try:
        path = version_file(dataset_dir, xml_path.stem, n)
    except ValueError as error:
        raise DatasetError(str(error)) from None
    if path is None:
        raise DatasetError(
            f"{xml_path.name} version {version} needs {xml_path.stem}_{n}.<ext> "
            f"(e.g. .java), which is missing from {dataset_dir}"
        )
    return path


def evaluate(dataset_dir: str | Path, out_dir: str | Path, mapper=None):
    """Return {test name: % correct}, scoring versions 2 and up.

    Version 1 maps a file to itself: it is only checked, not scored. Version
    files are X_N with any extension (.java in eclipseTest, .py in dataset/).
    Raises DatasetError if the folder is missing or empty, an answer XML can't
    be read, or a version's file is missing or ambiguous. It stops rather than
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
            v1 = _file_for(dataset_dir, xml_path, 1, version)
            v2 = _file_for(dataset_dir, xml_path, version, version)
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
    parser.add_argument("dataset_dir", help="folder with X.xml and X_N.<ext> files")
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
