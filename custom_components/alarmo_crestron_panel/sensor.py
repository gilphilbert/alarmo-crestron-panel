"""Diagnostic sensor platform for Crestron TSW panels."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_ENTRY_TYPE,
    CONF_PANEL_HOST,
    CONF_PANEL_ID,
    CONF_PANEL_NAME,
    CONF_PANEL_TOKEN,
    DOMAIN,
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
            CrestronPanelUrlSensor(entry),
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
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, panel_id)},
            name=f"{entry.data.get(CONF_PANEL_NAME, panel_id)} Panel",
            manufacturer="Crestron",
            model="TSW Touch Screen",
        )

    @property
    def native_value(self) -> str:
        return self._entry.data.get(CONF_PANEL_HOST) or "Waiting for connection"


class CrestronPanelUrlSensor(SensorEntity):
    """Diagnostic sensor showing the relative panel URL for Crestron BROWSEROPEN."""

    _attr_has_entity_name = True
    _attr_name = "Panel URL Path"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:link-variant"

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        panel_id = entry.data[CONF_PANEL_ID]
        self._attr_unique_id = f"{panel_id}_panel_url"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, panel_id)},
            name=f"{entry.data.get(CONF_PANEL_NAME, panel_id)} Panel",
            manufacturer="Crestron",
            model="TSW Touch Screen",
        )

    @property
    def native_value(self) -> str:
        panel_id = self._entry.data.get(CONF_PANEL_ID, "")
        token = self._entry.data.get(CONF_PANEL_TOKEN, "")
        return f"{PANEL_URL_PATH}?panel={panel_id}&token={token}"
