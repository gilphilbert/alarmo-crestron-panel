"""Button platform for provisioning Crestron UserProject boot redirect."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.network import get_url

from .alarmo_bridge import build_bootstrap_zip
from .const import (
    CONF_ENTRY_TYPE,
    CONF_PANEL_ID,
    CONF_PANEL_NAME,
    CONF_PANEL_TOKEN,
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
    coordinator = hass.data[DOMAIN]["coordinator"]
    ssh = coordinator.panels[panel_id]["ssh"]
    async_add_entities([CrestronProvisionButton(hass, entry, panel_id, ssh)])


class CrestronProvisionButton(ButtonEntity):
    """Uploads the boot-redirect UserProject to the Crestron panel over SFTP."""

    _attr_has_entity_name = True
    _attr_name = "Provision Boot Redirect"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:upload-network"

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, panel_id: str, ssh: object
    ) -> None:
        self._hass = hass
        self._entry = entry
        self._panel_id = panel_id
        self._ssh = ssh
        self._attr_unique_id = f"{panel_id}_provision_boot"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, panel_id)},
            name=f"{entry.data.get(CONF_PANEL_NAME, panel_id)} Panel",
            manufacturer="Crestron",
            model="TSW Touch Screen",
        )

    async def async_press(self) -> None:
        base_url = get_url(self._hass, prefer_external=False)
        token = self._entry.data.get(CONF_PANEL_TOKEN, "")
        zip_bytes = build_bootstrap_zip(base_url, self._panel_id, token)
        ok = await self._ssh.provision_user_project(zip_bytes)  # type: ignore[attr-defined]
        if not ok:
            err = getattr(self._ssh, "last_error", None) or "SSH deployment failed"
            raise HomeAssistantError(f"Failed to deploy to Crestron panel: {err}")
