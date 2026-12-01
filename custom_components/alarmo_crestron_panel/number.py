"""Number platform for Crestron TSW panel brightness control."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_BRIGHTNESS_IDLE,
    CONF_ENTRY_TYPE,
    CONF_PANEL_ID,
    CONF_PANEL_NAME,
    CONF_SSH_ENABLED,
    DEFAULT_BRIGHTNESS_IDLE,
    DOMAIN,
    ENTRY_TYPE_PANEL,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    if entry.data.get(CONF_ENTRY_TYPE) != ENTRY_TYPE_PANEL:
        return

    cfg = {**entry.data, **entry.options}
    if not cfg.get(CONF_SSH_ENABLED):
        return

    panel_id = entry.data[CONF_PANEL_ID]
    coordinator = hass.data[DOMAIN]["coordinator"]
    ssh = coordinator.panels[panel_id]["ssh"]
    async_add_entities([CrestronBrightnessNumber(entry, panel_id, ssh)])


class CrestronBrightnessNumber(NumberEntity):
    """Controls Crestron TSW LCD brightness via SSH."""

    _attr_has_entity_name = True
    _attr_name = "Brightness"
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "%"
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:brightness-6"

    def __init__(self, entry: ConfigEntry, panel_id: str, ssh: object) -> None:
        self._entry = entry
        self._panel_id = panel_id
        self._ssh = ssh
        cfg = {**entry.data, **entry.options}
        self._attr_unique_id = f"{panel_id}_brightness"
        self._attr_native_value = float(cfg.get(CONF_BRIGHTNESS_IDLE, DEFAULT_BRIGHTNESS_IDLE))
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, panel_id)},
            name=f"{entry.data.get(CONF_PANEL_NAME, panel_id)} Panel",
            manufacturer="Crestron",
            model="TSW Touch Screen",
        )

    async def async_set_native_value(self, value: float) -> None:
        ok = await self._ssh.set_brightness(int(value))  # type: ignore[attr-defined]
        if ok:
            self._attr_native_value = float(int(value))
            self.async_write_ha_state()
