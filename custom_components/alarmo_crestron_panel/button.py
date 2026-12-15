"""Button platform for provisioning Crestron UserProject boot redirect."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.network import get_url

from .alarmo_bridge import async_build_bootstrap_zip, build_panel_device_info
from .const import (
    CONF_ENTRY_TYPE,
    CONF_PANEL_ID,
    CONF_PANEL_MODEL,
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
    panel_id = entry.data[CONF_PANEL_ID]
    model = str(entry.data.get(CONF_PANEL_MODEL, "")).upper()

    entities: list[ButtonEntity] = [CrestronExitDaydreamButton(hass, entry, panel_id)]

    if cfg.get(CONF_SSH_ENABLED):
        domain_data = hass.data[DOMAIN]
        panel_info = domain_data.get("panel_clients", {}).get(panel_id) or domain_data["coordinator"].panels[panel_id]
        ssh = panel_info["ssh"]

        entities.append(CrestronRebootButton(entry, panel_id, ssh))

        if model.startswith("TSS-"):
            # TSS scheduling panels lock out UserProject/.ch5z deployment; remove any stale button entity.
            ent_reg = er.async_get(hass)
            stale_eid = ent_reg.async_get_entity_id("button", DOMAIN, f"{panel_id}_provision_boot")
            if stale_eid:
                ent_reg.async_remove(stale_eid)
        else:
            entities.append(CrestronProvisionButton(hass, entry, panel_id, ssh))

    async_add_entities(entities)


class CrestronExitDaydreamButton(ButtonEntity):
    """Wakes the panel out of Daydream (and display standby if SSH is enabled)."""

    _attr_has_entity_name = True
    _attr_name = "Exit Daydream"
    _attr_icon = "mdi:monitor-eye"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, panel_id: str) -> None:
        self._hass = hass
        self._panel_id = panel_id
        self._attr_unique_id = f"{panel_id}_exit_daydream"
        self._attr_device_info = build_panel_device_info(entry)

    async def async_press(self) -> None:
        coordinator = self._hass.data.get(DOMAIN, {}).get("coordinator")
        if coordinator:
            await coordinator.async_wake_panel(self._panel_id)


class CrestronRebootButton(ButtonEntity):
    """Reboots the Crestron touch panel over SSH."""

    _attr_has_entity_name = True
    _attr_name = "Reboot Panel"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:restart"

    def __init__(self, entry: ConfigEntry, panel_id: str, ssh: object) -> None:
        self._ssh = ssh
        self._attr_unique_id = f"{panel_id}_reboot"
        self._attr_device_info = build_panel_device_info(entry)

    async def async_press(self) -> None:
        ok = await self._ssh.reboot()  # type: ignore[attr-defined]
        if not ok:
            err = getattr(self._ssh, "last_error", None) or "SSH reboot failed"
            raise HomeAssistantError(f"Failed to reboot Crestron panel: {err}")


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
        self._attr_device_info = build_panel_device_info(entry)

    async def async_press(self) -> None:
        base_url = get_url(self._hass, prefer_external=False)
        token = self._entry.data.get(CONF_PANEL_TOKEN, "")
        zip_bytes = await async_build_bootstrap_zip(self._hass, base_url, self._panel_id, token)
        ok = await self._ssh.provision_user_project(zip_bytes)  # type: ignore[attr-defined]
        if not ok:
            err = getattr(self._ssh, "last_error", None) or "SSH deployment failed"
            raise HomeAssistantError(f"Failed to deploy to Crestron panel: {err}")
