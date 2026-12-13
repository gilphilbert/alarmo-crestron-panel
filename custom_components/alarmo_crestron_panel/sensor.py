"""Diagnostic sensor platform for Crestron TSW panels."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.network import get_url

from .alarmo_bridge import build_panel_device_info
from .const import (
    CONF_ENTRY_TYPE,
    CONF_PANEL_HOST,
    CONF_PANEL_ID,
    CONF_PANEL_TOKEN,
    ENTRY_TYPE_PANEL,
    PANEL_URL_PATH,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    if entry.data.get(CONF_ENTRY_TYPE) != ENTRY_TYPE_PANEL:
        return

    async_add_entities(
        [
            CrestronIpSensor(entry),
            CrestronPanelUrlSensor(hass, entry),
        ]
    )


class CrestronIpSensor(SensorEntity):
    """Diagnostic sensor showing the panel's current tracked IP address."""

    _attr_has_entity_name = True
    _attr_name = "IP Address"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:ip-network"

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        panel_id = entry.data[CONF_PANEL_ID]
        self._attr_unique_id = f"{panel_id}_ip_address"
        self._attr_device_info = build_panel_device_info(entry)

    @property
    def native_value(self) -> str:
        return self._entry.data.get(CONF_PANEL_HOST) or "Waiting for connection"


class CrestronPanelUrlSensor(SensorEntity):
    """Diagnostic sensor showing the full panel URL for manual setup (e.g. TSS EMS mode)."""

    _attr_has_entity_name = True
    _attr_name = "Panel URL"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:link-variant"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._hass = hass
        self._entry = entry
        panel_id = entry.data[CONF_PANEL_ID]
        self._attr_unique_id = f"{panel_id}_panel_url"
        self._attr_device_info = build_panel_device_info(entry)

    @property
    def native_value(self) -> str:
        panel_id = self._entry.data.get(CONF_PANEL_ID, "")
        token = self._entry.data.get(CONF_PANEL_TOKEN, "")
        rel = f"{PANEL_URL_PATH}?panel={panel_id}&token={token}"
        try:
            base_url = get_url(self._hass, prefer_external=False).rstrip("/")
            return f"{base_url}{rel}"
        except HomeAssistantError:
            return rel
