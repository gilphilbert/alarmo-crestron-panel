"""Config and Options flows for Alarmo Crestron Panel."""

from __future__ import annotations

import re
import secrets
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.util import slugify

try:
    from homeassistant.components.dhcp import DhcpServiceInfo
except ImportError:  # pragma: no cover
    DhcpServiceInfo = Any  # type: ignore[misc, assignment]

from .alarmo_bridge import detect_alarmo_entity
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
    CONF_PANEL_MAC,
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
    CONF_SSH_KEY,
    CONF_SSH_PASSWORD,
    CONF_SSH_PORT,
    CONF_SSH_USERNAME,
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
    DEFAULT_SSH_PORT,
    DOMAIN,
    ENTRY_TYPE_HUB,
    ENTRY_TYPE_PANEL,
)


_LIGHTBAR_COLOR_OPTIONS = [
    {"value": "steady_green", "label": "Steady green"},
    {"value": "steady_amber", "label": "Steady amber"},
    {"value": "steady_red", "label": "Steady red"},
    {"value": "steady_blue", "label": "Steady blue"},
    {"value": "off", "label": "Off"},
]

_SOUND_DELAY_OPTIONS = [
    {"value": "classic_beep", "label": "Classic Alarm Beep"},
    {"value": "soft_pulse", "label": "Soft Pulse"},
    {"value": "double_chirp", "label": "Double Chirp"},
    {"value": "off", "label": "Off"},
]

_SOUND_CHIME_OPTIONS = [
    {"value": "two_tone", "label": "Two-Tone Door Chime"},
    {"value": "soft_bell", "label": "Soft Bell"},
    {"value": "triple_chime", "label": "Triple Chime"},
    {"value": "off", "label": "Off"},
]

_SOUND_QUIET_MODE_OPTIONS = [
    {"value": "away", "label": "Away"},
    {"value": "home", "label": "Home"},
    {"value": "night", "label": "Night"},
    {"value": "vacation", "label": "Vacation"},
    {"value": "custom", "label": "Custom"},
]

_LEGACY_LIGHTBAR_MAP = {
    "exit_green": "steady_green",
    "entry_amber": "steady_amber",
    "bypass_prompt_amber": "steady_amber",
    "triggered_red": "steady_red",
    "low_battery_pulse": "steady_red",
}


def _normalize_lightbar(value: Any, fallback: str) -> str:
    raw = str(value or fallback)
    return _LEGACY_LIGHTBAR_MAP.get(raw, raw)


