<p align="center">
  <img src="custom_components/alarmo_crestron_panel/brand/icon.png" alt="Alarmo Crestron Panel" width="128" />
</p>

# Alarmo Crestron Panel

A standalone, HACS-ready Home Assistant custom integration and Vue 3 / TypeScript wall-panel interface for [Alarmo](https://github.com/nielsfaber/alarmo). It turns PoE-powered Crestron `TSW-560`, `TSW-760`, `TSW-1060`, `TSW-570`, `TSW-770`, and `TSW-1070` touch screens into dedicated alarm keypads without needing a Crestron control processor.

In reality, most wall-mounted dashboards end up exposing too much of Home Assistant to anyone walking past the front door - or they require fiddling with settings on every panel individually. This project keeps the wall unit strictly focused on the alarm, with all configuration managed from Home Assistant.

| 7-inch Dark Theme (TSW-760) | 5-inch Light Theme (TSW-560) |
| :---: | :---: |
| ![7-inch Dark Theme](docs/screenshot-7inch-dark.png) | ![5-inch Light Theme](docs/screenshot-5inch-light.png) |

## Features

- Independent, dedicated alarm panel that does not expose standard Home Assistant controls; everything is configured and controlled directly from Home Assistant:
  - Supports all Alarmo modes (`Away`, `Home`, `Night`, `Vacation`, `Custom`) based on what's enabled in Alarmo; when armed, the mode cards collapse and the status card expands across the screen (tap anywhere on it to disarm).
  - Dark and Light themes, configurable globally or per panel for black and white Crestron bezels.
  - Responsive layout: 2-column mode grid on 5-inch panels and a vertical stack on 7-inch and 10-inch panels.
  - Auto-opening PIN keypad with live countdown whenever an entry delay begins, remaining open if the alarm triggers so anyone with a PIN can disarm without extra taps, with an amber or pulsing red perimeter glow on the overlay.
  - Open and offline sensor handling: warns before arming, highlights affected zones, and offers a one-tap "Bypass & Arm" prompt.
  - Automatic zone, battery, and tamper discovery from Alarmo and Home Assistant's device/entity registries, with dismissable acknowledgment dialogs for critically low batteries (<10%) and disarmed tamper trips.
  - Blocking reconnection screen whenever Home Assistant is offline so stale alarm state is never shown.
  - Configurable Smart Home quick-control tab (select any lights, locks, covers, switches, scenes, or scripts from the Hub options).
  - Kid-friendly Panic button: optional visibility and requires a 2-second press-and-hold.
  - Monochrome Daydream mode configurable as `Off`, `All day`, `Night only` (custom hours), or `Follow sun` (dusk to dawn).
- Multi-panel & Crestron hardware integration (native discovery and configuration of panels):
  - Supports multiple panels and automated Home Assistant DHCP discovery, with automatic self-healing IP tracking to support DHCP-addressed panels.
  - Wakes and brightens panels during entry delay or triggered alarms, dims at night, reports Wi-Fi status on x70 panels when connected over wireless, and exposes `Brightness` (`number`) and `Screen` (`switch`) entities.
  - Crestron USB light bar (`TSW-*-LB`) support with configurable patterns in Home Assistant.
  - All panels boot straight into Home Assistant after a power outage.

## Supported Hardware

| Model Series | Supported | Notes |
| :--- | :--- | :--- |
| `TSW-560`, `TSW-760`, `TSW-1060` | ![Yes](https://img.shields.io/badge/Yes-16a34a?style=flat-square) | Update firmware to `v3.001.0026+` (Chromium 87). Uses the built-in `UserProject` boot-redirect `.ch5z` to auto-launch on reboot. |
| `TSW-570`, `TSW-770`, `TSW-1070` | ![Yes](https://img.shields.io/badge/Yes-16a34a?style=flat-square) | Modern Android/Chromium hardware; provisioned automatically from Home Assistant over SSH just like the x60 series (no hand-typing URLs or tokens). |
| `TSW-550`, `TSW-552`, `TSW-750` | ![No](https://img.shields.io/badge/No-dc2626?style=flat-square) | Legacy Windows Embedded / Smart Graphics firmware with no modern HTML5/Chromium browser. |
| `TSS-*` (e.g. `TSS-760`, `TSS-770`) | ![Manual](https://img.shields.io/badge/Manual-f59e0b?style=flat-square) | Supported with SSH display and `TSW-*-LB` lightbar control, but `UserProject` auto-deploy is blocked by scheduling firmware. Configuration is manual: set Application Mode to `EMS` in the panel's web UI and paste the panel link from Home Assistant into the `EMS` address field. |

Note on USB light bars (`TSW-760-LB` / `TSW-770-LB`): Crestron requires an 802.3at PoE+ switch port (with LLDP enabled so the panel negotiates PoE+) or a PoE+ injector to power both the touch screen and the attached light bar. When light bar support is enabled, the integration automatically sends `poeplus on` and `usbpower on` over SSH (rebooting the panel once if PoE+ was disabled) and drives the RGB channels via Crestron's reserved joins.

Note on other devices: Because each panel is just a dedicated web endpoint, you can also add any standard tablet (such as a 7-inch Android tablet or iPad running a kiosk browser) or desktop browser as a Panel entry - simply leave SSH disabled for that entry and open its panel URL.

## Installation

### Via HACS (Custom Repository)

1. Open HACS -> Integrations -> top-right menu -> Custom repositories.
2. Add this repository URL with category `Integration`.
3. Install `Alarmo Crestron Panel` and restart Home Assistant.

### Manual Installation

1. Copy `custom_components/alarmo_crestron_panel` into your Home Assistant `/config/custom_components/` directory.
2. Restart Home Assistant.

## Setup & Panel Provisioning

The recommended workflow is to enable SSH on each Crestron panel first so Home Assistant can handle provisioning, display brightness, standby, and light bar control for you. Make sure your Home Assistant server has a static IP address or a DHCP reservation on your router so the panels can always reconnect consistently.

1. In each Crestron panel's web setup UI, enable SSH and set an admin username/password (or SSH key).
2. In Home Assistant, go to Settings -> Devices & Services -> Add Integration -> `Alarmo Crestron Panel`.
3. Complete the Hub setup first: pick your `alarm_control_panel` entity (e.g. `alarm_control_panel.alarmo`), choose which entities appear in `Smart Home`, set your Daydream schedule, Panic button visibility, global brightness presets, and light bar patterns.
4. Add each Crestron panel (either via automatic DHCP discovery or by clicking `Add Integration` -> `Alarmo Crestron Panel` -> `Add Crestron TSW Panel`) and enter its SSH credentials.
5. For `TSW-*` panels, open the panel's device page in Home Assistant and press `Provision Boot Redirect`. Home Assistant uploads the `.ch5z` boot-redirect package over SFTP and configures `APPMODE DISABLE` and `BROWSERCACHE OFF` automatically - using your Home Assistant server's LAN IP address rather than `homeassistant.local` (older Android WebViews on `TSW-x60` do not reliably resolve `.local` mDNS).
   - For `TSS-*` panels (such as `TSS-760`), `UserProject` auto-deploy is not supported; instead, copy the panel URL from the panel's page in Home Assistant (`http://<HA_IP>:8123/alarmo-panel?panel=<panel_id>&token=<panel_token>`), open the panel's web UI (Settings -> Applications), set Application Mode to `EMS`, and paste that URL into the `EMS` address setting. SSH brightness, standby, and `TSW-*-LB` lightbar control still work automatically once configured.
6. If Home Assistant sits behind a reverse proxy (Nginx, Caddy, etc.), make sure `use_x_forwarded_for: true` and `trusted_proxies` are configured in `configuration.yaml` so self-healing DHCP IP tracking sees the panel's real LAN IP.

## Local UI Development (Browser Simulator)

You can test and customize the Vue 3 + TypeScript UI without a Home Assistant instance or physical Crestron panel:

```bash
npm install
npm run dev
```

When opened without `?panel=...&token=...` query parameters, the app runs against an in-browser Alarmo simulator (accessible via the top-right menu button) with toggles for open/offline/tamper sensors, low and critical batteries, PIN requirements, 3 vs. all modes, dark/light themes, Daydream preview, x70 Wi-Fi state, HA offline simulation, and `TSW-760` / `TSW-560` viewport frames.

To rebuild the production bundle into `custom_components/alarmo_crestron_panel/frontend/`:

```bash
npm run build
```

## License

MIT - see [LICENSE.md](LICENSE.md).
