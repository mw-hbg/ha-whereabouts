"""Own places (0.9.0): named circles with a validity, only for showing and evaluating.

A place has a name, a centre with radius, "valid from / to" (empty = open, e.g. an
old school or a former home) and optionally persons (empty = everybody). A stay on
the way (``not_home``) inside a place that is valid on that day shows the name of
the place instead of the address; zones always win, because only stays outside
every zone are ``not_home``. Of several places the one whose centre is nearest,
measured in its radius, wins. Nothing is written into the daily files, so places
can be changed afterwards. Only administrators edit them; everybody sees the places
without persons and those of persons whose history they may see.
"""

from __future__ import annotations

import secrets
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .storage import distance_m

STORAGE_KEY = "whereabouts.places"
STORAGE_VERSION = 1
MAX_PLACES = 500
RADIUS_MIN, RADIUS_MAX = 25, 5000  # like the evaluation
NOT_HOME = "not_home"

_DATE = vol.Any("", vol.Match(r"^\d{4}-\d{2}-\d{2}$"))
PLACE_SCHEMA = vol.Schema(
    {
        vol.Optional("id"): vol.Match(r"^[0-9a-f]{12}$"),
        vol.Required("name"): vol.All(str, vol.Strip, vol.Length(min=1, max=60)),
        vol.Required("latitude"): vol.All(vol.Coerce(float), vol.Range(min=-90, max=90)),
        vol.Required("longitude"): vol.All(vol.Coerce(float), vol.Range(min=-180, max=180)),
        vol.Required("radius"): vol.All(vol.Coerce(int), vol.Range(min=RADIUS_MIN, max=RADIUS_MAX)),
        vol.Optional("valid_from", default=""): _DATE,
        vol.Optional("valid_to", default=""): _DATE,
        vol.Optional("persons", default=list): vol.All([vol.Match(r"^person\.[a-z0-9_]{1,100}$")], vol.Length(max=200)),
    }
)


def valid_on(place: dict[str, Any], date: str) -> bool:
    return (not place.get("valid_from") or place["valid_from"] <= date) and (
        not place.get("valid_to") or date <= place["valid_to"]
    )


def place_for(places: list[dict[str, Any]], person: str, date: str, lat: float | None, lon: float | None) -> str:
    """Name of the place a position of ``person`` on ``date`` lies in ("" = none)."""
    if lat is None or lon is None:
        return ""
    best, best_share = "", 2.0
    for place in places:
        if place.get("persons") and person not in place["persons"]:
            continue
        if not valid_on(place, date):
            continue
        share = distance_m(lat, lon, place["latitude"], place["longitude"]) / max(1, place["radius"])
        if share <= 1 and share < best_share:
            best, best_share = place["name"], share
    return best


class Places:
    """The own places, kept in Home Assistant's storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY, private=True)
        self.places: list[dict[str, Any]] = []

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        loaded = []
        for raw in data.get("places") or []:
            try:
                place = PLACE_SCHEMA(raw)
            except vol.Invalid:
                continue  # a broken entry must not stop the integration
            if place.get("id"):
                loaded.append(place)
        self.places = loaded

    async def _save(self) -> None:
        await self._store.async_save({"places": self.places})

    def sorted(self) -> list[dict[str, Any]]:
        return sorted(self.places, key=lambda p: (p["name"].casefold(), p.get("valid_from") or ""))

    def visible(self, allowed: set[str], admin: bool) -> list[dict[str, Any]]:
        """The places a user sees: all for administrators, else those without persons or with a person they may see.

        Persons the user may not see are left out of the place.
        """
        if admin:
            return [dict(p) for p in self.sorted()]
        result = []
        for place in self.sorted():
            persons = place.get("persons") or []
            if persons and not any(p in allowed for p in persons):
                continue
            result.append({**place, "persons": [p for p in persons if p in allowed]})
        return result

    async def async_set(self, values: dict[str, Any]) -> dict[str, Any]:
        """Add a place or change one (``id``); returns it. Raises ValueError."""
        place = PLACE_SCHEMA(values)
        if place["valid_from"] and place["valid_to"] and place["valid_to"] < place["valid_from"]:
            raise ValueError("valid_to before valid_from")
        place["persons"] = sorted(set(place["persons"]))
        if place.get("id"):
            for i, old in enumerate(self.places):
                if old["id"] == place["id"]:
                    self.places[i] = place
                    break
            else:
                raise ValueError("unknown place")
        else:
            if len(self.places) >= MAX_PLACES:
                raise ValueError("too many places")
            place["id"] = secrets.token_hex(6)
            self.places.append(place)
        await self._save()
        return place

    async def async_delete(self, place_id: str) -> bool:
        before = len(self.places)
        self.places = [p for p in self.places if p["id"] != place_id]
        if len(self.places) == before:
            return False
        await self._save()
        return True

    def name_of(self, person: str, date: str, state: str, lat: float | None, lon: float | None) -> str:
        """The place of a stay: only on the way (zones always win)."""
        return place_for(self.places, person, date, lat, lon) if state == NOT_HOME else ""
