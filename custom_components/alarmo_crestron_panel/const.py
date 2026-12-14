"""Constants for the Alarmo Crestron Panel integration."""

from __future__ import annotations

DOMAIN = "alarmo_crestron_panel"
PANEL_URL_PATH = "/alarmo-panel"
WS_URL_PATH = "/api/alarmo_crestron_panel/ws"
HEALTH_URL_PATH = "/api/alarmo_crestron_panel/health"
BOOTSTRAP_URL_PATH = "/api/alarmo_crestron_panel/bootstrap.zip"

CONF_ENTRY_TYPE = "entry_type"
ENTRY_TYPE_HUB = "hub"
ENTRY_TYPE_PANEL = "panel"

# Hub config & options
CONF_ALARM_ENTITY = "alarm_entity"
CONF_SMART_HOME_ENTITIES = "smart_home_entities"
CONF_EXTRA_SENSORS = "extra_sensors"
CONF_SHOW_PANIC = "show_panic_button"
CONF_PANEL_THEME = "panel_theme"
CONF_DAYDREAM_MODE = "daydream_mode"
CONF_DAYDREAM_TIMEOUT = "daydream_timeout_sec"
CONF_DAYDREAM_START = "daydream_start_time"
CONF_DAYDREAM_END = "daydream_end_time"
CONF_BRIGHTNESS_IDLE = "brightness_idle"
CONF_BRIGHTNESS_NIGHT = "brightness_night"
CONF_BRIGHTNESS_URGENT = "brightness_urgent"
CONF_SOUND_DELAY = "sound_delay"
CONF_SOUND_CHIME = "sound_chime"
CONF_CHIME_SENSORS = "chime_sensors"
CONF_SOUND_TAP_CLICKS = "sound_tap_clicks"
CONF_SOUND_ARM_BLOCKED = "sound_arm_blocked"
CONF_SOUND_ARMED_DISARMED = "sound_armed_disarmed"
CONF_SOUND_QUIET_MODES = "sound_quiet_modes"

DAYDREAM_OFF = "off"
DAYDREAM_ALL_DAY = "all_day"
DAYDREAM_NIGHT_ONLY = "night_only"
DAYDREAM_SUN = "sun"

# Panel config & options
CONF_PANEL_ID = "panel_id"
CONF_PANEL_NAME = "panel_name"
CONF_PANEL_TOKEN = "panel_token"
CONF_PANEL_HOST = "host"
CONF_PANEL_MAC = "mac"
CONF_PANEL_MODEL = "panel_model"
CONF_SSH_ENABLED = "ssh_enabled"
CONF_SSH_USERNAME = "ssh_username"
CONF_SSH_PASSWORD = "ssh_password"
CONF_SSH_KEY = "ssh_private_key"
CONF_SSH_PORT = "ssh_port"
CONF_ENTRY_SENSORS = "entry_sensors"
CONF_OVERRIDE_BRIGHTNESS = "override_brightness"
CONF_HAS_LIGHTBAR = "has_lightbar"
CONF_LIGHTBAR_BRIGHTNESS = "lightbar_brightness"
CONF_LIGHTBAR_EXIT = "lightbar_exit_pattern"
CONF_LIGHTBAR_ENTRY = "lightbar_entry_pattern"
CONF_LIGHTBAR_TRIGGERED = "lightbar_triggered_pattern"
CONF_LIGHTBAR_BYPASS = "lightbar_bypass_pattern"
CONF_LIGHTBAR_LOW_BAT = "lightbar_low_battery_pattern"

DEFAULT_SSH_PORT = 22
DEFAULT_LIGHTBAR_BRIGHTNESS = 60
DEFAULT_LIGHTBAR_EXIT = "steady_green"
DEFAULT_LIGHTBAR_ENTRY = "steady_amber"
DEFAULT_LIGHTBAR_TRIGGERED = "steady_red"
DEFAULT_LIGHTBAR_BYPASS = "steady_amber"
DEFAULT_LIGHTBAR_LOW_BAT = "steady_red"
DEFAULT_DAYDREAM_TIMEOUT = 30
DEFAULT_DAYDREAM_START = "22:00:00"
DEFAULT_DAYDREAM_END = "07:00:00"
DEFAULT_BRIGHTNESS_IDLE = 70
DEFAULT_BRIGHTNESS_NIGHT = 10
DEFAULT_BRIGHTNESS_URGENT = 100
DEFAULT_SOUND_DELAY = "classic_beep"
DEFAULT_SOUND_CHIME = "two_tone"
DEFAULT_SOUND_TAP_CLICKS = True
DEFAULT_SOUND_ARM_BLOCKED = True
DEFAULT_SOUND_ARMED_DISARMED = True

PLATFORMS = ["button", "number", "switch", "sensor"]
