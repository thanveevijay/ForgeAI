"""Thin wrapper for the free Open-Meteo weather API (no authentication required).

Provides a single ``query`` method that returns the JSON payload from the API.
"""

import json
import urllib.parse
import urllib.request
from typing import Any, Dict, Sequence


class Weather:
    """Query current / forecast weather data from Open-Meteo.

    Parameters are simple (latitude, longitude, optional list of hourly variables).
    The API is public and does not require an API key.
    """

    BASE_URL = "https://api.open-meteo.com/v1/forecast"

    @staticmethod
    def query(
        latitude: float,
        longitude: float,
        hourly: Sequence[str] = ("temperature_2m",),
        timezone: str = "UTC",
    ) -> Dict[str, Any]:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": ",".join(hourly),
            "timezone": timezone,
        }
        url = f"{Weather.BASE_URL}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(url) as resp:
            return json.load(resp)
