"""Own places (0.9.0): named circles with a validity.

A place has a name, a centre with radius, "valid from / to" (empty = open, e.g. an
old school or a former home) and optionally persons (empty = everybody). A stay on
the way (``not_home``) inside a place that is valid on that day gets the name of
the place; zones always win, because only stays outside every zone are
``not_home``. Of several places the one whose centre is nearest, measured in its
radius, wins. Only administrators edit them; everybody sees the places without
persons and those of persons whose history they may see.

0.9.1: the name goes into the data - the live recording stores new points with it,
"Recalculate zones in the data" gives it to stored ones (the address is kept). A
changed place is asked about like a changed zone. Places with ``zone`` were made
automatically from the old position of a zone (zone history, maintenance.py).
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
        # 0.9.1: made from the old position of this zone (entity ID; "" = made by hand)
        vol.Optional("zone", default=""): vol.All(str, vol.Length(max=255)),
    }
)
# what decides whether stored data has to be recalculated
_RELEVANT = ("name", "latitude", "longitude", "radius", "valid_from", "valid_to", "persons")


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


def apply_places(points: list, places: list[dict[str, Any]], person: str) -> int:
    """Points on the way (``not_home``) inside a valid place get its name. Returns how many."""
    changed = 0
    for point in points:
        if point.state != NOT_HOME:
            continue
        name = place_for(places, person, point.date, _float(point.latitude), _float(point.longitude))
        if name:
            point.state = name
            changed += 1
    return changed


def _float(value: Any) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def place_changes(old: list[dict[str, Any]], new: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What changed between two lists of places (by ID): added, changed, renamed, removed."""
    before = {p["id"]: p for p in old}
    after = {p["id"]: p for p in new}
    changes: list[dict[str, Any]] = []
    for pid, place in after.items():
        was = before.get(pid)
        if was is None:
            changes.append({"kind": "added", "place_id": pid, "name": place["name"]})
        elif any(was.get(k) != place.get(k) for k in _RELEVANT):
            only_name = all(was.get(k) == place.get(k) for k in _RELEVANT if k != "name")
            kind = "renamed" if only_name else "changed"
            changes.append({"kind": kind, "place_id": pid, "name": place["name"], "old_name": was["name"]})
    changes += [
        {"kind": "removed", "place_id": pid, "name": p["name"]} for pid, p in before.items() if pid not in after
    ]
    return changes


class Places:
    """The own places, kept in Home Assistant's storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY, private=True)
        self.places: list[dict[str, Any]] = []
        # 0.9.1: the places the stored data was last checked against (None = not known yet)
        self._seen: list[dict[str, Any]] | None = None

    @staticmethod
    def _parse(raw_list: Any) -> list[dict[str, Any]]:
        loaded = []
        for raw in raw_list or []:
            try:
                place = PLACE_SCHEMA(raw)
            except vol.Invalid:
                continue  # a broken entry must not stop the integration
            if place.get("id"):
                loaded.append(place)
        return loaded

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.places = self._parse(data.get("places"))
        # places of 0.9.0 were only shown: their names are not in the data yet - asked about once
        self._seen = self._parse(data.get("seen")) if "seen" in data else []

    async def _save(self) -> None:
        await self._store.async_save({"places": self.places, "seen": self._seen or []})

    def changes(self) -> list[dict[str, Any]]:
        """Places added, changed or removed since the data was last checked against them."""
        return place_changes(self._seen or [], self.places)

    def changed_names(self) -> list[str]:
        """Old and new names of the changed places (for "Recalculate" with only those)."""
        names = set()
        for change in self.changes():
            names.add(change["name"])
            if change.get("old_name"):
                names.add(change["old_name"])
        return sorted(names)

    async def async_ack(self) -> None:
        self._seen = [dict(p) for p in self.places]
        await self._save()

    def names(self) -> set[str]:
        return {p["name"] for p in self.places}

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
                    if "zone" not in values:
                        place["zone"] = old.get("zone", "")  # 0.9.1: stays marked as made from a zone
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

    async def async_add_from_zone(self, values: dict[str, Any]) -> dict[str, Any] | None:
        """A place made from the old position of a zone: counts as already checked (no question)."""
        try:
            place = PLACE_SCHEMA({**values, "radius": max(RADIUS_MIN, min(RADIUS_MAX, int(values["radius"])))})
        except vol.Invalid:
            return None
        if len(self.places) >= MAX_PLACES:
            return None
        place["id"] = secrets.token_hex(6)
        self.places.append(place)
        if self._seen is not None:
            self._seen.append(dict(place))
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
