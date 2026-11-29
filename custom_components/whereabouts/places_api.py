"""WebSocket commands of the own places (0.9.0): change and delete (administrators).

Everybody gets the places they may see with ``whereabouts/info`` (``places``).
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

ERR_NOT_SET_UP = "not_set_up"
ERR_FORBIDDEN = "forbidden"
ERR_INVALID = "invalid"


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_save)
    websocket_api.async_register_command(hass, ws_delete)


def _places(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> Any:
    runtime = hass.data.get(DOMAIN)
    if runtime is None or runtime.places is None:
        connection.send_error(msg["id"], ERR_NOT_SET_UP, "Whereabouts is not set up")
        return None
    if not connection.user or not connection.user.is_admin:
        connection.send_error(msg["id"], ERR_FORBIDDEN, "Only for administrators")
        return None
    return runtime


@websocket_api.websocket_command({vol.Required("type"): "whereabouts/places/save", vol.Required("place"): dict})
@websocket_api.async_response
async def ws_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    runtime = _places(hass, connection, msg)
    if runtime is None:
        return
    try:
        place = await runtime.places.async_set(msg["place"])
    except (vol.Invalid, ValueError) as err:
        connection.send_error(msg["id"], ERR_INVALID, str(err))
        return
    runtime.places_changed(hass)
    connection.send_result(msg["id"], {"place": place, **_open(runtime)})


@websocket_api.websocket_command(
    {vol.Required("type"): "whereabouts/places/delete", vol.Required("place_id"): vol.Match(r"^[0-9a-f]{12}$")}
)
@websocket_api.async_response
async def ws_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    runtime = _places(hass, connection, msg)
    if runtime is None:
        return
    if not await runtime.places.async_delete(msg["place_id"]):
        connection.send_error(msg["id"], ERR_INVALID, "Unknown place")
        return
    runtime.places_changed(hass)
    connection.send_result(msg["id"], _open(runtime))


def _open(runtime) -> dict:
    """0.9.1: what is open about the places afterwards (the page asks whether to recalculate)."""
    return {"place_changes": runtime.places.changes(), "place_names": sorted(runtime.places.names())}
