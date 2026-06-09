"""
Shared utilities for tests/apis_pipe unit and integration tests.
"""

import json
import pathlib
import xml.etree.ElementTree as ET

FIXTURE_DIR = pathlib.Path(__file__).parent / "fixtures"

# Required columns that every row from _format_row must have with non-UNAVAILABLE values.
# Matches _REQUIRED_COLUMNS in scripts/utils/schema.py.
REQUIRED_ROW_KEYS = frozenset({"api_name", "genus", "species", "api_internal_id"})


def load_fixture(api_name: str, filename: str):
    """
    Load a fixture file from tests/apis_pipe/fixtures/<api_name>/<filename>.

    Returns None if the file does not exist (fixture not yet generated).

    Deserialization by extension:
      .xml  → xml.etree.ElementTree.Element
      .html → str (raw HTML text)
      .json → dict or list (via json.loads)
      .csv  → str (raw CSV text; caller is responsible for parsing)
    """
    path = FIXTURE_DIR / api_name / filename
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    if filename.endswith(".xml"):
        return ET.fromstring(text)
    if filename.endswith(".html") or filename.endswith(".csv"):
        return text
    return json.loads(text)


def save_fixture(data, api_name: str, filename: str) -> None:
    """
    Write fixture data to tests/apis_pipe/fixtures/<api_name>/<filename>.

    Serialization by type / extension:
      ET.Element → XML text  (written to .xml)
      str        → raw text  (written as-is; use .html or .csv extension)
      other      → indented JSON (written to .json)
    """
    path = FIXTURE_DIR / api_name / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, ET.Element):
        path.write_text(ET.tostring(data, encoding="unicode"), encoding="utf-8")
    elif isinstance(data, str):
        path.write_text(data, encoding="utf-8")
    else:
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
