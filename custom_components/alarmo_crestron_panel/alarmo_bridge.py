"""Alarmo state discovery, sensor/battery mapping, and WebSocket bridge."""

from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import io
import json
import logging
import time
import zipfile
from pathlib import Path
from typing import Any

from aiohttp import WSMsgType, web

from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, Event, HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ALARM_ENTITY,
    CONF_BRIGHTNESS_IDLE,
    CONF_BRIGHTNESS_NIGHT,
    CONF_BRIGHTNESS_URGENT,
    CONF_CHIME_SENSORS,
    CONF_DAYDREAM_END,
    CONF_DAYDREAM_MODE,
    CONF_DAYDREAM_START,
    CONF_DAYDREAM_TIMEOUT,
    CONF_ENTRY_SENSORS,
    CONF_ENTRY_TYPE,
    CONF_EXTRA_SENSORS,
    CONF_HAS_LIGHTBAR,
    CONF_LIGHTBAR_BRIGHTNESS,
    CONF_LIGHTBAR_BYPASS,
    CONF_LIGHTBAR_ENTRY,
    CONF_LIGHTBAR_EXIT,
    CONF_LIGHTBAR_LOW_BAT,
    CONF_LIGHTBAR_TRIGGERED,
    CONF_OVERRIDE_BRIGHTNESS,
    CONF_PANEL_HOST,
    CONF_PANEL_ID,
    CONF_PANEL_MODEL,
    CONF_PANEL_NAME,
    CONF_PANEL_THEME,
    CONF_PANEL_TOKEN,
    CONF_SHOW_PANIC,
    CONF_SMART_HOME_ENTITIES,
    CONF_SOUND_ARM_BLOCKED,
    CONF_SOUND_ARMED_DISARMED,
    CONF_SOUND_CHIME,
    CONF_SOUND_DELAY,
    CONF_SOUND_QUIET_MODES,
    CONF_SOUND_TAP_CLICKS,
    CONF_SSH_ENABLED,
    DAYDREAM_ALL_DAY,
    DAYDREAM_NIGHT_ONLY,
    DAYDREAM_OFF,
    DAYDREAM_SUN,
    DEFAULT_BRIGHTNESS_IDLE,
    DEFAULT_BRIGHTNESS_NIGHT,
    DEFAULT_BRIGHTNESS_URGENT,
    DEFAULT_DAYDREAM_END,
    DEFAULT_DAYDREAM_START,
    DEFAULT_DAYDREAM_TIMEOUT,
    DEFAULT_LIGHTBAR_BRIGHTNESS,
    DEFAULT_LIGHTBAR_BYPASS,
    DEFAULT_LIGHTBAR_ENTRY,
    DEFAULT_LIGHTBAR_EXIT,
    DEFAULT_LIGHTBAR_LOW_BAT,
    DEFAULT_LIGHTBAR_TRIGGERED,
    DEFAULT_SOUND_ARM_BLOCKED,
    DEFAULT_SOUND_ARMED_DISARMED,
    DEFAULT_SOUND_CHIME,
    DEFAULT_SOUND_DELAY,
    DEFAULT_SOUND_TAP_CLICKS,
    DOMAIN,
    ENTRY_TYPE_PANEL,
    BOOTSTRAP_URL_PATH,
    HEALTH_URL_PATH,
    PANEL_URL_PATH,
    WS_URL_PATH,
)

_LOGGER = logging.getLogger(__name__)

ALL_MODES = ["away", "home", "night", "vacation", "custom"]
VALID_DEVICE_CLASSES = {
    "door",
    "window",
    "garage_door",
    "opening",
    "motion",
    "occupancy",
    "presence",
    "glass",
    "vibration",
    "smoke",
    "gas",
    "carbon_monoxide",
    "moisture",
    "tamper",
}
# AlarmControlPanelEntityFeature bitmask values in HA
FEATURE_ARM_HOME = 1
FEATURE_ARM_AWAY = 2
FEATURE_ARM_NIGHT = 4
FEATURE_ARM_CUSTOM_BYPASS = 16
FEATURE_ARM_VACATION = 32


def build_panel_device_info(entry: ConfigEntry) -> DeviceInfo:
    """Build Home Assistant DeviceInfo for a Crestron panel entry."""
    panel_id = entry.data[CONF_PANEL_ID]
    model = entry.data.get(CONF_PANEL_MODEL) or (
        "Crestron Touch Screen"
        if entry.data.get("ssh_enabled", True)
        else "Web / Tablet Panel"
    )
    return DeviceInfo(
        identifiers={(DOMAIN, panel_id)},
        name=f"{entry.data.get(CONF_PANEL_NAME, panel_id)} Panel",
        manufacturer="Crestron",
        model=model,
    )


def _parse_hhmm(value: str, fallback: dt.time) -> dt.time:
    try:
        parts = [int(p) for p in value.split(":")]
        return dt.time(parts[0], parts[1], parts[2] if len(parts) > 2 else 0)
    except Exception:  # noqa: BLE001
        return fallback


def detect_alarmo_entity(hass: HomeAssistant, preferred: str | None = None) -> str:
    """Resolve the active Alarmo alarm_control_panel entity ID.

    If `preferred` exists in hass.states, return it. Otherwise auto-discover
    Alarmo's alarm_control_panel entity (preferring master/alarmo if multiple
    areas exist) so renaming areas in Alarmo does not break the integration.
    """
    if preferred and hass.states.get(preferred) is not None:
        return preferred

    ent_reg = er.async_get(hass)
    alarmo_candidates = sorted(
        entry.entity_id
        for entry in ent_reg.entities.values()
        if entry.domain == "alarm_control_panel"
        and entry.platform == "alarmo"
        and hass.states.get(entry.entity_id) is not None
    )
    if not alarmo_candidates:
        alarmo_candidates = sorted(hass.states.async_entity_ids("alarm_control_panel"))

    if alarmo_candidates:
        for eid in alarmo_candidates:
            if eid in ("alarm_control_panel.alarmo_master", "alarm_control_panel.master", "alarm_control_panel.alarmo") or eid.endswith("_master"):
                return eid
        return alarmo_candidates[0]

    return preferred or "alarm_control_panel.alarmo"


