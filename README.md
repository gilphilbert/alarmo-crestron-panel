<p align="center">
  <img src="custom_components/alarmo_crestron_panel/brand/icon.png" alt="Alarmo Crestron Panel" width="128" />
</p>

# Alarmo Crestron Panel

This is a touch interface for the exellent [Alarmo](https://github.com/nielsfaber/alarmo) for Home Assistant. I wanted to build an interface for my alarm system that operated as a true alarm interface, rather than a Home Assistant dashboard. As a true alarm system, the interface should be tamper-resistant, independant of the actual alarm system and not allow any intruder access to your smart home system. The Crestron 60 and 70-series touch screens are ideal for this as they are natively locked down, can be configured as a true end-point, have speakers and an optional lightbar for visual feedback. They can be powered over PoE if you're wired and the newer 70-series can also be wifi connected.

All configuration is handled through Home Assistant, so there's no settings or menu on the panel itself.

| 7-inch Dark Theme (TSW-760) | 5-inch Light Theme (TSW-560) |
| :---: | :---: |
| ![7-inch Dark Theme](docs/screenshot-7inch-dark.png) | ![5-inch Light Theme](docs/screenshot-5inch-light.png) |

## Features

- No on-panel settings or menu - everything is configured and controlled directly from Home Assistant
- Automated discovery of Crestron hardware panels
- 1-click deployment (for TSW models, TSS models require a single manual setting)
- Supports all Alarmo modes and Areas
- Dark and light themes
- Responsive layout that supports smaller (5") and larger (7/10" panels)
- Allows bypass for open sensors
- Audio feedback for entry, exit, arm and disarm
- Supports the LED lightbar when installed
- View sensors status, including battery and tamper state
- Automatically reconnects after power outages / reboots
- Panels are automatically updated with the core integration
- Configurable Smart Home quick-control tab (supports lights, locks, covers, switches, scenes, and scripts)
- Panic button (can be disabled per panel, and requires a 2-second press-and-hold to activate for kid-friendly use)
- Monochrome "Daydream" mode when idle
- Supports multiple panels

## Supported Models
| Model Series | Supported | Notes |
| :--- | :--- | :--- |
| `TSW-560`, `TSW-760`, `TSW-1060` | ✓ | Update firmware to `v3.001.0026+` (Chromium 87) |
| `TSW-570`, `TSW-770`, `TSW-1070` | ✓ | Update to latest firmware |
| `TSS-*` (e.g. `TSS-760`, `TSS-770`) | ✓ | Auto-deploy is blocked by scheduling firmware, initial configuration is manual |
| `TSW-550`, `TSW-552`, `TSW-750` | ❌ | Legacy firmware doesn't support HTML5 browser |
| Android Tablet / iPad | ✓ | Manual configuration; requires the use of a kiosk-style browser. Not as secure as Crestron panels |

> [!TIP] USB light bars
> Crestron requires an 802.3at PoE+ switch port with LLDP enabled or a PoE+ injector to power both the touch screen and the attached light bar. The integration automatically enables the lightbar over SSH (rebooting the panel once if PoE+ needs to be enabled).

Because each panel is just a dedicated web endpoint, you can also add any standard tablet (such as a 7-inch Android tablet or iPad running a kiosk browser) or desktop browser as a Panel entry - simply leave SSH disabled for that entry and open its panel URL.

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
