"""Values of the sensors (0.9.0), built from the history files.

Per recorded person: since when the current stay lasts, the last address, the
distance today and this month (as the crow flies, like the history card), the time
in every zone today, the time on the way (``not_home``) today and the number of
places today. In general: the size of the history and the missing addresses.

Everything is read from the daily files, so the values survive a restart. Reading
is cheap: today's file per person; the distances of the earlier days of the month
are kept per file and read again only when the file changed.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field

from .storage import HistoryStorage, Stay, distance_m

MIN_HOP_M = 50.0  # like the history card: shorter hops between two stays are GPS jitter
MIN_PLACE_SECONDS = 10 * 60  # a place counts from this long a stay (like the evaluation)
NOT_HOME = "not_home"


def _known(value: object) -> bool:
    return isinstance(value, int | float) and value == value  # not None, not NaN


def day_distance_m(stays: list[Stay]) -> float:
    """Distance between consecutive stays of one day; hops under ``MIN_HOP_M`` do not count."""
    total = 0.0
    last: Stay | None = None
    for stay in stays:
        if not (_known(stay.latitude) and _known(stay.longitude)):
            continue
        if last is not None:
            hop = distance_m(last.latitude, last.longitude, stay.latitude, stay.longitude)
            if hop >= MIN_HOP_M:
                total += hop
        last = stay
    return total


def durations(stays: list[Stay], now_key: int | None) -> list[int]:
    """Seconds of every stay: until the next one begins; the last one until ``now_key`` (today) or its end."""
    result: list[int] = []
    for i, stay in enumerate(stays):
        if i + 1 < len(stays):
            seconds = stays[i + 1].start_key - stay.start_key
        elif now_key is not None:
            seconds = max(now_key, stay.end_key) - stay.start_key
        else:
            seconds = stay.end_key - stay.start_key
        result.append(max(0, int(seconds)))
    return result


def time_by_state(stays: list[Stay], now_key: int | None) -> dict[str, int]:
    """Seconds per state ("home", zone name, ``not_home``) of one day."""
    result: dict[str, int] = {}
    for stay, seconds in zip(stays, durations(stays, now_key), strict=True):
        if stay.state:
            result[stay.state] = result.get(stay.state, 0) + seconds
    return result


def count_places(
    stays: list[Stay],
    now_key: int | None,
    same_place_distance: float,
    place_of: Callable[[Stay], str] | None = None,
) -> int:
    """Different places with at least ``MIN_PLACE_SECONDS`` of stay.

    A place is a zone (the state), an own place (``place_of``) or, on the way, a
    position: positions closer than ``same_place_distance`` are the same place.
    """
    # stays at the same place one after the other count together (e.g. split by a GPS jump)
    totals: list[tuple[str, float | None, float | None, int]] = []
    for stay, seconds in zip(stays, durations(stays, now_key), strict=True):
        if not stay.state:
            continue
        name = place_of(stay) if place_of and stay.state == NOT_HOME else ""
        key = stay.state if stay.state != NOT_HOME else (f"place:{name}" if name else "")
        lat = stay.latitude if _known(stay.latitude) else None
        lon = stay.longitude if _known(stay.longitude) else None
        if not key and (lat is None or lon is None):
            continue
        for i, (k, la, lo, s) in enumerate(totals):
            if key and k == key:
                totals[i] = (k, la, lo, s + seconds)
                break
            if (
                not key
                and not k
                and la is not None
                and lo is not None
                and distance_m(la, lo, lat, lon) < same_place_distance
            ):
                totals[i] = (k, la, lo, s + seconds)
                break
        else:
            totals.append((key, lat, lon, seconds))
    return sum(1 for _, _, _, seconds in totals if seconds >= MIN_PLACE_SECONDS)


def last_address(stays: list[Stay], place_of: Callable[[Stay], str] | None = None) -> tuple[str, Stay | None, str]:
    """The address of the latest stay on the way that has one - and the own place it lay in (0.9.1).

    Only stays away and in own places keep an address (zones never have one).
    """
    for stay in reversed(stays):
        if stay.address and stay.state and stay.state != "home":
            if stay.state != NOT_HOME:
                return stay.address, stay, stay.state
            return stay.address, stay, (place_of(stay) if place_of else "")
    return "", None, ""


@dataclass
class PersonValues:
    """The values of one person (``None`` = not known)."""

    since: str = ""  # ISO time with offset
    address: str = ""
    address_time: str = ""
    place: str = ""  # 0.9.1: the own place of the last address (then the sensor shows its name)
    distance_today_km: float = 0.0
    distance_month_km: float = 0.0
    time_by_state: dict[str, int] = field(default_factory=dict)
    places_today: int = 0
    state: str = ""


class DistanceCache:
    """Distances of whole days, kept per file and its modification time."""

    def __init__(self) -> None:
        self._days: dict[tuple[str, str], tuple[float, float]] = {}

    def day(self, storage: HistoryStorage, person: str, date: str) -> float:
        path = storage.path(person, date)
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            self._days.pop((person, date), None)
            return 0.0
        hit = self._days.get((person, date))
        if hit and hit[0] == mtime:
            return hit[1]
        value = day_distance_m(storage.read_day(person, date))
        self._days[(person, date)] = (mtime, value)
        return value

    def forget_before(self, month: str) -> None:
        """Drop the days of earlier months (``month`` = "YYYY-MM")."""
        for key in [k for k in self._days if k[1][:7] < month]:
            del self._days[key]


def person_values(
    storage: HistoryStorage,
    cache: DistanceCache,
    person: str,
    state: str,
    today: str,
    now_key: int,
    place_of: Callable[[Stay], str] | None = None,
) -> PersonValues:
    """All values of one person (runs in the executor)."""
    values = PersonValues(state=state)
    stays = storage.read_day(person, today)
    values.time_by_state = time_by_state(stays, now_key)
    values.places_today = count_places(stays, now_key, storage.same_place_distance, place_of)
    values.distance_today_km = round(day_distance_m(stays) / 1000, 2)
    month = today[:7]
    cache.forget_before(month)
    total = 0.0
    for date in storage.days(person, month):
        if date < today:
            total += cache.day(storage, person, date)
    values.distance_month_km = round((total + day_distance_m(stays)) / 1000, 2)
    address, stay, place = last_address(stays, place_of)
    if not stay:
        # yesterday and before (a stay at home since days has no address today)
        for date in reversed([d for d in storage.days(person) if d < today][-31:]):
            address, stay, place = last_address(storage.read_day(person, date))
            if stay:
                values.address_time = f"{date}T{stay.start}{stay.offset}"
                break
    elif stay:
        values.address_time = f"{today}T{stay.start}{stay.offset}"
    values.address = address
    values.place = place
    if state:
        values.since = storage.current_stay_since(person, state, today)
    return values


def history_size(folder: str) -> int:
    """Bytes of all daily files."""
    total = 0
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat(follow_symlinks=False).st_size
    except OSError:
        return 0
    return total
