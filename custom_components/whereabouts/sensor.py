"""Sensors (0.9.0): values of the recorded persons and of the history.

One device per recorded person ("Whereabouts <name>") with: stay since, last
address (disabled by default: every Home Assistant user sees sensors and the
recorder stores them), distance today and this month, time in every zone today,
time on the way today and places today. One device "Whereabouts" with the size of
the history and the missing addresses (diagnostic).

The values are calculated by ``SensorHub`` from the daily files (``sensors.py``):
after every stored point, after changes of the data, every 5 minutes and after
midnight; the general values hourly and after changes. Switched off in the
settings (Administration → Sensors), all entities and devices are removed.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
    UnitOfInformation,
    UnitOfLength,
    UnitOfTime,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_added_domain,
    async_track_state_removed_domain,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.util import dt as dt_util

from .addresses import count_missing
from .const import CONF_RECORD_PERSONS, DOMAIN, SIGNAL_INFO_CHANGED, SIGNAL_POINT_STORED
from .logger import person_key
from .sensors import NOT_HOME, DistanceCache, PersonValues, history_size, person_values

_LOGGER = logging.getLogger(__name__)

SIGNAL_SENSORS = f"{DOMAIN}_sensors_updated"
PERSON_INTERVAL = timedelta(minutes=5)
GENERAL_INTERVAL = timedelta(hours=1)
CHANGE_DELAY = 5  # seconds: many changes in a row are calculated once
GENERAL_ID = "general"


def zone_states(hass: HomeAssistant) -> dict[str, str]:
    """{zone object id: the state a person has in it} – "home" for zone.home; passive zones are left out."""
    result: dict[str, str] = {}
    for state in hass.states.async_all("zone"):
        if state.attributes.get("passive"):
            continue
        object_id = state.entity_id.split(".", 1)[1]
        result[object_id] = (
            "home" if state.entity_id == "zone.home" else str(state.attributes.get("friendly_name") or "")
        )
    return {k: v for k, v in result.items() if v}


def person_device(hass: HomeAssistant, entity_id: str) -> DeviceInfo:
    state = hass.states.get(entity_id)
    name = str(state.attributes.get("friendly_name") or "") if state else ""
    return DeviceInfo(
        identifiers={(DOMAIN, f"person_{person_key(entity_id)}")},
        name=f"Whereabouts {name or person_key(entity_id)}",
        manufacturer="Whereabouts",
        model="Person",
        entry_type=DeviceEntryType.SERVICE,
    )


def general_device() -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, GENERAL_ID)},
        name="Whereabouts",
        manufacturer="Whereabouts",
        entry_type=DeviceEntryType.SERVICE,
    )


@callback
def async_remove_all(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Sensors switched off: their entities and devices go."""
    registry = er.async_get(hass)
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.domain == "sensor":
            registry.async_remove(item.entity_id)
    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        devices.async_remove_device(device.id)


