"""Real-time weather using OpenWeatherMap API."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import requests

from config import OPENWEATHER_API_KEY


class WeatherError(RuntimeError):
    """Raised when weather lookup fails."""


@dataclass
class WeatherInfo:
    location: str
    description: str
    temperature_c: float
    feels_like_c: float
    humidity: int
    wind_speed_mps: float


OPENWEATHER_ENDPOINT = "https://api.openweathermap.org/data/2.5/weather"


def _fetch_weather(params: dict) -> dict:
    if not OPENWEATHER_API_KEY:
        raise WeatherError("OPENWEATHER_API_KEY is not set.")

    params = dict(params)
    params["appid"] = OPENWEATHER_API_KEY
    params["units"] = "metric"

    try:
        resp = requests.get(OPENWEATHER_ENDPOINT, params=params, timeout=10)
    except Exception as exc:  # noqa: BLE001
        raise WeatherError(f"OpenWeatherMap request failed: {exc}") from exc

    if resp.status_code != 200:
        raise WeatherError(f"OpenWeatherMap HTTP {resp.status_code}: {resp.text[:200]}")

    return resp.json()


def get_weather_by_city(city: str, country_code: Optional[str] = None) -> WeatherInfo:
    """Return current weather for a city name."""
    if not city:
        raise WeatherError("City name is required.")

    q = city if not country_code else f"{city},{country_code}"
    data = _fetch_weather({"q": q})

    main = data.get("main", {})
    weather = (data.get("weather") or [{}])[0]
    wind = data.get("wind", {})

    return WeatherInfo(
        location=f"{data.get('name', city)}, {data.get('sys', {}).get('country', '')}".strip(", "),
        description=str(weather.get("description", "")).capitalize(),
        temperature_c=float(main.get("temp", 0.0)),
        feels_like_c=float(main.get("feels_like", 0.0)),
        humidity=int(main.get("humidity", 0)),
        wind_speed_mps=float(wind.get("speed", 0.0)),
    )


__all__ = ["WeatherInfo", "WeatherError", "get_weather_by_city"]
