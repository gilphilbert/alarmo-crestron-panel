"""Alarmo Crestron Panel Home Assistant integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .alarmo_bridge import (
    AlarmoPanelBootstrapView,
    AlarmoPanelCoordinator,
    AlarmoPanelHealthView,
    AlarmoPanelIndexView,
    AlarmoPanelWsView,
)
from .const import (
    CONF_ENTRY_TYPE,
    CONF_PANEL_HOST,
    CONF_PANEL_ID,
    CONF_SSH_KEY,
    CONF_SSH_PASSWORD,
    CONF_SSH_PORT,
    CONF_SSH_USERNAME,
    DEFAULT_SSH_PORT,
    DOMAIN,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_PANEL,
    PANEL_URL_PATH,
    PLATFORMS,
)
from .crestron_ssh import CrestronSshClient, CrestronSshConfig


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Hub or Panel config entry."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    entry_type = entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)

    if entry_type == ENTRY_TYPE_HUB:
        coordinator = AlarmoPanelCoordinator(hass, entry)
        await coordinator.async_start()
        domain_data["coordinator"] = coordinator

        if not domain_data.get("http_registered"):
            frontend_dir = Path(__file__).parent / "frontend"
            assets_dir = frontend_dir / "assets"
            if assets_dir.exists():
                await hass.http.async_register_static_paths(
                    [
                        StaticPathConfig(
                            f"{PANEL_URL_PATH}/assets",
                            str(assets_dir),
                            cache_headers=False,
                        )
                    ]
                )
            hass.http.register_view(AlarmoPanelIndexView(frontend_dir / "index.html"))
            hass.http.register_view(AlarmoPanelWsView(hass))
            hass.http.register_view(AlarmoPanelHealthView())
            hass.http.register_view(AlarmoPanelBootstrapView(hass))
            domain_data["http_registered"] = True

        # Register any panel entries that loaded before the hub or survived a hub reload
        for panel_id, info in list(domain_data.get("panel_clients", {}).items()):
            coordinator.register_panel(panel_id, info["entry"], info["ssh"])
        for panel_id, pending in list(domain_data.get("pending_panels", {}).items()):
            coordinator.register_panel(panel_id, pending["entry"], pending["ssh"])
            domain_data.setdefault("panel_clients", {})[panel_id] = pending
            domain_data["pending_panels"].pop(panel_id, None)

        entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
        return True

    if entry_type == ENTRY_TYPE_PANEL:
        cfg = {**entry.data, **entry.options}
        panel_id = entry.data[CONF_PANEL_ID]
        ssh_client = CrestronSshClient(
            CrestronSshConfig(
                host=cfg.get(CONF_PANEL_HOST, ""),
                port=int(cfg.get(CONF_SSH_PORT, DEFAULT_SSH_PORT)),
                username=cfg.get(CONF_SSH_USERNAME, "crestron"),
                password=cfg.get(CONF_SSH_PASSWORD, ""),
                private_key=cfg.get(CONF_SSH_KEY, ""),
            )
        )

        panel_info = {"entry": entry, "ssh": ssh_client}
        domain_data.setdefault("panel_clients", {})[panel_id] = panel_info
        coordinator: AlarmoPanelCoordinator | None = domain_data.get("coordinator")
        if coordinator:
            coordinator.register_panel(panel_id, entry, ssh_client)
        else:
            domain_data.setdefault("pending_panels", {})[panel_id] = panel_info

        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
        return True

    return False


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Hub or Panel config entry."""
    domain_data = hass.data.get(DOMAIN, {})
    entry_type = entry.data.get(CONF_ENTRY_TYPE, ENTRY_TYPE_HUB)

    if entry_type == ENTRY_TYPE_HUB:
        coordinator: AlarmoPanelCoordinator | None = domain_data.pop("coordinator", None)
        if coordinator:
            await coordinator.async_stop()
        return True

    if entry_type == ENTRY_TYPE_PANEL:
        unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        panel_id = entry.data.get(CONF_PANEL_ID)
        panel_info = domain_data.get("panel_clients", {}).pop(panel_id, None)
        pending_info = domain_data.get("pending_panels", {}).pop(panel_id, None)
        ssh_obj = (panel_info or pending_info or {}).get("ssh")
        if ssh_obj and hasattr(ssh_obj, "close"):
            await ssh_obj.close()
        coordinator = domain_data.get("coordinator")
        if coordinator and panel_id:
            coordinator.unregister_panel(panel_id)
        return unload_ok

    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload entry when options change (skipping self-healing IP updates)."""
    coordinator: AlarmoPanelCoordinator | None = hass.data.get(DOMAIN, {}).get("coordinator")
    if coordinator and entry.entry_id in coordinator.skip_next_reload:
        coordinator.skip_next_reload.discard(entry.entry_id)
        return
    await hass.config_entries.async_reload(entry.entry_id)
