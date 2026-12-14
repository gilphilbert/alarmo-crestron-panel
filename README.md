<p align="center">
  <img src="custom_components/alarmo_crestron_panel/brand/icon.png" alt="Alarmo Crestron Panel" width="128" />
</p>

# Alarmo Crestron Panel

A Home Assistant custom integration that provides a wall-panel interface for [Alarmo](https://github.com/nielsfaber/alarmo). It turns the PoE-powered Crestron 60 and 70-series (e.g. TSS-560, TSW-760 and TSW-770) touch screens into dedicated alarm keypads without needing a Crestron control processor.

Using a general purpose dashboard can end up exposing too much of Home Assistant to anyone walking past the front door. This project turns the wall unit into a dedicated alarm interface, with all configuration managed from Home Assistant and nothing on the panel itself. It does support basic entities, so you can use it to control lights near the door, for example.

| 7-inch Dark Theme (TSW-760) | 5-inch Light Theme (TSW-560) |
| :---: | :---: |
| ![7-inch Dark Theme](docs/screenshot-7inch-dark.png) | ![5-inch Light Theme](docs/screenshot-5inch-light.png) |

## Features

- Dedicated alarm panel that doesn't expose standard Home Assistant controls; everything is configured and controlled directly from Home Assistant
- Supports all Alarmo modes (`Away`, `Home`, `Night`, `Vacation`, `Custom`) based on what's enabled in Alarmo
- Dark and Light themes configurable globally with per-panel overrides
- Responsive layout that supports smaller (5") and larger (7/10" panels)
- Warns about open/live zones before arming, highlights affected zones, and offers a one-tap "Bypass & Arm" prompt
- View zones, including battery and tamper state from Alarmo and Home Assistant's device/entity registries
- Automatically reconnects to Home Assistant after power outages / reboots
- Configurable Smart Home quick-control tab (supports lights, locks, covers, switches, scenes, or scripts)
- Kid-friendly Panic button: show or hide per panel, and requires a 2-second press-and-hold to activate
- Monochrome "Daydream" mode when idle
- Supports multiple panels
- Automated discovery of Crestron hardware panels
- Panels wake automatically during entry delay or triggered alarms
- Crestron USB light bar support with configurable patterns in Home Assistant (SSH access required)
- All panels boot straight into Home Assistant after a power outage

## Supported Hardware

| Model Series | Supported | Notes |
| :--- | :--- | :--- |
| `TSW-560`, `TSW-760`, `TSW-1060` | ![Yes](https://img.shields.io/badge/Yes-16a34a?style=flat-square) | Update firmware to `v3.001.0026+` (Chromium 87). Uses the built-in `UserProject` boot-redirect `.ch5z` to auto-launch on reboot. |
| `TSW-570`, `TSW-770`, `TSW-1070` | ![Yes](https://img.shields.io/badge/Yes-16a34a?style=flat-square) | Modern Android/Chromium hardware; provisioned automatically from Home Assistant over SSH just like the x60 series (no hand-typing URLs or tokens). |
| `TSS-*` (e.g. `TSS-760`, `TSS-770`) | ![Manual](https://img.shields.io/badge/Manual-f59e0b?style=flat-square) | Supported with SSH display and `TSW-*-LB` lightbar control, but `UserProject` auto-deploy is blocked by scheduling firmware. Configuration is manual: set Application Mode to `EMS` in the panel's web UI and paste the panel link from Home Assistant into the `EMS` address field. |
| `TSW-550`, `TSW-552`, `TSW-750` | ![No](https://img.shields.io/badge/No-dc2626?style=flat-square) | Legacy Windows Embedded / Smart Graphics firmware with no modern HTML5/Chromium browser. |
| Android Tablet / iPad | ![Manual](https://img.shields.io/badge/Manual-f59e0b?style=flat-square) | Manual configuration requires the use of a kiosk-style browser for configuration |

Note on USB light bars: Crestron requires an 802.3at PoE+ switch port (with LLDP enabled), or a PoE+ injector, to power both the touch screen and the attached light bar. When light bar support is enabled, the integration automatically enables the lightbar over SSH (rebooting the panel once if PoE+ was disabled).

Note on other devices: Because each panel is just a dedicated web endpoint, you can also add any standard tablet (such as a 7-inch Android tablet or iPad running a kiosk browser) or desktop browser as a Panel entry - simply leave SSH disabled for that entry and open its panel URL.

## Installation

### Via HACS (Custom Repository)

1. Open HACS -> Integrations -> top-right menu -> Custom repositories
2. Add this repository URL with category `Integration`
3. Install `Alarmo Crestron Panel` and restart Home Assistant

### Manual Installation

1. Copy `custom_components/alarmo_crestron_panel` into your Home Assistant `/config/custom_components/` directory
2. Restart Home Assistant

## Setup & Panel Provisioning

While SSH isn't _required_ for basic functionality, the USB lightbar does require it, so you won't get it without. The on each Crestron panel first so Home Assistant can handle provisioning, display brightness, standby, and light bar control for you. Make sure your Home Assistant server has a static IP address or a DHCP reservation on your router so the panels can always reconnect consistently.

1. In Home Assistant, navigate to Settings > Devices & Services > Add Integration > Alarmo Crestron Panel
2. Pick defaults for the `alarm_control_panel` entity (e.g. `alarm_control_panel.alarmo`)
2. In each Crestron panel's setup UI, enable SSH and set an admin username/password (or SSH key)
 - To enter setup, hold five fingerson the panel for 10 seconds
4. Crestron panels should be automatically discovered in the Devices tab. Alternatively, manually add one by clicking Add Integration > Alarmo Crestron Panel > Add Crestron TSW Panel and enter its SSH credentials
5. For TSW- panels, open the panel's device page in Home Assistant and press "Provision Boot Redirect". Home Assistant uploads the a boot-redirect package over SSH and configures the panel automatically
   - For TSS- panels (such as `TSS-760`), auto-deploy is not supported as these panels support a limited feature set. Copy the URL from the panel's page in Home Assistant (`http://<HA_IP>:8123/alarmo-panel?panel=<panel_id>&token=<panel_token>`), open the panel's web UI (`http://<CRESTRON_PANEL_IP>`) navigate to Settings > Applications and set Application Mode to `EMS`. Paste the URL from Home Assistant into the EMS address setting. Brightness, standby, and lightbar control are managed via SSH and will work automatically once configured

Note: If Home Assistant sits behind a reverse proxy (Nginx, Caddy, etc.), make sure `use_x_forwarded_for: true` and `trusted_proxies` are configured in configuration.yaml so "self-healing" DHCP IP tracking sees the panel's real LAN IP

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
