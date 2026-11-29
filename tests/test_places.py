"""Own places (0.9.0): validity, choice of the place, storage, rights, the cards' info, reports."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from custom_components.whereabouts.analysis import Run
from custom_components.whereabouts.places import Places, place_for, valid_on
from custom_components.whereabouts.reports import report
from custom_components.whereabouts.sensors import count_places
from custom_components.whereabouts.storage import Stay

from .conftest import setup_integration

SCHOOL = {
    "id": "aaaaaaaaaaaa",
    "name": "Old school",
    "latitude": 48.0,
    "longitude": 9.0,
    "radius": 200,
    "valid_from": "2010-09-01",
    "valid_to": "2019-07-31",
    "persons": ["person.alex"],
}
CAFE = {
    "id": "bbbbbbbbbbbb",
    "name": "Cafe",
    "latitude": 48.0005,
    "longitude": 9.0,
    "radius": 40,
    "valid_from": "",
    "valid_to": "",
    "persons": [],
}


def test_validity_and_persons():
    assert valid_on(SCHOOL, "2015-01-01") and not valid_on(SCHOOL, "2020-01-01") and not valid_on(SCHOOL, "2009-12-31")
    assert valid_on(CAFE, "1999-01-01")
    places = [SCHOOL, CAFE]
    assert place_for(places, "person.alex", "2015-01-01", 48.0, 9.0) == "Old school"
    assert place_for(places, "person.sam", "2015-01-01", 48.0, 9.0) == ""  # not one of the persons
    assert place_for(places, "person.alex", "2020-01-01", 48.0, 9.0) == ""  # no longer valid
    # inside both: the nearer one (measured in its radius) wins
    assert place_for(places, "person.alex", "2015-01-01", 48.0005, 9.0) == "Cafe"
    assert place_for(places, "person.alex", "2015-01-01", None, 9.0) == ""


def test_place_names_count_as_one_place():
    stays = [
        Stay("08:00:00", "08:00:00", "not_home", 48.0, 9.0, start_key=0, end_key=0),
        Stay("08:20:00", "08:20:00", "not_home", 48.0012, 9.0, start_key=1200, end_key=1200),  # 130 m away
        Stay("09:00:00", "09:00:00", "home", 52.0, 13.0, start_key=3600, end_key=3600),
    ]
    assert count_places(stays, 4000, 50) == 2  # two different positions of 20 min each, home only 400 s
    named = count_places(
        stays, 4000, 50, lambda s: place_for([SCHOOL], "person.alex", "2015-01-01", s.latitude, s.longitude)
    )
    assert named == 1  # both in the old school: one place of 40 minutes


async def test_store_and_visibility(hass: HomeAssistant):
    places = Places(hass)
    await places.async_load()
    school = await places.async_set({k: v for k, v in SCHOOL.items() if k != "id"})
    cafe = await places.async_set({k: v for k, v in CAFE.items() if k != "id"})
    assert len(school["id"]) == 12 and school["id"] != cafe["id"]
    again = Places(hass)
    await again.async_load()
    assert [p["name"] for p in again.sorted()] == ["Cafe", "Old school"]
    # a user who may not see Alex sees only the place for everybody
    assert [p["name"] for p in again.visible({"person.sam"}, admin=False)] == ["Cafe"]
    assert [p["name"] for p in again.visible(set(), admin=True)] == ["Cafe", "Old school"]
    changed = await again.async_set({**school, "name": "School"})
    assert changed["id"] == school["id"] and len(again.places) == 2
    plain = {k: v for k, v in CAFE.items() if k != "id"}
    for wrong in (
        {**plain, "name": " "},
        {**plain, "valid_from": "2020-01-01", "valid_to": "2019-01-01"},
        {**plain, "radius": 5},
        {**plain, "id": "cccccccccccc"},  # unknown place
    ):
        try:
            await again.async_set(wrong)
        except Exception:  # noqa: BLE001 - vol.Invalid or ValueError
            continue
        raise AssertionError(f"accepted {wrong}")
    assert await again.async_delete(school["id"]) and not await again.async_delete(school["id"])


async def _call(ws, n: int, **msg):
    await ws.send_json({"id": n, **msg})
    return await ws.receive_json()


async def test_websocket_and_info(hass: HomeAssistant, hass_ws_client, hass_admin_user):
    hass.states.async_set("person.alex", "home", {"friendly_name": "Alex"})
    await setup_integration(hass, record_persons=["person.alex"])
    ws = await hass_ws_client(hass)
    place = {k: v for k, v in SCHOOL.items() if k != "id"}
    saved = await _call(ws, 1, type="whereabouts/places/save", place=place)
    assert saved["success"], saved
    info = await _call(ws, 2, type="whereabouts/info")
    assert [p["name"] for p in info["result"]["places"]] == ["Old school"]
    bad = await _call(ws, 3, type="whereabouts/places/save", place={**place, "latitude": 100})
    assert bad["error"]["code"] == "invalid"
    # the stays on the way get the name of the place in the sensors' places
    runtime = hass.data["whereabouts"]
    stay = Stay("10:00:00", "10:00:00", "not_home", 48.0, 9.0)
    assert runtime.place_name_of("person.alex", "2015-01-01", stay) == "Old school"
    assert runtime.place_name_of("person.alex", "2015-01-01", Stay("10:00:00", "10:00:00", "Work", 48.0, 9.0)) == ""
    deleted = await _call(ws, 4, type="whereabouts/places/delete", place_id=saved["result"]["place"]["id"])
    assert deleted["success"]
    # only administrators change places
    hass_admin_user.groups = []
    denied = await _call(ws, 5, type="whereabouts/places/save", place=place)
    assert denied["error"]["code"] == "forbidden"


def test_report_names_the_place():
    params = {
        "persons": ["person.alex"],
        "from": "2026-01-01",
        "to": "2026-01-31",
        "latitude": 48.0,
        "longitude": 9.0,
        "radius": 200,
        "min_minutes": 10,
        "count_short": False,
        "place": "Old school",
    }
    head = report(Run("x", params), "month", {"person.alex": "Alex"}, "de")["selection"]
    assert head[0] == ("Ort", "Old school")
    assert report(Run("x", {**params, "place": ""}), "month", {}, "en")["selection"][0][0] == "Centre"
