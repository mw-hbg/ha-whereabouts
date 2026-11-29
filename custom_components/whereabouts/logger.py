"""Writes the location history: listens to the recorded persons."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.util import dt as dt_util

from .const import (
    ADDRESS_SOURCE_OSM,
    ADDRESS_SOURCE_PHONE,
    ADDRESS_SOURCE_PHONE_OSM,
    CONF_ADDRESS_MAX_DISTANCE,
    CONF_ADDRESS_SENSORS,
    CONF_ADDRESS_SOURCE,
    CONF_MAX_GPS_ACCURACY,
    CONF_MIN_INTERVAL,
    CONF_RECORD_PERSONS,
    GEOCODE_WAIT_SECONDS,
    SIGNAL_POINT_STORED,
)
from .geo import find_address_sensor, phone_address, position_for
from .nominatim import Nominatim
from .storage import STATE_NOT_HOME, HistoryStorage, Point, to_float
from .timezones import foreign_zone, format_offset

_LOGGER = logging.getLogger(__name__)


def person_key(entity_id: str) -> str:
    """person.alex -> alex (used in file names)."""
    return entity_id.split(".", 1)[1]


class LocationLogger:
    """Stores a point whenever a recorded person moves.

    - A change of place (other state, e.g. entering a zone) is always stored.
    - Position updates at the same place at most once per ``min_interval``.
    - At 23:59:59 and 00:00:00 every recorded person gets a point, so a day
      is closed properly and the next day never starts empty.
    """

    def __init__(self, hass: HomeAssistant, storage: HistoryStorage, nominatim: Nominatim, options: dict) -> None:
        self.hass = hass
        self.storage = storage
        self.nominatim = nominatim
        self.options = options
        self.persons: list[str] = list(options.get(CONF_RECORD_PERSONS) or [])
        self._last_write: dict[str, float] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self.places = None  # 0.9.1: own places (places.Places), set by the integration

    @callback
    def start(self) -> None:
        if self.persons:
            self._unsubs.append(async_track_state_change_event(self.hass, self.persons, self._state_changed))
            self._unsubs.append(async_track_time_change(self.hass, self._day_end, hour=23, minute=59, second=59))
            self._unsubs.append(async_track_time_change(self.hass, self._day_start, hour=0, minute=0, second=0))

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    # --- triggers ------------------------------------------------------------
    @callback
    def _state_changed(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if new is None or new.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        entity_id = new.entity_id
        now = time.monotonic()
        moved = old is None or old.state != new.state
        if not moved and self._too_inaccurate(new):
            return  # 0.7.5: a poor fix on the way would only draw jumps (a change of place is always kept)
        last = self._last_write.get(entity_id)
        if not moved and last is not None and now - last < self.options[CONF_MIN_INTERVAL]:
            return
        self._last_write[entity_id] = now
        self.hass.async_create_task(self.async_record(new, dt_util.now()), f"whereabouts record {entity_id}")

    def _too_inaccurate(self, state: State) -> bool:
        limit = float(self.options.get(CONF_MAX_GPS_ACCURACY) or 0)
        if limit <= 0:
            return False
        accuracy = to_float(state.attributes.get("gps_accuracy"))
        return accuracy is not None and accuracy > limit

    async def _day_end(self, now: datetime) -> None:
        await self._record_all(now)

    async def _day_start(self, now: datetime) -> None:
        await self._record_all(now)

    async def _record_all(self, now: datetime) -> None:
        for entity_id in self.persons:
            state = self.hass.states.get(entity_id)
            if state and state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE):
                await self.async_record(state, now)

    # --- storing -------------------------------------------------------------
    async def async_record(self, person: State, when: datetime) -> None:
        """Store one point for ``person`` at local time ``when``."""
        entity_id = person.entity_id
        lock = self._locks.setdefault(entity_id, asyncio.Lock())
        async with lock:
            key = person_key(entity_id)
            position = position_for(self.hass, person)
            lat, lon = position if position else (None, None)
            date, clock = when.strftime("%Y-%m-%d"), when.strftime("%H:%M:%S")
            address = ""
            state = person.state
            # 0.9.1: on the way inside an own place valid today: the point gets its name (zones win)
            if self.places is not None and state == STATE_NOT_HOME:
                state = self.places.name_of(entity_id, date, state, lat, lon) or state
            try:
                # the address is still looked up in a place: it stays when the place is removed later
                if lat is not None and await self.hass.async_add_executor_job(
                    self.storage.needs_address, key, date, state, lat, lon, person.state == STATE_NOT_HOME
                ):
                    address = await self._address(entity_id, lat, lon)
            except Exception:  # an address must never prevent storing the point
                _LOGGER.exception("Looking up the address failed")
            zone = ""
            if lat is not None:
                zone = await self.hass.async_add_executor_job(foreign_zone, lat, lon, self.storage.zone_name)
            offset = format_offset(when.utcoffset())
            point = Point(date, clock, state, lat, lon, address, offset=offset, tz=zone)
            try:
                await self.hass.async_add_executor_job(self.storage.add_point, key, point)
            except (OSError, ValueError):
                _LOGGER.exception("Could not store the position of %s", entity_id)
                return
        async_dispatcher_send(self.hass, SIGNAL_POINT_STORED, entity_id)  # 0.9.0: the sensors follow

    async def _address(self, entity_id: str, lat: float, lon: float) -> str:
        source = self.options[CONF_ADDRESS_SOURCE]
        max_distance = float(self.options[CONF_ADDRESS_MAX_DISTANCE])
        if source in (ADDRESS_SOURCE_PHONE, ADDRESS_SOURCE_PHONE_OSM):
            sensor = (self.options.get(CONF_ADDRESS_SENSORS) or {}).get(entity_id) or find_address_sensor(
                self.hass, self.hass.states.get(entity_id)
            )
            if sensor:
                # The phone's geocoding often arrives a moment after the position.
                for attempt in range(GEOCODE_WAIT_SECONDS + 1):
                    address = phone_address(self.hass, sensor, lat, lon, max_distance)
                    if address or attempt == GEOCODE_WAIT_SECONDS:
                        break
                    await asyncio.sleep(1)
                if address:
                    return address
        if source in (ADDRESS_SOURCE_OSM, ADDRESS_SOURCE_PHONE_OSM):
            return await self.nominatim.reverse(lat, lon)
        return ""
