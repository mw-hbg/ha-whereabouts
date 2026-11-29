"""0.9.1: own places in the data and the history of zones (old positions become own places)."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.whereabouts.maintenance import zones_on_days
from custom_components.whereabouts.places import apply_places, place_changes
from custom_components.whereabouts.rules import recalculate_zones
from custom_components.whereabouts.storage import Point, point_row

from .conftest import setup_integration, wait_job

WORK = (48.70, 9.00)
ZONES = [("Work", WORK[0], WORK[1], 150.0)]
CAFE = {
    "id": "cccccccccccc",
    "name": "Cafe",
    "latitude": 48.0,
    "longitude": 8.0,
    "radius": 100,
    "valid_from": "",
    "valid_to": "",
    "persons": [],
    "zone": "",
}
M = 1 / 111_320  # degrees of latitude per metre


def _north(metres: float) -> float:
    return WORK[0] + metres * M


def _person(hass: HomeAssistant, key: str, state: str, **attrs) -> None:
    hass.states.async_set(f"person.{key}", state, {"friendly_name": key.title(), **attrs})


# --- pure functions -------------------------------------------------------------------------------------
def test_recalculate_gives_the_place_name_and_keeps_the_address():
    points = [
        Point("2026-11-20", "08:00:00", "not_home", 48.0, 8.0, "Main Street 1"),  # in the cafe
        Point("2026-11-20", "09:00:00", "Cafe", 47.0, 8.0, "Far away 2"),  # the place moved away
        Point("2026-11-20", "10:00:00", "not_home", WORK[0], WORK[1], "Office Street"),  # into the zone
    ]
    names = {"Cafe"}
    _, stats = recalculate_zones(
        points, ZONES, None, None, lambda lat, lon: "Cafe" if abs(lat - 48.0) < 0.001 else "", names
    )
    assert [p.state for p in points] == ["Cafe", "not_home", "Work"]
    assert [p.address for p in points] == ["Main Street 1", "Far away 2", ""]
    assert stats.changed == 3 and stats.need_address == 0
    # a place state keeps its address in the file; zones never have one
    assert point_row(points[0])[4] == "Main Street 1"
    # "only": a place name counts like a zone (not as a zone that no longer exists)
    again = [Point("2026-11-20", "08:00:00", "Cafe", 47.0, 8.0, "x")]
    _, stats = recalculate_zones(again, ZONES, None, {"Work"}, lambda lat, lon: "", names)
    assert stats.changed == 0 and again[0].state == "Cafe"
    _, stats = recalculate_zones(again, ZONES, None, {"Cafe"}, lambda lat, lon: "", names)
    assert stats.changed == 1 and again[0].state == "not_home"


def test_apply_places_and_changes():
    points = [
        Point("2026-11-20", "08:00:00", "not_home", 48.0, 8.0),
        Point("2026-11-20", "09:00:00", "home", 48.0, 8.0),
    ]
    assert apply_places(points, [CAFE], "person.alex") == 1
    assert [p.state for p in points] == ["Cafe", "home"]
    moved = {**CAFE, "latitude": 48.1}
    renamed = {**CAFE, "name": "Coffee"}
    assert place_changes([], [CAFE]) == [{"kind": "added", "place_id": CAFE["id"], "name": "Cafe"}]
    assert place_changes([CAFE], [moved])[0]["kind"] == "changed"
    assert place_changes([CAFE], [renamed]) == [
        {"kind": "renamed", "place_id": CAFE["id"], "name": "Coffee", "old_name": "Cafe"}
    ]
    assert place_changes([CAFE], [])[0]["kind"] == "removed"
    assert place_changes([CAFE], [dict(CAFE)]) == []


# --- the history of a zone -------------------------------------------------------------------------------
@pytest.mark.usefixtures("zones")
async def test_moved_resized_and_removed_zone(hass: HomeAssistant, hass_ws_client, hass_admin_user):
    _person(hass, "alex", "home")
    await setup_integration(hass)
    runtime = hass.data["whereabouts"]
    watch = runtime.zones
    assert await watch.async_track() == []  # remembered at the start
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "whereabouts/settings"})
    assert (await ws.receive_json())["result"]["admin"]["zone_changes"] == []

    # 1. bigger: 150 -> 300 m on 25 Nov. The old circle is a place until the 24th.
    attrs = dict(hass.states.get("zone.work").attributes)
    hass.states.async_set("zone.work", "0", {**attrs, "radius": 300})
    made = await watch.async_track("2026-11-25")
    assert [(p["name"], p["radius"], p["valid_from"], p["valid_to"], p["zone"]) for p in made] == [
        ("Work", 150, "", "2026-11-24", "zone.work")
    ]
    assert watch.since() == {"Work": "2026-11-25"}
    assert runtime.places.changes() == []  # made from a zone: no question
    assert watch.hints[-1]["kind"] == "moved"
    await ws.send_json({"id": 2, "type": "whereabouts/settings"})
    admin = (await ws.receive_json())["result"]["admin"]
    assert admin["zone_changes"] == []  # the old data is right: nothing to ask
    assert admin["zone_history"][-1]["name"] == "Work"

    # 2. smaller: 300 -> 100 m on 27 Nov. The 300 m circle (from the 25th) is a place until the 26th.
    hass.states.async_set("zone.work", "0", {**attrs, "radius": 100})
    made = await watch.async_track("2026-11-27")
    assert [(p["radius"], p["valid_from"], p["valid_to"]) for p in made] == [(300, "2026-11-25", "2026-11-26")]
    # twice on the same day: the position in between never counted - no place
    hass.states.async_set("zone.work", "0", {**attrs, "radius": 120})
    hass.states.async_set("zone.work", "0", {**attrs, "radius": 100})
    assert await watch.async_track("2026-11-27") == []

    places = [dict(p) for p in runtime.places.places]
    points = {
        # 200 m north: in the ring of the bigger zone
        "2026-11-20": Point("2026-11-20", "08:00:00", "not_home", _north(200), WORK[1]),  # stays away (150 m then)
        "2026-11-26": Point("2026-11-26", "08:00:00", "not_home", _north(200), WORK[1]),  # 300 m then: Work
        # 250 m north
        "2026-11-21": Point("2026-11-21", "08:00:00", "Work", _north(120), WORK[1]),  # stays Work (old circle)
        "2026-11-28": Point("2026-11-28", "08:00:00", "Work", _north(250), WORK[1]),  # 100 m now: away
    }
    for point in points.values():
        runtime.storage.import_points("alex", [point])
    files = [("alex", day) for day in points]
    result = zones_on_days(runtime.storage, files, list(_zones(hass)), {}, None, True, watch.since(), places)
    got = {day: runtime.storage.read_points("alex", day)[0].state for day in points}
    assert got == {"2026-11-20": "not_home", "2026-11-26": "Work", "2026-11-21": "Work", "2026-11-28": "not_home"}
    assert result["changed"] == 2

    # 3. removed on 29 Nov: a place until that day, with the position since the 27th
    hass.states.async_remove("zone.work")
    made = await watch.async_track("2026-11-29")
    assert [(p["radius"], p["valid_from"], p["valid_to"]) for p in made] == [(100, "2026-11-27", "2026-11-29")]
    assert watch.hints[-1]["kind"] == "removed"
    await ws.send_json({"id": 3, "type": "whereabouts/maintenance/zone_history_ack"})
    assert (await ws.receive_json())["success"]
    assert watch.hints == []


def _zones(hass: HomeAssistant):
    from custom_components.whereabouts.geo import zone_snapshot

    return zone_snapshot(hass)


@pytest.mark.usefixtures("zones")
async def test_rename_keeps_no_place(hass: HomeAssistant):
    _person(hass, "alex", "home")
    await setup_integration(hass)
    watch = hass.data["whereabouts"].zones
    attrs = dict(hass.states.get("zone.work").attributes)
    hass.states.async_set("zone.work", "0", {**attrs, "friendly_name": "Office"})
    assert await watch.async_track("2026-11-25") == []
    assert watch.since() == {}


# --- recording and the question about places --------------------------------------------------------------
@pytest.mark.usefixtures("zones")
async def test_recording_stores_the_place_and_the_question(hass: HomeAssistant, hass_ws_client, hass_admin_user):
    _person(hass, "alex", "home")
    entry = await setup_integration(hass, record_persons=["person.alex"], address_source="osm")
    runtime = entry.runtime_data
    runtime.logger.stop()
    ws = await hass_ws_client(hass)
    cafe = {k: v for k, v in CAFE.items() if k != "id"}
    await ws.send_json({"id": 1, "type": "whereabouts/places/save", "place": cafe})
    result = (await ws.receive_json())["result"]
    assert result["place_changes"][0]["kind"] == "added" and result["place_names"] == ["Cafe"]
    today = dt_util.now().strftime("%Y-%m-%d")
    with patch.object(runtime.logger.nominatim, "reverse", return_value="Main Street 1") as reverse:
        _person(hass, "alex", "not_home", latitude=48.0, longitude=8.0)
        await runtime.logger.async_record(hass.states.get("person.alex"), dt_util.now())
        reverse.assert_called_once()  # the address is still looked up
    stays = await hass.async_add_executor_job(runtime.storage.read_day, "alex", today)
    assert (stays[-1].state, stays[-1].address) == ("Cafe", "Main Street 1")

    # an older day on the way inside the cafe: "Recalculate" with "ack_places" gives it the name
    runtime.storage.import_points("alex", [Point("2026-01-05", "10:00:00", "not_home", 48.0, 8.0, "Main Street 1")])
    await ws.send_json(
        {
            "id": 2,
            "type": "whereabouts/maintenance/zones",
            "persons": ["person.alex"],
            "from": "2026-01-05",
            "to": "2026-01-05",
            "preview": False,
            "ack_places": True,
        }
    )
    assert (await ws.receive_json())["success"]
    assert (await wait_job(hass))["result"]["changed"] == 1
    point = runtime.storage.read_points("alex", "2026-01-05")[0]
    assert (point.state, point.address) == ("Cafe", "Main Street 1")
    assert runtime.places.changes() == []

    # removed: asked about again; "don't ask again"
    await ws.send_json({"id": 3, "type": "whereabouts/places/delete", "place_id": runtime.places.places[0]["id"]})
    assert (await ws.receive_json())["result"]["place_changes"][0]["kind"] == "removed"
    await ws.send_json({"id": 4, "type": "whereabouts/maintenance/place_ack"})
    assert (await ws.receive_json())["success"]
    assert runtime.places.changes() == []


def test_last_address_names_the_place():
    from custom_components.whereabouts.sensors import last_address
    from custom_components.whereabouts.storage import Stay

    stays = [Stay("08:00:00", "08:30:00", "Cafe", 48.0, 8.0, "Main Street 1")]
    address, stay, place = last_address(stays)
    assert (address, place) == ("Main Street 1", "Cafe") and stay is stays[0]
