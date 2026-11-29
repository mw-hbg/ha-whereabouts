"""Sensors (0.9.0): values from the daily files, entities, switching off."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.whereabouts.const import DOMAIN
from custom_components.whereabouts.sensors import (
    DistanceCache,
    count_places,
    day_distance_m,
    durations,
    person_values,
    time_by_state,
)
from custom_components.whereabouts.storage import HistoryStorage, Point, Stay

from .conftest import HOME, setup_integration

DAY = "2026-11-20"


def _stay(start: str, state: str, lat: float, lon: float, key: int, address: str = "") -> Stay:
    return Stay(start, start, state, lat, lon, address, start_key=key, end_key=key)


def test_durations_reach_the_next_stay_and_now():
    stays = [_stay("08:00:00", "home", *HOME, 0), _stay("09:00:00", "not_home", 52.6, 13.5, 3600)]
    assert durations(stays, 5400) == [3600, 1800]
    assert durations(stays, None) == [3600, 0]
    assert time_by_state(stays, 7200) == {"home": 3600, "not_home": 3600}


def test_distance_ignores_jitter():
    a = _stay("08:00:00", "home", 52.5, 13.4, 0)
    b = _stay("08:30:00", "not_home", 52.5003, 13.4, 1800)  # about 33 m: jitter
    c = _stay("09:00:00", "not_home", 52.51, 13.4, 3600)  # about 1.1 km
    assert day_distance_m([a, b]) == 0
    assert 1050 < day_distance_m([a, b, c]) < 1150


def test_places_count_long_stays_once():
    stays = [
        _stay("08:00:00", "home", *HOME, 0),
        _stay("09:00:00", "not_home", 52.60, 13.50, 3600),  # 5 min: passing through
        _stay("09:05:00", "Work", 48.7, 9.0, 3900),
        _stay("12:00:00", "not_home", 52.70, 13.60, 14400),  # 1 h
        _stay("13:00:00", "not_home", 52.70001, 13.60001, 18000),  # same place
        _stay("14:00:00", "home", *HOME, 21600),
    ]
    assert count_places(stays, 25200, 50) == 3
    # an own place names the stay on the way
    assert count_places(stays, 25200, 50, lambda s: "Gym" if s.latitude > 52.65 else "") == 3


def test_person_values_from_files(tmp_path):
    storage = HistoryStorage(str(tmp_path), 50)
    for point in (
        Point("2026-11-19", "10:00:00", "not_home", 52.6, 13.5, "Old Street 1", offset="+01:00"),
        Point("2026-11-19", "11:00:00", "not_home", 52.7, 13.5, "", offset="+01:00"),
        Point(DAY, "00:00:00", "home", *HOME, offset="+01:00"),
        Point(DAY, "08:00:00", "not_home", 52.6, 13.5, "Main Street 1", offset="+01:00"),
        Point(DAY, "09:00:00", "Work", 48.7, 9.0, offset="+01:00"),
    ):
        storage.add_point("alex", point)
    now = int(dt_util.parse_datetime(f"{DAY}T10:00:00+01:00").timestamp())
    values = person_values(storage, DistanceCache(), "alex", "Work", DAY, now)
    assert values.address == "Main Street 1"
    assert values.address_time == f"{DAY}T08:00:00+01:00"
    assert values.time_by_state == {"home": 8 * 3600, "not_home": 3600, "Work": 3600}
    assert values.places_today == 3
    assert values.distance_today_km > 400  # Berlin -> Stuttgart as the crow flies
    assert values.distance_month_km > values.distance_today_km  # 19th: about 11 km more
    assert values.since == f"{DAY}T09:00:00+01:00"


def _person(hass: HomeAssistant, key: str, state: str, **attrs) -> None:
    hass.states.async_set(f"person.{key}", state, {"friendly_name": key.title(), **attrs})


def _unique(hass: HomeAssistant) -> dict[str, str]:
    registry = er.async_get(hass)
    return {e.unique_id: e.entity_id for e in registry.entities.values() if e.platform == DOMAIN}


async def test_entities_values_and_switching_off(hass: HomeAssistant, zones):
    _person(hass, "alex", "home", latitude=HOME[0], longitude=HOME[1])
    entry = await setup_integration(hass, record_persons=["person.alex"], address_source="off")
    _person(hass, "alex", "not_home", latitude=52.6, longitude=13.5)
    await hass.async_block_till_done()
    _person(hass, "alex", "Work", latitude=48.70, longitude=9.00)  # stored -> the sensors follow
    await hass.async_block_till_done()
    ids = _unique(hass)
    for unique in (
        "alex_stay_since",
        "alex_last_address",
        "alex_distance_today",
        "alex_distance_month",
        "alex_time_away_today",
        "alex_places_today",
        "alex_time_zone_home",
        "alex_time_zone_work",
        "history_size",
        "missing_addresses",
    ):
        assert unique in ids, unique
    # last address is disabled by default (every user sees sensors, the recorder stores them)
    assert er.async_get(hass).async_get(ids["alex_last_address"]).disabled_by is not None
    await entry.runtime_data.sensors._refresh_all()
    await hass.async_block_till_done()
    assert hass.states.get(ids["alex_distance_today"]).state not in ("unknown", "unavailable")
    assert float(hass.states.get(ids["alex_distance_today"]).state) > 400
    assert hass.states.get(ids["alex_stay_since"]).state not in ("unknown", "unavailable")
    assert hass.states.get(ids["missing_addresses"]).state == "1"  # the first point on the way has none
    assert "Work" in hass.states.get(ids["alex_time_zone_work"]).name
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert {d.name for d in devices} == {"Whereabouts", "Whereabouts Alex"}

    # a new zone gets its sensor, a deleted one loses it
    hass.states.async_set("zone.gym", "0", {"friendly_name": "Gym", "latitude": 1.0, "longitude": 1.0, "radius": 50})
    await hass.async_block_till_done()
    assert "alex_time_zone_gym" in _unique(hass)
    hass.states.async_remove("zone.gym")
    await hass.async_block_till_done()
    assert "alex_time_zone_gym" not in _unique(hass)

    # switched off: all entities and devices go
    hass.config_entries.async_update_entry(entry, options={**entry.options, "sensors": False})
    await hass.async_block_till_done()
    assert _unique(hass) == {}
    assert dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id) == []


async def test_person_no_longer_recorded_loses_sensors(hass: HomeAssistant, zones):
    _person(hass, "alex", "home", latitude=HOME[0], longitude=HOME[1])
    _person(hass, "sam", "home", latitude=HOME[0], longitude=HOME[1])
    entry = await setup_integration(hass, record_persons=["person.alex", "person.sam"])
    assert "sam_distance_today" in _unique(hass)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "record_persons": ["person.alex"]})
    await hass.async_block_till_done()
    ids = _unique(hass)
    assert "sam_distance_today" not in ids and "alex_distance_today" in ids
    names = {d.name for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)}
    assert names == {"Whereabouts", "Whereabouts Alex"}