class SensorHub:
    """Calculates the values and tells the entities."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
        self.hass = hass
        self.entry = entry
        self.add = add
        self.runtime = entry.runtime_data
        self.persons: list[str] = list(self.runtime.options.get(CONF_RECORD_PERSONS) or [])
        self.values: dict[str, PersonValues] = {}
        self.size_mb: float | None = None
        self.missing: int | None = None
        self.zones: dict[str, str] = {}
        self.cache = DistanceCache()
        self._locks: dict[str, asyncio.Lock] = {}
        self._again: set[str] = set()
        self._unsubs: list[CALLBACK_TYPE] = []
        self._later: CALLBACK_TYPE | None = None

    # --- entities -----------------------------------------------------------
    def entities(self) -> list[SensorEntity]:
        found: list[SensorEntity] = [GeneralSensor(self, kind) for kind in ("history_size", "missing_addresses")]
        for person in self.persons:
            found.extend(PersonSensor(self, person, kind) for kind in PERSON_KINDS)
            found.extend(ZoneTimeSensor(self, person, zone) for zone in self.zones)
        return found

    def wanted_ids(self) -> set[str]:
        return {entity.unique_id for entity in self.entities() if entity.unique_id}

    @callback
    def remove_unwanted(self) -> None:
        """Entities of persons no longer recorded or of deleted zones, and their devices."""
        wanted = self.wanted_ids()
        registry = er.async_get(self.hass)
        for item in er.async_entries_for_config_entry(registry, self.entry.entry_id):
            if item.domain == "sensor" and item.unique_id not in wanted:
                registry.async_remove(item.entity_id)
        keep = {(DOMAIN, GENERAL_ID)} | {(DOMAIN, f"person_{person_key(p)}") for p in self.persons}
        devices = dr.async_get(self.hass)
        for device in dr.async_entries_for_config_entry(devices, self.entry.entry_id):
            if not device.identifiers & keep:
                devices.async_remove_device(device.id)

    # --- running --------------------------------------------------------------
    async def async_start(self) -> None:
        self.zones = zone_states(self.hass)
        self.add(self.entities())
        self.remove_unwanted()
        self._unsubs += [
            async_dispatcher_connect(self.hass, SIGNAL_POINT_STORED, self._point_stored),
            async_dispatcher_connect(self.hass, SIGNAL_INFO_CHANGED, self._changed),
            async_track_time_interval(self.hass, self._every, PERSON_INTERVAL),
            async_track_time_interval(self.hass, self._general, GENERAL_INTERVAL),
            async_track_time_change(self.hass, self._every, hour=0, minute=0, second=10),
            async_track_state_added_domain(self.hass, "zone", self._zone_event),
            async_track_state_removed_domain(self.hass, "zone", self._zone_event),
        ]
        self.hass.async_create_task(self._refresh_all(), "whereabouts sensors")

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()
        if self._later:
            self._later()
            self._later = None

    @callback
    def _point_stored(self, entity_id: str) -> None:
        if entity_id in self.persons:
            self.hass.async_create_task(self._refresh(entity_id), "whereabouts sensor")

    @callback
    def _changed(self) -> None:
        """Data or options changed: once, a moment later."""
        if self._later:
            self._later()

        @callback
        def run(_now: datetime) -> None:
            self._later = None
            self.hass.async_create_task(self._refresh_all(), "whereabouts sensors")

        self._later = async_call_later(self.hass, CHANGE_DELAY, run)

    async def _every(self, _now: datetime | None = None) -> None:
        await asyncio.gather(*(self._refresh(p) for p in self.persons))

    async def _general(self, _now: datetime | None = None) -> None:
        storage = self.runtime.storage

        def work() -> tuple[int, int]:
            return history_size(storage.folder), count_missing(storage, storage.list_files())

        try:
            size, missing = await self.hass.async_add_executor_job(work)
        except Exception:  # a value must never break the integration
            _LOGGER.exception("Calculating the general sensor values failed")
            return
        self.size_mb, self.missing = round(size / 1_000_000, 2), missing
        async_dispatcher_send(self.hass, SIGNAL_SENSORS)

    async def _refresh_all(self) -> None:
        self._check_zones()
        await asyncio.gather(self._every(), self._general())

    @callback
    def _zone_event(self, _event: Event) -> None:
        self._check_zones()
        async_dispatcher_send(self.hass, SIGNAL_SENSORS)

    @callback
    def _check_zones(self) -> None:
        """Zones added or deleted: the time sensors follow; a renamed zone keeps its sensor."""
        zones = zone_states(self.hass)
        if zones == self.zones:
            return
        new = [z for z in zones if z not in self.zones]
        self.zones = zones
        if new:
            self.add([ZoneTimeSensor(self, person, zone) for person in self.persons for zone in new])
        self.remove_unwanted()

    async def _refresh(self, entity_id: str) -> None:
        lock = self._locks.setdefault(entity_id, asyncio.Lock())
        if lock.locked():
            self._again.add(entity_id)  # once more after the running calculation
            return
        async with lock:
            while True:
                self._again.discard(entity_id)
                await self._calculate(entity_id)
                if entity_id not in self._again:
                    break
        async_dispatcher_send(self.hass, SIGNAL_SENSORS)

    async def _calculate(self, entity_id: str) -> None:
        person = self.hass.states.get(entity_id)
        state = person.state if person and person.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE) else ""
        now = dt_util.now()
        today = now.strftime("%Y-%m-%d")
        now_key = int(now.timestamp())
        place_of = getattr(self.runtime, "place_name_of", None)
        storage = self.runtime.storage
        key = person_key(entity_id)

        def work() -> PersonValues:
            place = (lambda stay: place_of(entity_id, today, stay)) if place_of else None
            return person_values(storage, self.cache, key, state, today, now_key, place)

        try:
            self.values[entity_id] = await self.hass.async_add_executor_job(work)
        except Exception:  # a value must never break the integration
            _LOGGER.exception("Calculating the sensor values of %s failed", entity_id)


class _Base(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub: SensorHub) -> None:
        self.hub = hub

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_SENSORS, self.async_write_ha_state))


# kind: (device class, unit, state class, enabled by default)
PERSON_KINDS: dict[str, tuple[Any, Any, Any, bool]] = {
    "stay_since": (SensorDeviceClass.TIMESTAMP, None, None, True),
    "last_address": (None, None, None, False),
    "distance_today": (SensorDeviceClass.DISTANCE, UnitOfLength.KILOMETERS, SensorStateClass.TOTAL_INCREASING, True),
    "distance_month": (SensorDeviceClass.DISTANCE, UnitOfLength.KILOMETERS, SensorStateClass.TOTAL_INCREASING, True),
    "time_away_today": (SensorDeviceClass.DURATION, UnitOfTime.MINUTES, SensorStateClass.TOTAL_INCREASING, True),
    "places_today": (None, None, SensorStateClass.MEASUREMENT, True),
}
ICONS = {
    "stay_since": "mdi:clock-start",
    "last_address": "mdi:map-marker-outline",
    "distance_today": "mdi:map-marker-distance",
    "distance_month": "mdi:map-marker-distance",
    "time_away_today": "mdi:walk",
    "places_today": "mdi:map-marker-multiple",
    "time_in_zone": "mdi:map-marker-radius",
    "history_size": "mdi:database",
    "missing_addresses": "mdi:map-marker-question",
}


class PersonSensor(_Base):
    def __init__(self, hub: SensorHub, person: str, kind: str) -> None:
        super().__init__(hub)
        self.person = person
        self.kind = kind
        device_class, unit, state_class, enabled = PERSON_KINDS[kind]
        self._attr_unique_id = f"{person_key(person)}_{kind}"
        self._attr_translation_key = kind
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = state_class
        self._attr_entity_registry_enabled_default = enabled
        self._attr_icon = ICONS[kind]
        if kind.startswith("distance"):
            self._attr_suggested_display_precision = 1
        if kind == "time_away_today":
            self._attr_suggested_display_precision = 0
        self._attr_device_info = person_device(hub.hass, person)

    @property
    def available(self) -> bool:
        return self.person in self.hub.values

    @property
    def native_value(self) -> Any:
        values = self.hub.values.get(self.person)
        if values is None:
            return None
        if self.kind == "stay_since":
            return dt_util.parse_datetime(values.since) if values.since else None
        if self.kind == "last_address":  # 0.9.1: in an own place its name (the address as attribute)
            return (values.place or values.address)[:255] or None
        if self.kind == "distance_today":
            return values.distance_today_km
        if self.kind == "distance_month":
            return values.distance_month_km
        if self.kind == "time_away_today":
            return round(values.time_by_state.get(NOT_HOME, 0) / 60)
        if self.kind == "places_today":
            return values.places_today
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        values = self.hub.values.get(self.person)
        if values and self.kind == "last_address" and values.address_time:
            return {"time": values.address_time, **({"address": values.address} if values.place else {})}
        return None


class ZoneTimeSensor(_Base):
    """Time in one zone today ("Time in Work today")."""

    _attr_translation_key = "time_in_zone"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 0
    _attr_icon = ICONS["time_in_zone"]

    def __init__(self, hub: SensorHub, person: str, zone: str) -> None:
        super().__init__(hub)
        self.person = person
        self.zone = zone
        self._attr_unique_id = f"{person_key(person)}_time_zone_{zone}"
        self._attr_device_info = person_device(hub.hass, person)
        self._attr_icon = "mdi:home" if zone == "home" else ICONS["time_in_zone"]

    @property
    def translation_placeholders(self) -> dict[str, str]:
        state = self.hub.hass.states.get(f"zone.{self.zone}")
        name = str(state.attributes.get("friendly_name") or self.zone) if state else self.zone
        return {"zone": name}

    @property
    def available(self) -> bool:
        return self.person in self.hub.values and self.zone in self.hub.zones

    @property
    def native_value(self) -> int | None:
        values = self.hub.values.get(self.person)
        state = self.hub.zones.get(self.zone)
        if values is None or not state:
            return None
        return round(values.time_by_state.get(state, 0) / 60)


class GeneralSensor(_Base):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, hub: SensorHub, kind: str) -> None:
        super().__init__(hub)
        self.kind = kind
        self._attr_unique_id = kind
        self._attr_translation_key = kind
        self._attr_icon = ICONS[kind]
        self._attr_device_info = general_device()
        if kind == "history_size":
            self._attr_device_class = SensorDeviceClass.DATA_SIZE
            self._attr_native_unit_of_measurement = UnitOfInformation.MEGABYTES
            self._attr_suggested_display_precision = 1

    @property
    def native_value(self) -> float | int | None:
        return self.hub.size_mb if self.kind == "history_size" else self.hub.missing


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    hub = SensorHub(hass, entry, async_add_entities)
    entry.runtime_data.sensors = hub
    await hub.async_start()
    entry.async_on_unload(hub.stop)
