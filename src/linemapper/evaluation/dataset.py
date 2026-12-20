"""Read dataset-style XML (the given answers and our own output)."""

import xml.etree.ElementTree as ET
from pathlib import Path

# version number -> old line -> accepted new lines
Mapping = dict[int, dict[int, set[int]]]


def read_xml(path: str | Path) -> Mapping:
    """Read every <VERSION> of a dataset-style XML file.

    A line listed twice keeps both answers (either counts as correct).
    """
    result: Mapping = {}
    for ver in ET.parse(path).getroot().iter("VERSION"):
        lines = result.setdefault(int(ver.get("NUMBER")), {})
        for loc in ver.iter("LOCATION"):
            lines.setdefault(int(loc.get("ORIG")), set()).add(int(loc.get("NEW")))
    return result


def version_file(dataset_dir: str | Path, name: str, version: int) -> Path | None:
    """The file for version `version` of test `name`: name_<version>.<any ext>.

    eclipseTest uses .java and our own dataset uses .py, so the extension isn't
    fixed. Returns None if there is no such file; raises ValueError if there are
    several (e.g. A_2.java and A_2.py), because the answer would be ambiguous.
    """
    found = [
        path
        for path in Path(dataset_dir).glob(f"{name}_{version}.*")
        if path.is_file() and path.suffix != ".xml"
    ]
    if len(found) > 1:
        names = ", ".join(sorted(p.name for p in found))
        raise ValueError(f"more than one file for {name} version {version}: {names}")
    return found[0] if found else None
