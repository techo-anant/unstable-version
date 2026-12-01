"""Write the mapping as XML in the same format as the given dataset."""

import xml.etree.ElementTree as ET
from pathlib import Path


def write_xml(
    pairs: list[tuple[int, int]], path: str | Path, file_name: str, version: int = 2
) -> None:
    """Save (old_line, new_line) pairs as <TEST><VERSION><LOCATION .../>."""
    test = ET.Element("TEST", FILE=file_name)
    ver = ET.SubElement(test, "VERSION", NUMBER=str(version))
    for orig, new in pairs:
        ET.SubElement(ver, "LOCATION", ORIG=str(orig), NEW=str(new))
    ET.indent(test)
    ET.ElementTree(test).write(path, encoding="utf-8", xml_declaration=True)
