"""CSV lookup utility used by the ForgeAI factory.

Loads a CSV once and allows O(1) look‑ups by a designated key column.
"""

import csv
from pathlib import Path
from typing import Dict, Optional


class CsvLookup:
    """Load a CSV file and provide fast key‑based look‑ups.

    Parameters
    ----------
    csv_path: Path
        Path to the CSV file.
    key_column: str
        Name of the column that acts as the lookup key.
    """

    def __init__(self, csv_path: Path, key_column: str):
        self.csv_path = Path(csv_path).expanduser().resolve()
        self.key_column = key_column
        self._index: Dict[str, Dict[str, str]] = {}
        self._load()

    def _load(self) -> None:
        with self.csv_path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = row.get(self.key_column, "")
                if key:
                    self._index[key] = row

    def lookup(self, key: str) -> Optional[Dict[str, str]]:
        """Return the full row for *key* or ``None`` if not found."""
        return self._index.get(key)