def _hub_schema(defaults: dict[str, Any], hass: HomeAssistant | None = None) -> vol.Schema:
    default_alarm = (
        detect_alarmo_entity(hass, defaults.get(CONF_ALARM_ENTITY))
        if hass is not None
        else defaults.get(CONF_ALARM_ENTITY, "alarm_control_panel.alarmo")
    )
    return vol.Schema(
        {
            vol.Required(
                CONF_ALARM_ENTITY,
                default=default_alarm,
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="alarm_control_panel")
            ),
            vol.Optional(
                CONF_SMART_HOME_ENTITIES,
                default=defaults.get(CONF_SMART_HOME_ENTITIES, []),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["light", "switch", "lock", "cover", "scene", "script"],
                    multiple=True,
                )
            ),
            vol.Optional(
                CONF_EXTRA_SENSORS,
                default=defaults.get(CONF_EXTRA_SENSORS, []),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["binary_sensor", "sensor"],
                    multiple=True,
                )
            ),
            vol.Required(
                CONF_SHOW_PANIC,
                default=defaults.get(CONF_SHOW_PANIC, True),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_PANEL_THEME,
                default=defaults.get(CONF_PANEL_THEME, "dark"),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": "dark", "label": "Dark (black panels)"},
                        {"value": "light", "label": "Light (white panels)"},
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_DAYDREAM_MODE,
                default=defaults.get(CONF_DAYDREAM_MODE, DAYDREAM_NIGHT_ONLY),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": DAYDREAM_OFF, "label": "Off"},
                        {"value": DAYDREAM_ALL_DAY, "label": "All day"},
                        {"value": DAYDREAM_NIGHT_ONLY, "label": "Night only (custom hours)"},
                        {"value": DAYDREAM_SUN, "label": "Follow sun (dusk to dawn)"},
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_DAYDREAM_TIMEOUT,
                default=defaults.get(CONF_DAYDREAM_TIMEOUT, DEFAULT_DAYDREAM_TIMEOUT),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=5, max=600, step=5, unit_of_measurement="s")
            ),
            vol.Optional(
                CONF_DAYDREAM_START,
                default=defaults.get(CONF_DAYDREAM_START, DEFAULT_DAYDREAM_START),
            ): selector.TimeSelector(),
            vol.Optional(
                CONF_DAYDREAM_END,
                default=defaults.get(CONF_DAYDREAM_END, DEFAULT_DAYDREAM_END),
            ): selector.TimeSelector(),
            vol.Required(
                CONF_BRIGHTNESS_IDLE,
                default=defaults.get(CONF_BRIGHTNESS_IDLE, DEFAULT_BRIGHTNESS_IDLE),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=5, max=100, step=5, unit_of_measurement="%")
            ),
            vol.Required(
                CONF_BRIGHTNESS_NIGHT,
                default=defaults.get(CONF_BRIGHTNESS_NIGHT, DEFAULT_BRIGHTNESS_NIGHT),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=100, step=1, unit_of_measurement="%")
            ),
            vol.Required(
                CONF_BRIGHTNESS_URGENT,
                default=defaults.get(CONF_BRIGHTNESS_URGENT, DEFAULT_BRIGHTNESS_URGENT),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=20, max=100, step=5, unit_of_measurement="%")
            ),
            vol.Optional(
                CONF_LIGHTBAR_EXIT,
                default=_normalize_lightbar(defaults.get(CONF_LIGHTBAR_EXIT), DEFAULT_LIGHTBAR_EXIT),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_LIGHTBAR_COLOR_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_LIGHTBAR_ENTRY,
                default=_normalize_lightbar(defaults.get(CONF_LIGHTBAR_ENTRY), DEFAULT_LIGHTBAR_ENTRY),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_LIGHTBAR_COLOR_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_LIGHTBAR_TRIGGERED,
                default=_normalize_lightbar(defaults.get(CONF_LIGHTBAR_TRIGGERED), DEFAULT_LIGHTBAR_TRIGGERED),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_LIGHTBAR_COLOR_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_LIGHTBAR_BYPASS,
                default=_normalize_lightbar(defaults.get(CONF_LIGHTBAR_BYPASS), DEFAULT_LIGHTBAR_BYPASS),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_LIGHTBAR_COLOR_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_LIGHTBAR_LOW_BAT,
                default=_normalize_lightbar(defaults.get(CONF_LIGHTBAR_LOW_BAT), DEFAULT_LIGHTBAR_LOW_BAT),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_LIGHTBAR_COLOR_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_SOUND_DELAY,
                default=defaults.get(CONF_SOUND_DELAY, DEFAULT_SOUND_DELAY),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_SOUND_DELAY_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_SOUND_CHIME,
                default=defaults.get(CONF_SOUND_CHIME, DEFAULT_SOUND_CHIME),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_SOUND_CHIME_OPTIONS,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_CHIME_SENSORS,
                default=defaults.get(CONF_CHIME_SENSORS, []),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
            ),
            vol.Required(
                CONF_SOUND_TAP_CLICKS,
                default=defaults.get(CONF_SOUND_TAP_CLICKS, DEFAULT_SOUND_TAP_CLICKS),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_SOUND_ARM_BLOCKED,
                default=defaults.get(CONF_SOUND_ARM_BLOCKED, DEFAULT_SOUND_ARM_BLOCKED),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_SOUND_ARMED_DISARMED,
                default=defaults.get(CONF_SOUND_ARMED_DISARMED, DEFAULT_SOUND_ARMED_DISARMED),
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_SOUND_QUIET_MODES,
                default=defaults.get(CONF_SOUND_QUIET_MODES, []),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=_SOUND_QUIET_MODE_OPTIONS,
                    multiple=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
        }
    )


