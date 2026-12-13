"""Switch platform for Crestron TSW screen wake/standby control."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .alarmo_bridge import build_panel_device_info
from .const import (
    CONF_ENTRY_TYPE,
    CONF_PANEL_ID,
    CONF_SSH_ENABLED,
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
    domain_data = hass.data[DOMAIN]
    panel_info = domain_data.get("panel_clients", {}).get(panel_id) or domain_data["coordinator"].panels[panel_id]
    ssh = panel_info["ssh"]
    async_add_entities([CrestronScreenSwitch(entry, panel_id, ssh)])


class CrestronScreenSwitch(SwitchEntity):
    """Controls Crestron TSW display standby state via SSH."""

    _attr_has_entity_name = True
    _attr_name = "Screen"
    _attr_icon = "mdi:monitor"
    _attr_is_on = True

    def __init__(self, entry: ConfigEntry, panel_id: str, ssh: object) -> None:
        self._panel_id = panel_id
        self._ssh = ssh
        self._attr_unique_id = f"{panel_id}_screen"
        self._attr_device_info = build_panel_device_info(entry)

    async def async_turn_on(self, **kwargs: Any) -> None:
        if await self._ssh.set_standby(False):  # type: ignore[attr-defined]
            self._attr_is_on = True
            self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        if await self._ssh.set_standby(True):  # type: ignore[attr-defined]
            self._attr_is_on = False
            self.async_write_ha_state()
