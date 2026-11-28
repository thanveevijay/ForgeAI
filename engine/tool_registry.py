# Tool Registry – simple wrappers for the few utilities the factory may need.
#
# * CsvLookup – read a CSV file and perform a row‑lookup by a designated key column.
# * Calculator – basic arithmetic evaluation (safe `eval` with restricted globals).
# * Weather – thin client for the public Open‑Meteo API (no auth required).
# * DateProvider – returns the current date in ISO‑8601 format.

"""Utility tool registry used by ForgeAI.

The module provides tiny, self‑contained helper classes that the
*agent generator* can import and expose to a generated agent.  They are
intentionally lightweight – no external dependencies beyond the Python
standard library – so they work both inside the sandbox and when the
generated agent is executed on a regular machine.
"""

import csv
import datetime
import json
import math
import operator
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


class CsvLookup:
    """Load a CSV once and allow O(1) look‑ups by a designated key column.

    Parameters
    ----------
    csv_path: Path
        Path to the CSV file.
    key_column: str
        Column name that will be used as the lookup key.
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


class Calculator:
    """Very small safe calculator – supports +‑*/**, parentheses and a few math functions.
    """

    _SAFE_GLOBALS: Dict[str, Any] = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "pow": pow,
        "sqrt": math.sqrt,
        "log": math.log,
        "exp": math.exp,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "pi": math.pi,
        "e": math.e,
    }

    @classmethod
    def evaluate(cls, expr: str) -> float:
        """Evaluate *expr* safely.

        Raises
        ------
        ValueError
            If the expression contains characters that are not allowed.
        """
        # allowed characters: digits, operators, parentheses, whitespace, and names of safe globals
        allowed_chars = "0123456789.+-*/()%^ " + "".join(cls._SAFE_GLOBALS.keys())
        if any(ch not in allowed_chars for ch in expr):
            raise ValueError("Unsafe characters in expression")
        # ``eval`` with an empty ``__builtins__`` dictionary prevents access to built‑ins.
        return eval(expr, {"__builtins__": {}}, cls._SAFE_GLOBALS)  # noqa: S307


class Weather:
    """Thin wrapper for the free Open‑Meteo weather API (no authentication required)."""

    BASE_URL = "https://api.open-meteo.com/v1/forecast"

    @staticmethod
    def query(
        latitude: float,
        longitude: float,
        hourly: Sequence[str] = ("temperature_2m",),
        timezone: str = "UTC",
    ) -> Dict[str, Any]:
        """Return the JSON payload from Open‑Meteo.

        Parameters
        ----------
        latitude, longitude : float
            Geographic coordinates.
        hourly : Sequence[str]
            List of hourly variables to request (default temperature).
        timezone : str
            Time‑zone identifier for the response.
        """
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": ",".join(hourly),
            "timezone": timezone,
        }
        url = f"{Weather.BASE_URL}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(url) as resp:
            return json.load(resp)


class DateProvider:
    """Utility for the current date / datetime in ISO‑8601 format."""

    @staticmethod
    def today() -> str:
        return datetime.date.today().isoformat()

    @staticmethod
    def now() -> str:
        return datetime.datetime.now(datetime.timezone.utc).isoformat()