class AlarmoPanelCoordinator:
    """Coordinates Alarmo state, sensor discovery, and connected panels."""

    def __init__(self, hass: HomeAssistant, hub_entry: ConfigEntry) -> None:
        self.hass = hass
        self.hub_entry = hub_entry
        self.panels: dict[str, dict[str, Any]] = {}
        self.websockets: dict[str, set[web.WebSocketResponse]] = {}
        self.ws_ips: dict[web.WebSocketResponse, str] = {}
        self._unsub_listeners: list[Any] = []
        self._unsub_ha_started: Any | None = None
        self._alarmo_storage_sensors: dict[str, dict[str, Any]] = {}
        self._alarmo_storage_areas: dict[str, str] = {}
        self._battery_map: dict[str, str] = {}
        self._tamper_map: dict[str, str] = {}
        self._activity: list[dict[str, Any]] = []
        self._activity_store: Store[list[dict[str, Any]]] = Store(
            hass, 1, f"{DOMAIN}_activity_{hub_entry.entry_id}"
        )
        self._chime_enabled = True
        self._last_alarm_state: str | None = None
        self._last_triggered_by: str | None = None
        self._panel_dialogs: dict[str, str] = {}
        self._panel_ch5: dict[str, bool] = {}
        self._panel_wifi: dict[str, bool | None] = {}
        self._lightbar_tasks: dict[str, asyncio.Task[Any]] = {}
        self._lightbar_patterns: dict[str, str] = {}
        self._delay_end_monotonic: float | None = None
        self._delay_total_sec: int = 0
        self._delay_state: str | None = None
        self.skip_next_reload: set[str] = set()
        self._frontend_version = "dev"

    def _compute_frontend_version(self) -> str:
        index_path = Path(__file__).parent / "frontend" / "index.html"
        if not index_path.exists():
            return "dev"
        try:
            return hashlib.sha1(index_path.read_bytes()).hexdigest()[:12]
        except OSError:
            return "dev"

    @property
    def hub_cfg(self) -> dict[str, Any]:
        return {**self.hub_entry.data, **self.hub_entry.options}

    def _resolve_alarm_entity(self) -> str:
        return detect_alarmo_entity(self.hass, self.hub_cfg.get(CONF_ALARM_ENTITY))

    async def async_start(self) -> None:
        """Load Alarmo metadata and start state/event listeners."""
        self._frontend_version = await self.hass.async_add_executor_job(
            self._compute_frontend_version
        )
        try:
            stored_activity = await self._activity_store.async_load()
            if isinstance(stored_activity, list):
                self._activity = [
                    item for item in stored_activity[:50] if isinstance(item, dict)
                ]
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Could not load stored activity: %s", err)
        await self._async_load_alarmo_storage()
        self._rebuild_device_maps()
        self._register_listeners()

        if self.hass.state != CoreState.running:
            self._unsub_ha_started = self.hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STARTED, self._on_ha_started
            )

    async def _on_ha_started(self, _event: Event) -> None:
        """Re-discover Alarmo sensors once all integrations have finished loading."""
        self._unsub_ha_started = None
        await self._async_load_alarmo_storage()
        self._rebuild_device_maps()
        self._register_listeners()
        await self.async_broadcast_snapshots()

    async def async_stop(self) -> None:
        """Tear down listeners and open WebSockets."""
        if self._unsub_ha_started is not None:
            self._unsub_ha_started()
            self._unsub_ha_started = None
        for unsub in self._unsub_listeners:
            unsub()
        self._unsub_listeners.clear()

        for ws_set in self.websockets.values():
            for ws in list(ws_set):
                await ws.close()
        self.websockets.clear()

        for task in list(self._lightbar_tasks.values()):
            task.cancel()
        self._lightbar_tasks.clear()
        self._lightbar_patterns.clear()

    def register_panel(self, panel_id: str, entry: ConfigEntry, ssh_client: Any) -> None:
        self.panels[panel_id] = {"entry": entry, "ssh": ssh_client}
        self.websockets.setdefault(panel_id, set())
        cfg = {**entry.data, **entry.options}
        if cfg.get(CONF_SSH_ENABLED):
            self.hass.async_create_task(
                self._async_init_panel(panel_id, bool(cfg.get(CONF_HAS_LIGHTBAR)))
            )
        else:
            self.hass.async_create_task(self._async_sync_lightbar(panel_id))

    async def _async_init_panel(self, panel_id: str, init_lightbar: bool) -> None:
        info = self.panels.get(panel_id)
        if not info:
            return
        entry: ConfigEntry = info["entry"]
        ssh = info.get("ssh")
        if ssh:
            wifi_status, model = await ssh.init_panel_session(init_lightbar)
            self._panel_wifi[panel_id] = wifi_status
            if model and entry.data.get(CONF_PANEL_MODEL) != model:
                _LOGGER.info("Detected Crestron panel model %s for %s", model, panel_id)
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={**entry.data, CONF_PANEL_MODEL: model},
                )
            await self.async_broadcast_snapshots()
        await self._async_sync_lightbar(panel_id)

    async def _async_init_lightbar(self, panel_id: str) -> None:
        info = self.panels.get(panel_id)
        if not info:
            return
        ssh = info.get("ssh")
        if ssh:
            await ssh.enable_lightbar_usb()
        await self._async_sync_lightbar(panel_id)

    def unregister_panel(self, panel_id: str) -> None:
        self.panels.pop(panel_id, None)
        ws_set = self.websockets.pop(panel_id, set())
        for ws in list(ws_set):
            self.hass.async_create_task(ws.close())
        self._panel_dialogs.pop(panel_id, None)
        self._lightbar_patterns.pop(panel_id, None)
        task = self._lightbar_tasks.pop(panel_id, None)
        if task:
            task.cancel()

    async def _async_load_alarmo_storage(self) -> None:
        """Load Alarmo sensors from in-memory Alarmo store or .storage/alarmo.storage."""
        # 1. Try live Alarmo integration data in hass.data["alarmo"] first
        alarmo_data = self.hass.data.get("alarmo")
        if isinstance(alarmo_data, dict):
            coord = alarmo_data.get("coordinator")
            store = getattr(coord, "store", None) if coord else None
            if store and hasattr(store, "async_get_areas"):
                try:
                    live_areas = store.async_get_areas()
                    if isinstance(live_areas, dict):
                        self._alarmo_storage_areas = {
                            str(aid): str(meta.get("name") or aid)
                            for aid, meta in live_areas.items()
                            if isinstance(meta, dict)
                        }
                except Exception as err:  # noqa: BLE001
                    _LOGGER.debug("Could not read live Alarmo areas: %s", err)

            if store and hasattr(store, "async_get_sensors"):
                try:
                    live_sensors = store.async_get_sensors()
                    if isinstance(live_sensors, dict) and live_sensors:
                        self._alarmo_storage_sensors = live_sensors
                        return
                except Exception as err:  # noqa: BLE001
                    _LOGGER.debug("Could not read live Alarmo store: %s", err)

        # 2. Fallback: read .storage/alarmo.storage directly (handles both list and dict)
        storage_path = Path(self.hass.config.path(".storage", "alarmo.storage"))
        if not storage_path.exists():
            return

        def _read() -> dict[str, Any]:
            return json.loads(storage_path.read_text(encoding="utf-8"))

        try:
            raw = await self.hass.async_add_executor_job(_read)
            areas_raw = raw.get("data", {}).get("areas", {})
            parsed_areas: dict[str, str] = {}
            if isinstance(areas_raw, dict):
                for aid, val in areas_raw.items():
                    if isinstance(val, dict):
                        parsed_areas[str(aid)] = str(val.get("name") or aid)
            elif isinstance(areas_raw, list):
                for item in areas_raw:
                    if isinstance(item, dict) and item.get("area_id"):
                        parsed_areas[str(item["area_id"])] = str(
                            item.get("name") or item["area_id"]
                        )
            if parsed_areas:
                self._alarmo_storage_areas = parsed_areas

            sensors = raw.get("data", {}).get("sensors", {})
            parsed: dict[str, dict[str, Any]] = {}
            if isinstance(sensors, dict):
                for key, val in sensors.items():
                    if isinstance(val, dict):
                        eid = val.get("entity_id") or key
                        parsed[eid] = val
            elif isinstance(sensors, list):
                for item in sensors:
                    if isinstance(item, dict) and item.get("entity_id"):
                        parsed[item["entity_id"]] = item
            if parsed:
                self._alarmo_storage_sensors = parsed
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Could not read alarmo.storage: %s", err)

    def _rebuild_device_maps(self) -> None:
        """Map each zone binary_sensor to sibling battery and tamper entities."""
        ent_reg = er.async_get(self.hass)
        by_device: dict[str, list[er.RegistryEntry]] = {}
        for entry in ent_reg.entities.values():
            if entry.device_id and not entry.disabled_by:
                by_device.setdefault(entry.device_id, []).append(entry)

        self._battery_map.clear()
        self._tamper_map.clear()

        for entity_id in self._get_zone_entity_ids():
            reg_entry = ent_reg.async_get(entity_id)
            if not reg_entry or not reg_entry.device_id:
                continue
            for sibling in by_device.get(reg_entry.device_id, []):
                dev_class = sibling.device_class or sibling.original_device_class
                if sibling.domain == "sensor" and dev_class == "battery":
                    self._battery_map[entity_id] = sibling.entity_id
                elif sibling.domain == "binary_sensor" and dev_class == "tamper":
                    self._tamper_map[entity_id] = sibling.entity_id

    def _get_zone_entity_ids(self) -> list[str]:
        ids: list[str] = list(self._alarmo_storage_sensors.keys())
        for extra in self.hub_cfg.get(CONF_EXTRA_SENSORS, []):
            if extra not in ids:
                ids.append(extra)

        alarm_state = self.hass.states.get(self._resolve_alarm_entity())
        if alarm_state:
            for attr_key in ("open_sensors", "bypassed_sensors"):
                val = alarm_state.attributes.get(attr_key)
                if isinstance(val, dict):
                    for eid in val:
                        if eid not in ids:
                            ids.append(eid)
                elif isinstance(val, list):
                    for eid in val:
                        if eid not in ids:
                            ids.append(eid)
        return ids

    def _register_listeners(self) -> None:
        for unsub in self._unsub_listeners:
            unsub()
        self._unsub_listeners.clear()

        watched = set(self._get_zone_entity_ids())
        watched.update(self._battery_map.values())
        watched.update(self._tamper_map.values())
        watched.update(self.hub_cfg.get(CONF_SMART_HOME_ENTITIES, []))
        alarm_entity = self._resolve_alarm_entity()
        if alarm_entity:
            watched.add(alarm_entity)
        watched.add("sun.sun")

        if watched:
            self._unsub_listeners.append(
                async_track_state_change_event(
                    self.hass, list(watched), self._on_state_change
                )
            )

        self._unsub_listeners.append(
            self.hass.bus.async_listen("alarmo_failed_to_arm", self._on_alarmo_fault)
        )
        self._unsub_listeners.append(
            self.hass.bus.async_listen(
                er.EVENT_ENTITY_REGISTRY_UPDATED, self._on_entity_registry_updated
            )
        )

    @callback
    def _on_entity_registry_updated(self, event: Event) -> None:
        entity_id = event.data.get("entity_id", "")
        old_entity_id = event.data.get("old_entity_id", "")
        if entity_id.startswith("alarm_control_panel.") or old_entity_id.startswith(
            "alarm_control_panel."
        ):
            self._register_listeners()
            self.hass.async_create_task(self.async_broadcast_snapshots())

    @callback
    def _on_state_change(self, event: Event) -> None:
        entity_id = event.data.get("entity_id", "")
        alarm_entity = self._resolve_alarm_entity()
        if entity_id == alarm_entity:
            new_state = event.data.get("new_state")
            old_state = event.data.get("old_state")
            if new_state:
                self.hass.async_create_task(
                    self._handle_alarm_transition(
                        old_state.state if old_state else None, new_state.state, new_state.attributes
                    )
                )
        self.hass.async_create_task(self.async_broadcast_snapshots())
        for pid in list(self.panels):
            self.hass.async_create_task(self._async_sync_lightbar(pid))

    @callback
    def _on_alarmo_fault(self, event: Event) -> None:
        reason = event.data.get("reason", "open_sensors")
        sensors = event.data.get("sensors", [])
        self._record_activity(
            "warning",
            "Arming Blocked",
            f"Reason: {reason}" + (f" ({', '.join(sensors)})" if sensors else ""),
        )
        self.hass.async_create_task(
            self._broadcast_payload({"type": "arm_fault", "reason": reason, "sensors": sensors})
        )

    async def _handle_alarm_transition(
        self, old_state: str | None, new_state: str, attrs: dict[str, Any]
    ) -> None:
        if old_state == new_state:
            return

        self._last_alarm_state = new_state
        open_sensors = attrs.get("open_sensors")
        if isinstance(open_sensors, dict) and open_sensors:
            first_eid = next(iter(open_sensors))
            st = self.hass.states.get(first_eid)
            self._last_triggered_by = st.name if st else first_eid
        elif new_state == "disarmed":
            self._last_triggered_by = None

        self._record_activity(
            "trigger" if new_state == "triggered" else "arm" if new_state.startswith("armed") else "disarm",
            f"Alarm {new_state.replace('_', ' ').title()}",
            self._last_triggered_by or "State updated",
        )

        # Automatic Crestron brightness & wake triggers
        for panel_id, info in self.panels.items():
            ssh = info.get("ssh")
            if not ssh:
                continue
            entry: ConfigEntry = info["entry"]
            cfg = {**entry.data, **entry.options}
            if not cfg.get("ssh_enabled"):
                continue

            use_override = cfg.get(CONF_OVERRIDE_BRIGHTNESS, False)
            src = cfg if use_override else self.hub_cfg

            if new_state in ("pending", "triggered"):
                target = int(src.get(CONF_BRIGHTNESS_URGENT, DEFAULT_BRIGHTNESS_URGENT))
                await ssh.set_standby(False)
                if target >= 100:
                    await ssh.set_auto_brightness(100, 100)
                else:
                    await ssh.set_brightness(target)
            elif new_state == "armed_night":
                target = int(src.get(CONF_BRIGHTNESS_NIGHT, DEFAULT_BRIGHTNESS_NIGHT))
                await ssh.set_brightness(target)
            else:
                await ssh.set_auto_brightness()

    def _record_activity(self, entry_type: str, title: str, detail: str) -> None:
        self._activity.insert(
            0,
            {
                "id": f"ha-{dt.datetime.now(dt.timezone.utc).timestamp()}",
                "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
                "type": entry_type,
                "title": title,
                "detail": detail,
            },
        )
        self._activity = self._activity[:50]
        self._activity_store.async_delay_save(lambda: self._activity, 2.0)

    def _is_daydream_window_active(self) -> bool:
        mode = self.hub_cfg.get(CONF_DAYDREAM_MODE, DAYDREAM_NIGHT_ONLY)
        if mode == DAYDREAM_OFF:
            return False
        if mode == DAYDREAM_ALL_DAY:
            return True
        if mode == DAYDREAM_SUN:
            sun_state = self.hass.states.get("sun.sun")
            return sun_state is not None and sun_state.state == "below_horizon"
        # night_only
        now_t = dt.datetime.now().time()
        start = _parse_hhmm(self.hub_cfg.get(CONF_DAYDREAM_START, DEFAULT_DAYDREAM_START), dt.time(22, 0))
        end = _parse_hhmm(self.hub_cfg.get(CONF_DAYDREAM_END, DEFAULT_DAYDREAM_END), dt.time(7, 0))
        if start <= end:
            return start <= now_t <= end
        return now_t >= start or now_t <= end

    def _enabled_modes(self, supported_features: int) -> list[str]:
        if not supported_features:
            return ["away", "home", "night"]
        modes: list[str] = []
        if supported_features & FEATURE_ARM_AWAY:
            modes.append("away")
        if supported_features & FEATURE_ARM_HOME:
            modes.append("home")
        if supported_features & FEATURE_ARM_NIGHT:
            modes.append("night")
        if supported_features & FEATURE_ARM_VACATION:
            modes.append("vacation")
        if supported_features & FEATURE_ARM_CUSTOM_BYPASS:
            modes.append("custom")
        return modes or ["away", "home", "night"]

    def build_snapshot(self, panel_id: str) -> dict[str, Any]:
        """Build JSON snapshot matching the Vue AlarmoSnapshot interface."""
        cfg = self.hub_cfg
        alarm_eid = self._resolve_alarm_entity()
        alarm_st = self.hass.states.get(alarm_eid)

        state = alarm_st.state if alarm_st else "disarmed"
        if state == "unavailable":
            state = "disarmed"
        attrs = alarm_st.attributes if alarm_st else {}

        supported_features = int(attrs.get("supported_features", 0))
        open_attr = attrs.get("open_sensors") or {}
        bypassed_attr = attrs.get("bypassed_sensors") or []
        bypassed_set = set(bypassed_attr.keys() if isinstance(bypassed_attr, dict) else bypassed_attr)

        ent_reg = er.async_get(self.hass)
        dev_reg = dr.async_get(self.hass)
        area_reg = ar.async_get(self.hass)

        sensors: list[dict[str, Any]] = []
        for eid in self._get_zone_entity_ids():
            st = self.hass.states.get(eid)
            storage_meta = self._alarmo_storage_sensors.get(eid, {})
            reg_entry = ent_reg.async_get(eid)
            area_name = "Home"
            if reg_entry and reg_entry.area_id:
                area_obj = area_reg.async_get_area(reg_entry.area_id)
                if area_obj:
                    area_name = area_obj.name
            elif reg_entry and reg_entry.device_id:
                dev_obj = dev_reg.async_get(reg_entry.device_id)
                if dev_obj and dev_obj.area_id:
                    area_obj = area_reg.async_get_area(dev_obj.area_id)
                    if area_obj:
                        area_name = area_obj.name

            bat_level: int | None = None
            bat_eid = self._battery_map.get(eid)
            if bat_eid:
                bat_st = self.hass.states.get(bat_eid)
                if bat_st and bat_st.state not in ("unknown", "unavailable"):
                    try:
                        bat_level = int(float(bat_st.state))
                    except ValueError:
                        bat_level = None

            dev_class = (st.attributes.get("device_class") if st else None) or "door"
            tamper = False
            if dev_class == "tamper" and st is not None and st.state == "on":
                tamper = True
            tamper_eid = self._tamper_map.get(eid)
            if tamper_eid:
                t_st = self.hass.states.get(tamper_eid)
                tamper = tamper or (t_st is not None and t_st.state == "on")

            is_open = (st is not None and st.state == "on") or (eid in open_attr)
            unavailable = st is None or st.state in ("unavailable", "unknown")

            raw_modes = storage_meta.get("modes", ALL_MODES)
            mapped_modes = [m.replace("armed_", "") for m in raw_modes]
            alarmo_area_id = storage_meta.get("area")
            alarmo_area = (
                self._alarmo_storage_areas.get(str(alarmo_area_id))
                if alarmo_area_id is not None
                else None
            )

            sensors.append(
                {
                    "entityId": eid,
                    "name": (st.name if st else eid),
                    "area": area_name,
                    "alarmoArea": alarmo_area,
                    "deviceClass": dev_class if dev_class in VALID_DEVICE_CLASSES else "door",
                    "isOpen": is_open,
                    "bypassed": eid in bypassed_set,
                    "modes": mapped_modes,
                    "batteryLevel": bat_level,
                    "tamper": tamper,
                    "unavailable": unavailable,
                    "lastChanged": st.last_changed.isoformat() if st else dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            )

        smart_devices: list[dict[str, Any]] = []
        for eid in cfg.get(CONF_SMART_HOME_ENTITIES, []):
            st = self.hass.states.get(eid)
            if not st:
                continue
            domain = st.domain
            kind = "lock" if domain == "lock" else "cover" if domain == "cover" else "light"
            is_active = st.state in ("locked", "open", "on")
            smart_devices.append(
                {
                    "entityId": eid,
                    "name": st.name,
                    "kind": kind,
                    "isActive": is_active,
                    "subtitle": st.state.capitalize(),
                }
            )

        delay_val = int(attrs.get("delay", 0) or 0)
        if state in ("arming", "pending"):
            if (
                self._delay_state != state
                or self._delay_end_monotonic is None
                or (delay_val > 0 and delay_val != self._delay_total_sec)
            ):
                self._delay_state = state
                self._delay_total_sec = delay_val
                self._delay_end_monotonic = time.monotonic() + delay_val
            remaining_sec = (
                max(0, round(self._delay_end_monotonic - time.monotonic()))
                if self._delay_end_monotonic is not None
                else delay_val
            )
            total_sec = self._delay_total_sec or delay_val
        else:
            self._delay_state = None
            self._delay_total_sec = 0
            self._delay_end_monotonic = None
            remaining_sec = 0
            total_sec = 0

        arm_mode = attrs.get("arm_mode")
        target_mode = arm_mode.replace("armed_", "") if isinstance(arm_mode, str) else None

        panel_entry = self.panels.get(panel_id, {}).get("entry")
        panel_cfg = {**panel_entry.data, **panel_entry.options} if panel_entry else {}
        entry_sensors = panel_cfg.get(CONF_ENTRY_SENSORS, [])
        chime_sensors = panel_cfg.get(CONF_CHIME_SENSORS) or cfg.get(CONF_CHIME_SENSORS, [])
        hub_theme = str(cfg.get(CONF_PANEL_THEME, "dark"))
        panel_theme = str(panel_cfg.get(CONF_PANEL_THEME, "inherit"))
        effective_theme = hub_theme if panel_theme == "inherit" else panel_theme

        code_format = attrs.get("code_format")
        code_arm_req = bool(attrs.get("code_arm_required", False))
        if "code_disarm_required" in attrs:
            code_disarm_req = bool(attrs["code_disarm_required"])
        else:
            code_disarm_req = code_format is not None

        now_local = dt_util.now()
        tz_offset_min = int((now_local.utcoffset() or dt.timedelta()).total_seconds() // 60)

        return {
            "state": state,
            "targetMode": target_mode,
            "enabledModes": self._enabled_modes(supported_features),
            "delaySecondsRemaining": remaining_sec,
            "delayTotalSeconds": total_sec,
            "codeArmRequired": code_arm_req,
            "codeDisarmRequired": code_disarm_req,
            "codeFormat": code_format,
            "chimeEnabled": self._chime_enabled,
            "showPanicButton": bool(cfg.get(CONF_SHOW_PANIC, True)),
            "triggeredBy": self._last_triggered_by,
            "sensors": sensors,
            "smartDevices": smart_devices,
            "activity": self._activity,
            "connected": True,
            "panelConfig": {
                "daydreamActive": self._is_daydream_window_active(),
                "daydreamTimeoutSec": int(cfg.get(CONF_DAYDREAM_TIMEOUT, DEFAULT_DAYDREAM_TIMEOUT)),
                "entrySensors": entry_sensors,
                "theme": effective_theme,
                "wifiConnected": self._panel_wifi.get(panel_id),
                "frontendVersion": self._frontend_version,
                "serverTimeMs": int(now_local.timestamp() * 1000),
                "serverTzOffsetMin": tz_offset_min,
                "lightbarPattern": (
                    self._desired_lightbar_pattern(panel_id, sensors=sensors)
                    if panel_cfg.get(CONF_HAS_LIGHTBAR)
                    else "off"
                ),
                "lightbarBrightness": int(
                    panel_cfg.get(CONF_LIGHTBAR_BRIGHTNESS, DEFAULT_LIGHTBAR_BRIGHTNESS)
                ),
                "sounds": {
                    "delay": str(cfg.get(CONF_SOUND_DELAY, DEFAULT_SOUND_DELAY)),
                    "chime": str(cfg.get(CONF_SOUND_CHIME, DEFAULT_SOUND_CHIME)),
                    "chimeSensors": list(chime_sensors) if isinstance(chime_sensors, list) else [],
                    "tapClicks": bool(cfg.get(CONF_SOUND_TAP_CLICKS, DEFAULT_SOUND_TAP_CLICKS)),
                    "armBlocked": bool(cfg.get(CONF_SOUND_ARM_BLOCKED, DEFAULT_SOUND_ARM_BLOCKED)),
                    "armedDisarmed": bool(cfg.get(CONF_SOUND_ARMED_DISARMED, DEFAULT_SOUND_ARMED_DISARMED)),
                    "quietModes": list(cfg.get(CONF_SOUND_QUIET_MODES, []) or []),
                },
            },
        }

    async def async_broadcast_snapshots(self) -> None:
        for panel_id, ws_set in list(self.websockets.items()):
            if not ws_set:
                continue
            payload = {"type": "snapshot", "data": self.build_snapshot(panel_id)}
            dead: list[web.WebSocketResponse] = []
            for ws in list(ws_set):
                try:
                    await ws.send_json(payload)
                except Exception:  # noqa: BLE001
                    dead.append(ws)
            for ws in dead:
                ws_set.discard(ws)

    async def _broadcast_payload(self, payload: dict[str, Any]) -> None:
        for ws_set in list(self.websockets.values()):
            for ws in list(ws_set):
                try:
                    await ws.send_json(payload)
                except Exception:  # noqa: BLE001
                    ws_set.discard(ws)

    async def async_wake_panel(self, panel_id: str) -> None:
        """Send wake_daydream to a panel's WebSocket(s) and wake standby if SSH is enabled."""
        ws_set = self.websockets.get(panel_id, set())
        dead: list[web.WebSocketResponse] = []
        for ws in list(ws_set):
            try:
                await ws.send_json({"type": "wake_daydream"})
            except Exception:  # noqa: BLE001
                dead.append(ws)
        for ws in dead:
            ws_set.discard(ws)

        info = self.panels.get(panel_id)
        if not info:
            return
        entry: ConfigEntry = info["entry"]
        cfg = {**entry.data, **entry.options}
        ssh = info.get("ssh")
        if ssh and cfg.get(CONF_SSH_ENABLED):
            await ssh.set_standby(False)

    async def handle_ws_command(self, panel_id: str, msg: dict[str, Any]) -> dict[str, Any]:
        """Handle an action command sent from a panel WebSocket."""
        cmd = msg.get("command")
        alarm_eid = self._resolve_alarm_entity()

        if cmd == "arm":
            mode = msg.get("mode", "away")
            code = msg.get("code")
            force = bool(msg.get("forceBypass", False))
            service_data: dict[str, Any] = {
                "entity_id": alarm_eid,
                "mode": mode,
                "force": force,
            }
            if code:
                service_data["code"] = code
            try:
                if self.hass.services.has_service("alarmo", "arm"):
                    await self.hass.services.async_call("alarmo", "arm", service_data, blocking=True)
                else:
                    svc = f"alarm_arm_{mode}"
                    fallback_data: dict[str, Any] = {"entity_id": alarm_eid}
                    if code:
                        fallback_data["code"] = code
                    await self.hass.services.async_call("alarm_control_panel", svc, fallback_data, blocking=True)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Arm command failed for %s: %s", alarm_eid, err)
                return {"ok": False, "message": str(err)}

            await asyncio.sleep(0.15)
            st = self.hass.states.get(alarm_eid)
            if st and st.state == "disarmed":
                open_attr = st.attributes.get("open_sensors")
                if open_attr:
                    await self.async_broadcast_snapshots()
                    return {
                        "ok": False,
                        "reason": "open_sensors",
                        "message": "Open or offline zones detected",
                    }
                if st.attributes.get("code_arm_required"):
                    return {
                        "ok": False,
                        "reason": "invalid_code",
                        "message": "Incorrect PIN code",
                    }
            return {"ok": True}

        if cmd == "disarm":
            code = msg.get("code")
            data: dict[str, Any] = {"entity_id": alarm_eid}
            if code:
                data["code"] = code
            try:
                await self.hass.services.async_call("alarm_control_panel", "alarm_disarm", data, blocking=True)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Disarm command failed for %s: %s", alarm_eid, err)
                return {"ok": False, "message": str(err)}
            await asyncio.sleep(0.15)
            st = self.hass.states.get(alarm_eid)
            if st and st.state != "disarmed":
                return {"ok": False, "reason": "invalid_code", "message": "Incorrect PIN code"}
            return {"ok": True}

        if cmd == "panic":
            try:
                await self.hass.services.async_call(
                    "alarm_control_panel", "alarm_trigger", {"entity_id": alarm_eid}, blocking=True
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Panic command failed for %s: %s", alarm_eid, err)
                return {"ok": False, "message": str(err)}
            return {"ok": True}

        if cmd == "toggle_chime":
            self._chime_enabled = not self._chime_enabled
            await self.async_broadcast_snapshots()
            return {"ok": True}

        if cmd == "toggle_smart_device":
            eid = msg.get("entityId", "")
            st = self.hass.states.get(eid)
            if not st:
                return {"ok": False, "message": "Entity not found"}
            if st.domain == "lock":
                svc = "unlock" if st.state == "locked" else "lock"
                await self.hass.services.async_call("lock", svc, {"entity_id": eid}, blocking=True)
            elif st.domain == "cover":
                svc = "close_cover" if st.state == "open" else "open_cover"
                await self.hass.services.async_call("cover", svc, {"entity_id": eid}, blocking=True)
            elif st.domain in ("scene", "script"):
                await self.hass.services.async_call(st.domain, "turn_on", {"entity_id": eid}, blocking=True)
            else:
                await self.hass.services.async_call("homeassistant", "toggle", {"entity_id": eid}, blocking=True)
            return {"ok": True}

        if cmd == "ui_state":
            dialog = str(msg.get("dialog", "none"))
            self._panel_dialogs[panel_id] = dialog
            await self._async_sync_lightbar(panel_id)
            return {"ok": True}

        return {"ok": False, "message": f"Unknown command: {cmd}"}

    def _has_very_low_battery(self) -> bool:
        for bat_eid in self._battery_map.values():
            bat_st = self.hass.states.get(bat_eid)
            if bat_st and bat_st.state not in ("unknown", "unavailable"):
                try:
                    if int(float(bat_st.state)) < 10:
                        return True
                except ValueError:
                    continue
        return False

    def _desired_lightbar_pattern(
        self, panel_id: str, sensors: list[dict[str, Any]] | None = None
    ) -> str:
        """Compute desired light bar pattern for a panel based on Alarmo & UI state."""
        cfg = self.hub_cfg
        alarm_eid = self._resolve_alarm_entity()
        alarm_st = self.hass.states.get(alarm_eid)
        state = alarm_st.state if alarm_st else "disarmed"

        if state == "triggered":
            return str(cfg.get(CONF_LIGHTBAR_TRIGGERED, DEFAULT_LIGHTBAR_TRIGGERED))
        if state == "pending":
            return str(cfg.get(CONF_LIGHTBAR_ENTRY, DEFAULT_LIGHTBAR_ENTRY))
        if state == "arming":
            return str(cfg.get(CONF_LIGHTBAR_EXIT, DEFAULT_LIGHTBAR_EXIT))
        if self._panel_dialogs.get(panel_id) == "bypass_prompt":
            return str(cfg.get(CONF_LIGHTBAR_BYPASS, DEFAULT_LIGHTBAR_BYPASS))

        if state == "disarmed":
            if sensors is not None:
                has_very_low_bat = any(
                    s.get("batteryLevel") is not None and s["batteryLevel"] < 10
                    for s in sensors
                )
            else:
                has_very_low_bat = self._has_very_low_battery()
            if has_very_low_bat:
                return str(cfg.get(CONF_LIGHTBAR_LOW_BAT, DEFAULT_LIGHTBAR_LOW_BAT))
        return "off"

    async def _async_sync_lightbar(self, panel_id: str) -> None:
        info = self.panels.get(panel_id)
        if not info:
            return
        entry: ConfigEntry = info["entry"]
        cfg = {**entry.data, **entry.options}
        ssh = info.get("ssh")
        if not ssh or not cfg.get(CONF_SSH_ENABLED) or not cfg.get(CONF_HAS_LIGHTBAR):
            return
        if self._panel_ch5.get(panel_id):
            return

        pattern = self._desired_lightbar_pattern(panel_id)
        if self._lightbar_patterns.get(panel_id) == pattern:
            return
        self._lightbar_patterns[panel_id] = pattern

        old_task = self._lightbar_tasks.pop(panel_id, None)
        if old_task:
            old_task.cancel()

        max_bright = int(cfg.get(CONF_LIGHTBAR_BRIGHTNESS, DEFAULT_LIGHTBAR_BRIGHTNESS))
        _LOGGER.info(
            "Syncing lightbar on %s (%s): pattern=%s brightness=%s",
            panel_id,
            ssh.config.host,
            pattern,
            max_bright,
        )
        self._lightbar_tasks[panel_id] = self.hass.async_create_task(
            self._run_lightbar_pattern(ssh, pattern, max_bright)
        )

    async def _run_lightbar_pattern(self, ssh: Any, pattern: str, max_bright: int) -> None:
        """Drive solid light bar colors over SSH (no animated effects due to SSH latency)."""
        try:
            if pattern == "off":
                await ssh.set_lightbar_rgb(0, 0, 0)
                return

            if pattern in ("steady_green", "exit_green"):
                await ssh.set_lightbar_rgb(0, max_bright, 0)
                return

            if pattern in ("steady_amber", "entry_amber", "bypass_prompt_amber"):
                await ssh.set_lightbar_rgb(max_bright, max(1, max_bright // 2), 0)
                return

            if pattern in ("steady_red", "triggered_red", "low_battery_pulse"):
                await ssh.set_lightbar_rgb(max_bright, 0, 0)
                return

            if pattern == "steady_blue":
                await ssh.set_lightbar_rgb(0, 0, max_bright)
                return
        except asyncio.CancelledError:
            raise
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Light bar sync error (%s): %s", pattern, err)

    def update_panel_ip_if_changed(self, panel_id: str, remote_ip: str | None) -> None:
        """Self-heal panel IP address in ConfigEntry when panel connects from a new DHCP IP."""
        if not remote_ip or panel_id not in self.panels:
            return
        entry: ConfigEntry = self.panels[panel_id]["entry"]
        current_host = entry.data.get(CONF_PANEL_HOST, "")
        if remote_ip != current_host:
            _LOGGER.info(
                "Updating Crestron panel %s IP from %s to %s",
                panel_id,
                current_host or "<unset>",
                remote_ip,
            )
            self.skip_next_reload.add(entry.entry_id)
            self.hass.config_entries.async_update_entry(
                entry,
                data={**entry.data, CONF_PANEL_HOST: remote_ip},
            )
            ssh = self.panels[panel_id].get("ssh")
            if ssh:
                ssh.config.host = remote_ip


class AlarmoPanelWsView(HomeAssistantView):
    """WebSocket endpoint for Crestron panels with token auth and self-healing IP."""

    url = WS_URL_PATH
    name = "api:alarmo_crestron_panel:ws"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, request: web.Request) -> web.WebSocketResponse:
        coordinator: AlarmoPanelCoordinator | None = self.hass.data.get(DOMAIN, {}).get(
            "coordinator"
        )
        if not coordinator:
            raise web.HTTPServiceUnavailable(text="Hub coordinator not ready")

        panel_id = request.query.get("panel", "")
        token = request.query.get("token", "")

        panel_info = coordinator.panels.get(panel_id)
        if not panel_info:
            raise web.HTTPUnauthorized(text="Unknown panel")

        entry: ConfigEntry = panel_info["entry"]
        if entry.data.get(CONF_PANEL_TOKEN) != token:
            raise web.HTTPUnauthorized(text="Invalid panel token")

        remote_ip = request.remote or ""
        ws_set = coordinator.websockets.setdefault(panel_id, set())
        existing_ips = {
            coordinator.ws_ips.get(existing_ws)
            for existing_ws in ws_set
            if not existing_ws.closed and coordinator.ws_ips.get(existing_ws)
        }
        conflict_ips = sorted(ip for ip in existing_ips if remote_ip and ip != remote_ip)

        if conflict_ips:
            _LOGGER.warning(
                "Duplicate connection for panel %s from %s; already connected from %s",
                panel_id,
                remote_ip,
                ", ".join(conflict_ips),
            )
        else:
            coordinator.update_panel_ip_if_changed(panel_id, remote_ip)
            cfg = {**entry.data, **entry.options}
            if cfg.get(CONF_SSH_ENABLED) and cfg.get(CONF_HAS_LIGHTBAR):
                coordinator.hass.async_create_task(
                    coordinator._async_init_lightbar(panel_id)
                )

        ws = web.WebSocketResponse(heartbeat=30)
        await ws.prepare(request)

        ws_set.add(ws)
        if remote_ip:
            coordinator.ws_ips[ws] = remote_ip
        coordinator._panel_ch5[panel_id] = request.query.get("ch5") == "1"

        try:
            if conflict_ips:
                await ws.send_json(
                    {
                        "type": "duplicate_panel",
                        "panelId": panel_id,
                        "existingIp": conflict_ips[0],
                        "clientIp": remote_ip,
                    }
                )
            await ws.send_json(
                {"type": "snapshot", "data": coordinator.build_snapshot(panel_id)}
            )
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        payload = json.loads(msg.data)
                    except json.JSONDecodeError:
                        continue
                    req_id = payload.get("id")
                    active_coord = (
                        self.hass.data.get(DOMAIN, {}).get("coordinator") or coordinator
                    )
                    res = await active_coord.handle_ws_command(panel_id, payload)
                    await ws.send_json({"type": "result", "id": req_id, **res})
                elif msg.type == WSMsgType.ERROR:
                    break
        finally:
            ws_set.discard(ws)
            coordinator.ws_ips.pop(ws, None)

        return ws


class AlarmoPanelHealthView(HomeAssistantView):
    """Simple unauthenticated health check endpoint."""

    url = HEALTH_URL_PATH
    name = "api:alarmo_crestron_panel:health"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "domain": DOMAIN})


class AlarmoPanelIndexView(HomeAssistantView):
    """Serve frontend/index.html at /alarmo-panel so bare directory URLs never 404."""

    url = PANEL_URL_PATH
    extra_urls = [f"{PANEL_URL_PATH}/", f"{PANEL_URL_PATH}/index.html"]
    name = "alarmo_crestron_panel:index"
    requires_auth = False

    def __init__(self, index_path: Path) -> None:
        self._index_path = index_path

    async def get(self, request: web.Request) -> web.Response:
        if not self._index_path.exists():
            raise web.HTTPNotFound(text="Frontend bundle not found")
        html = await request.app["hass"].async_add_executor_job(
            self._index_path.read_text, "utf-8"
        )
        return web.Response(
            text=html,
            content_type="text/html",
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
            },
        )


def build_bootstrap_zip(
    base_url: str,
    panel_id: str,
    token: str,
    crcomlib_bytes: bytes | None = None,
) -> bytes:
    """Build a Crestron UserProject .ch5z shell with CrComLib hardware bridge (or redirect fallback)."""
    clean_base = base_url.rstrip("/")
    use_ch5 = crcomlib_bytes is not None
    target_url = f"{clean_base}{PANEL_URL_PATH}?panel={panel_id}&token={token}" + (
        "&ch5=1" if use_ch5 else ""
    )
    health_url = f"{clean_base}{HEALTH_URL_PATH}"

    if use_ch5:
        html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Alarmo Panel</title>
  <style>
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: #14171c;
      color: #9aa3b0;
      font-family: sans-serif;
    }}
    #msg {{
      display: flex;
      align-items: center;
      justify-content: center;
      height: 100vh;
    }}
    #frame {{
      display: none;
      border: none;
      width: 100%;
      height: 100%;
    }}
  </style>
  <script src="./cr-com-lib.js"></script>