def _panel_schema(defaults: dict[str, Any], include_override: bool = False) -> vol.Schema:
    fields: dict[Any, Any] = {
        vol.Required(
            CONF_PANEL_NAME,
            default=defaults.get(CONF_PANEL_NAME, "Front Door"),
        ): selector.TextSelector(),
        vol.Optional(
            CONF_PANEL_HOST,
            default=defaults.get(CONF_PANEL_HOST, ""),
        ): selector.TextSelector(),
        vol.Required(
            CONF_SSH_ENABLED,
            default=defaults.get(CONF_SSH_ENABLED, True),
        ): selector.BooleanSelector(),
        vol.Optional(
            CONF_SSH_USERNAME,
            default=defaults.get(CONF_SSH_USERNAME, "crestron"),
        ): selector.TextSelector(),
        vol.Optional(
            CONF_SSH_PASSWORD,
            default=defaults.get(CONF_SSH_PASSWORD, ""),
        ): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        ),
        vol.Optional(
            CONF_SSH_KEY,
            default=defaults.get(CONF_SSH_KEY, ""),
        ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        vol.Optional(
            CONF_SSH_PORT,
            default=defaults.get(CONF_SSH_PORT, DEFAULT_SSH_PORT),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=65535, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Required(
            CONF_HAS_LIGHTBAR,
            default=defaults.get(CONF_HAS_LIGHTBAR, False),
        ): selector.BooleanSelector(),
        vol.Optional(
            CONF_LIGHTBAR_BRIGHTNESS,
            default=defaults.get(CONF_LIGHTBAR_BRIGHTNESS, DEFAULT_LIGHTBAR_BRIGHTNESS),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=5, max=100, step=5, unit_of_measurement="%")
        ),
        vol.Optional(
            CONF_ENTRY_SENSORS,
            default=defaults.get(CONF_ENTRY_SENSORS, []),
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
        ),
        vol.Optional(
            CONF_CHIME_SENSORS,
            default=defaults.get(CONF_CHIME_SENSORS, []),
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
        ),
        vol.Optional(
            CONF_PANEL_THEME,
            default=defaults.get(CONF_PANEL_THEME, "inherit"),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    {"value": "inherit", "label": "Use Hub default"},
                    {"value": "dark", "label": "Dark (black panel)"},
                    {"value": "light", "label": "Light (white panel)"},
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
    }

    if include_override:
        fields[
            vol.Required(
                CONF_OVERRIDE_BRIGHTNESS,
                default=defaults.get(CONF_OVERRIDE_BRIGHTNESS, False),
            )
        ] = selector.BooleanSelector()
        fields[
            vol.Required(
                CONF_BRIGHTNESS_IDLE,
                default=defaults.get(CONF_BRIGHTNESS_IDLE, DEFAULT_BRIGHTNESS_IDLE),
            )
        ] = selector.NumberSelector(
            selector.NumberSelectorConfig(min=5, max=100, step=5, unit_of_measurement="%")
        )
        fields[
            vol.Required(
                CONF_BRIGHTNESS_NIGHT,
                default=defaults.get(CONF_BRIGHTNESS_NIGHT, DEFAULT_BRIGHTNESS_NIGHT),
            )
        ] = selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=100, step=1, unit_of_measurement="%")
        )
        fields[
            vol.Required(
                CONF_BRIGHTNESS_URGENT,
                default=defaults.get(CONF_BRIGHTNESS_URGENT, DEFAULT_BRIGHTNESS_URGENT),
            )
        ] = selector.NumberSelector(
            selector.NumberSelectorConfig(min=20, max=100, step=5, unit_of_measurement="%")
        )

    return vol.Schema(fields)


class AlarmoCrestronConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow for Alarmo Crestron Panel."""

    VERSION = 1

    def __init__(self) -> None:
        self._dhcp_info: dict[str, str] = {}

    def _has_hub_entry(self) -> bool:
        return any(
            entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_HUB
            for entry in self._async_current_entries()
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Initial setup step: Hub first, then Panels."""
        if not self._has_hub_entry():
            return await self.async_step_hub()

        if user_input is not None:
            if user_input.get("setup_type") == ENTRY_TYPE_PANEL:
                return await self.async_step_panel()
            return await self.async_step_hub()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("setup_type", default=ENTRY_TYPE_PANEL): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                {"value": ENTRY_TYPE_PANEL, "label": "Add Crestron TSW Panel"},
                            ],
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
        )

    async def async_step_hub(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Configure the Alarmo Hub entry."""
        if user_input is not None:
            await self.async_set_unique_id(f"{DOMAIN}_hub")
            self._abort_if_unique_id_configured()
            data = {CONF_ENTRY_TYPE: ENTRY_TYPE_HUB, **user_input}
            return self.async_create_entry(title="Alarmo Panel Hub", data=data)

        return self.async_show_form(
            step_id="hub",
            data_schema=_hub_schema({}, hass=self.hass),
        )

    async def async_step_panel(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Configure a Crestron TSW Panel entry."""
        if user_input is not None:
            panel_name = user_input[CONF_PANEL_NAME].strip()
            panel_id = slugify(panel_name) or f"panel_{secrets.token_hex(3)}"
            token = secrets.token_urlsafe(24)
            data = {
                CONF_ENTRY_TYPE: ENTRY_TYPE_PANEL,
                CONF_PANEL_ID: panel_id,
                CONF_PANEL_TOKEN: token,
                **user_input,
            }
            return self.async_create_entry(title=f"Panel: {panel_name}", data=data)

        return self.async_show_form(
            step_id="panel",
            data_schema=_panel_schema({}),
        )

    async def async_step_dhcp(self, discovery_info: DhcpServiceInfo) -> FlowResult:
        """Handle DHCP discovery for Crestron TSW panels."""
        mac = discovery_info.macaddress.lower()
        host = discovery_info.ip
        hostname = getattr(discovery_info, "hostname", "") or "tsw-panel"

        # If a panel entry already has this MAC, silently update its IP if changed.
        for entry in self._async_current_entries():
            if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_PANEL and (
                entry.data.get(CONF_PANEL_MAC, "").lower() == mac
                or entry.unique_id == mac
            ):
                if entry.data.get(CONF_PANEL_HOST) != host:
                    self.hass.config_entries.async_update_entry(
                        entry,
                        data={**entry.data, CONF_PANEL_HOST: host, CONF_PANEL_MAC: mac},
                    )
                return self.async_abort(reason="already_configured")

        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured(updates={CONF_PANEL_HOST: host})

        model_match = re.search(r"\b(TS[SW]-\d{3,4})\b", hostname, re.IGNORECASE)
        self._dhcp_info = {
            "mac": mac,
            "host": host,
            "hostname": hostname,
            "model": model_match.group(1).upper() if model_match else "",
        }
        self.context["title_placeholders"] = {"name": hostname, "host": host}
        return await self.async_step_dhcp_confirm()

    async def async_step_dhcp_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm adding a DHCP-discovered Crestron panel."""
        if user_input is not None:
            panel_name = user_input[CONF_PANEL_NAME].strip()
            panel_id = slugify(panel_name) or f"panel_{secrets.token_hex(3)}"
            data: dict[str, Any] = {
                CONF_ENTRY_TYPE: ENTRY_TYPE_PANEL,
                CONF_PANEL_ID: panel_id,
                CONF_PANEL_TOKEN: secrets.token_urlsafe(24),
                CONF_PANEL_HOST: self._dhcp_info["host"],
                CONF_PANEL_MAC: self._dhcp_info["mac"],
                **user_input,
            }
            if self._dhcp_info.get("model"):
                data[CONF_PANEL_MODEL] = self._dhcp_info["model"]
            return self.async_create_entry(title=f"Panel: {panel_name}", data=data)

        return self.async_show_form(
            step_id="dhcp_confirm",
            description_placeholders=self._dhcp_info,
            data_schema=_panel_schema(
                {
                    CONF_PANEL_NAME: self._dhcp_info.get("hostname", "Crestron Panel"),
                    CONF_PANEL_HOST: self._dhcp_info.get("host", ""),
                }
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        return AlarmoCrestronOptionsFlow(config_entry)


class AlarmoCrestronOptionsFlow(config_entries.OptionsFlow):
    """Options flow for both Hub and Panel entries."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if self._entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_HUB:
            return await self.async_step_hub_options(user_input)
        return await self.async_step_panel_options(user_input)

    async def async_step_hub_options(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        merged = {**self._entry.data, **self._entry.options}
        return self.async_show_form(
            step_id="hub_options",
            data_schema=_hub_schema(merged, hass=self.hass),
        )

    async def async_step_panel_options(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        merged = {**self._entry.data, **self._entry.options}
        return self.async_show_form(
            step_id="panel_options",
            description_placeholders={
                "panel_id": str(merged.get(CONF_PANEL_ID, "")),
                "panel_token": str(merged.get(CONF_PANEL_TOKEN, "")),
            },
            data_schema=_panel_schema(merged, include_override=True),
        )
