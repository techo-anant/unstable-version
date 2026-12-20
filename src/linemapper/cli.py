"""Command-line entry point: lm.py <v1> <v2> <out_dir>."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

from linemapper.formatting.xml_writer import write_xml
from linemapper.preprocessing.read import read_lines


def run(v1: str | Path, v2: str | Path, out_dir: str | Path, mapper=None) -> Path:
    """Map v1 to v2, write <out_dir>/<v1>_to_<v2>.xml and return its path.

    `mapper` defaults to LineMapper; tests pass a fake one instead.
    """
    if mapper is None:
        from linemapper.mapping.line_mapper import LineMapper as mapper

    v1, v2, out_dir = Path(v1), Path(v2), Path(out_dir)
    pairs = mapper(read_lines(v1), read_lines(v2)).map()

    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{v1.stem}_to_{v2.stem}.xml"
    write_xml(pairs, out, file_name=v1.name)
    return out


def print_mapping(xml_path: str | Path) -> None:
    """Show the mapping on screen: one row per old line, -1 = no match."""
    print(f"{'Old file line':<16}New file line")
    for loc in ET.parse(xml_path).getroot().iter("LOCATION"):
        print(f"{loc.get('ORIG'):<16}{loc.get('NEW'):>13}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Map lines of v1 to lines of v2.")
    parser.add_argument("v1", help="old version of the file")
    parser.add_argument("v2", help="new version of the file")
    parser.add_argument("out_dir", help="folder to write the XML result into")
    args = parser.parse_args()
    out = run(args.v1, args.v2, args.out_dir)
    print_mapping(out)
    print(f"\nSaved to {out}")