</head>
<body>
  <div id="msg">Connecting to Home Assistant...</div>
  <iframe id="frame" allow="autoplay"></iframe>
  <script>
    var target = {json.dumps(target_url)};
    var health = {json.dumps(health_url)};
    var frameEl = document.getElementById("frame");
    var msgEl = document.getElementById("msg");

    window.addEventListener("message", function (evt) {{
      var data = evt && evt.data;
      if (!data || data.type !== "crestron_ch5" || !Array.isArray(data.joins)) return;
      if (typeof CrComLib === "undefined" || !CrComLib.publishEvent) return;
      for (var i = 0; i < data.joins.length; i++) {{
        var item = data.joins[i];
        try {{
          CrComLib.publishEvent(item.kind, String(item.join), item.value);
        }} catch (e) {{}}
      }}
    }});

    function tryConnect() {{
      var xhr = new XMLHttpRequest();
      xhr.open("GET", health, true);
      xhr.timeout = 2500;
      xhr.onload = function () {{
        if (xhr.status >= 200 && xhr.status < 300) {{
          msgEl.style.display = "none";
          frameEl.style.display = "block";
          frameEl.src = target;
        }} else {{
          setTimeout(tryConnect, 2000);
        }}
      }};
      xhr.onerror = xhr.ontimeout = function () {{
        setTimeout(tryConnect, 2000);
      }};
      xhr.send();
    }}
    tryConnect();
  </script>
</body>
</html>
"""
    else:
        html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Alarmo Panel Loader</title>
  <style>
    body {{
      margin: 0;
      background: #14171c;
      color: #9aa3b0;
      font-family: sans-serif;
      display: flex;
      align-items: center;
      justify-content: center;
      height: 100vh;
    }}
  </style>
</head>
<body>
  <div id="msg">Connecting to Home Assistant...</div>
  <script>
    var target = {json.dumps(target_url)};
    var health = {json.dumps(health_url)};
    function tryConnect() {{
      var xhr = new XMLHttpRequest();
      xhr.open("GET", health, true);
      xhr.timeout = 2500;
      xhr.onload = function () {{
        if (xhr.status >= 200 && xhr.status < 300) {{
          window.location.replace(target);
        }} else {{
          setTimeout(tryConnect, 2000);
        }}
      }};
      xhr.onerror = xhr.ontimeout = function () {{
        setTimeout(tryConnect, 2000);
      }};
      xhr.send();
    }}
    tryConnect();
  </script>
</body>
</html>
"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("index.html", html)
        if crcomlib_bytes is not None:
            zf.writestr("cr-com-lib.js", crcomlib_bytes)
    return buf.getvalue()


async def async_build_bootstrap_zip(
    hass: HomeAssistant, base_url: str, panel_id: str, token: str
) -> bytes:
    """Load bundled CrComLib off the event loop and build the .ch5z archive."""
    crcomlib_path = Path(__file__).parent / "frontend" / "cr-com-lib.js"
    crcomlib_bytes: bytes | None = None
    if crcomlib_path.exists():
        crcomlib_bytes = await hass.async_add_executor_job(crcomlib_path.read_bytes)
    return build_bootstrap_zip(base_url, panel_id, token, crcomlib_bytes)


class AlarmoPanelBootstrapView(HomeAssistantView):
    """Serves a downloadable Crestron UserProject redirect zip for a panel."""

    url = BOOTSTRAP_URL_PATH
    name = "api:alarmo_crestron_panel:bootstrap"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, request: web.Request) -> web.Response:
        coordinator: AlarmoPanelCoordinator | None = self.hass.data.get(DOMAIN, {}).get(
            "coordinator"
        )
        if not coordinator:
            raise web.HTTPServiceUnavailable(text="Hub coordinator not ready")

        panel_id = request.query.get("panel", "")
        token = request.query.get("token", "")
        panel_info = coordinator.panels.get(panel_id)
        if not panel_info:
            raise web.HTTPUnauthorized(text="Unknown panel")
        entry: ConfigEntry = panel_info["entry"]
        if entry.data.get(CONF_PANEL_TOKEN) != token:
            raise web.HTTPUnauthorized(text="Invalid panel token")

        base_url = f"{request.scheme}://{request.host}"
        zip_bytes = await async_build_bootstrap_zip(self.hass, base_url, panel_id, token)
        return web.Response(
            body=zip_bytes,
            headers={
                "Content-Type": "application/zip",
                "Content-Disposition": f'attachment; filename="alarmo_{panel_id}.ch5z"',
            },
        )
