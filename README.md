# 🐶 Sniffy

**An open-source, DIY-friendly room sensor that sniffs out stale air.**
CO₂ · temperature · humidity · light · presence — on an e-paper display and in Home Assistant, powered by a plain USB-C charger.

> **Status: pre-v1.** The ESPHome config compiles and a parametric FreeCAD housing (v0.2) is modelled and collision-checked; nothing is printed or field-tested yet. See the [project plan](docs/PROJECT_PLAN.md).

## Why
Know when a room needs ventilation, and let Home Assistant automate your heat-recovery ventilation (WTW/HRV). Presence data drives automations and occupancy stats.
Looks: minimal and white, inspired by the Aranet4 and IKEA Alpstuga, with a rear cable exit and a tilt/swivel stand so the radar can be aimed.

## Hardware
| Part | Function |
|---|---|
| ESP32-C3 SuperMini | MCU (Wi-Fi + BLE) |
| Sensirion SCD40 | CO₂ |
| Sensirion SHT40 | Main temperature and humidity (own compartment) |
| HLK-LD2410C | 24 GHz presence radar |
| BH1750 | Illuminance |
| WeAct 2.13″ e-paper (b/w, 250×122) | Local display |
| USB-C 5 V charger | Power (<1 W, any ≥1 A charger) |

Full list with sourcing: [BOM.md](BOM.md) · Wiring: [docs/wiring.md](docs/wiring.md)

## Features
- All values to Home Assistant over an **encrypted** ESPHome API
- Display shows CO₂ (large), temperature, humidity, CO₂ trend, presence (MDI icons) and weekday + date (or date/time, selectable); "connection lost" symbol
- Keeps measuring and displaying when Home Assistant is offline
- Local "ventilate" alert; thresholds and refresh behaviour adjustable from HA
- CO₂ trend arrow, humidity on the display; display pauses while the room is empty
- Calibrate temperature/light and tune the radar from Home Assistant; pressure compensation from an HA pressure entity
- Home Assistant **blueprint** to drive a WTW/HRV unit on CO₂ + presence ([docs](docs/home-assistant.md))
- **Smart e-paper refresh:** redraws only when a value changes enough to matter (defaults 0.2 °C, 25 ppm CO₂, 1 % humidity), for the clock (default: the date, once a day; optionally time every N minutes), when presence or Wi-Fi status changes, or when a cell flips in or out of alert; partial refreshes with a full one every 20 updates
- **Dark mode:** no refreshes below 1 lx (adjustable, can be switched off); redraws as soon as the lights come on
- **Alerts:** a cell (CO₂, temperature, humidity) is inverted, white on black, when its value leaves the healthy range; each cell can be switched on/off and its range set from Home Assistant (temperature is off by default)
- **Diagnostics:** total and daily display refresh counters
- **Bluetooth proxy** (passive) for Home Assistant, e.g. for room-level tracking with the [Bermuda BLE Trilateration](https://github.com/agittins/bermuda) integration
- No LEDs, no web server, no fallback AP, radar Bluetooth disabled

## References and credits
- [Airtile](https://github.com/dbkcode331/Airtile) (4.2″ e-paper air-quality monitor, ESPHome) is a **design reference** for the smart-refresh, dark-mode, alert-inversion and refresh-counter behaviour. It has no licence file, so no code was copied: Sniffy's logic is written from the behaviour described in its README (see [docs/REFERENCES.md](docs/REFERENCES.md)).
- [PixelFonts](https://github.com/mcer12/PixelFonts) (MIT) for the display fonts, [Material Design Icons](https://pictogrammers.com/) for the display icons.

## Quick start
```bash
git clone <this repo> && cd Sniffy/esphome
$EDITOR sniffy.yaml                        # name, room, altitude (pressure_entity is optional - see the comments there)
esphome run sniffy.yaml                    # first flash over USB
```
No `secrets.yaml` is needed: there are no Wi-Fi credentials or keys in the config (made-for-ESPHome). After the first boot, provision
Wi-Fi with **improv**: the ESPHome app (Bluetooth) or <https://web.esphome.io> over the USB cable. Later updates go over the air (OTA) or
through Home Assistant's "Firmware" entity.

After taking control in the ESPHome dashboard, enable the **API encryption key** (click the **Not encrypted** badge → *Enable encryption*) and optionally require encrypted OTA — step by step in [esphome/README.md](esphome/README.md#api-and-ota-encryption-after-taking-control). The published config itself stays free of secrets (made-for-ESPHome); `esphome/secrets.yaml.example` shows the keys.

Alternatively compile in the ESPHome Builder and flash the binary with <https://web.esphome.io>.

**Troubleshooting `esphome run`:** `Entity ID must have exactly one dot in it` means `pressure_entity` in `sniffy.yaml` is empty. Put a real
Home Assistant entity in hPa (e.g. `sensor.kantoor_pressure`), leave the harmless placeholder, or comment out the `pressure:` line under
`packages` to use only `altitude_m`.

## Housing (v0.2, not yet printed)
![Sniffy housing v0.2](docs/images/housing-front.png)

White shell + back cover that **snap together (no screws, no glue, re-openable)**, rear cable exit, chimney airflow, tilt/swivel stand with **10° click positions** or **wall bracket**, cable clip. **All 6 parts print without supports** (≈ 9 h total, verified with PrusaSlicer and a layer-by-layer check). Details: [docs/enclosure.md](docs/enclosure.md), source: [hardware/](hardware/).

## Repository layout
```
esphome/     ESPHome config (sniffy.yaml + packages/)
hardware/    FreeCAD housing (parametric script, .FCStd, STL), v2 PCB schematic (KiCad)
homeassistant/  blueprint for ventilation (WTW/HRV) control
docs/        Decisions log, project plan, wiring, enclosure brief, Home Assistant notes
BOM.md       Bill of materials with sourcing
```

## Roadmap
- **v1:** dupont-wired build, one white snap-fit housing (94 × 76 × 30 mm) with tilt/swivel stand
- **v2:** JLCPCB carrier PCB (schematic done and ERC-checked, layout after the housing decision – [hardware/pcb](hardware/pcb/README.md)), CO₂ smiley, refinements
- **Later:** 2.9″ and open-frame debug housings, pressure compensation, web installer

## CI and versions
- `esphome-ci.yml` compiles the firmware with the pinned ESPHome (`esphome/requirements.txt`); `cad.yml` builds the housing and runs all model and printability checks with the pinned FreeCAD (`hardware/freecad/freecad-version.txt`).
- **Dependabot (PR's worden automatisch gesquasht zodra de CI groen is en er geen conflicten zijn, zie `.github/workflows/dependabot-automerge.yml`)** opens weekly pull requests for GitHub Actions, ESPHome and the Python tool packages; a weekly workflow does the same for FreeCAD (conda-forge) after test-building with the new version. Each pull request runs the matching CI before you merge.

## Security
Per-device API encryption key (also encrypts OTA updates) in your own copy / `secrets.yaml` (never committed; the published config has no key by design — enable it after taking control, see [esphome/README.md](esphome/README.md#api-and-ota-encryption-after-taking-control)); Wi-Fi is provisioned with improv, no credentials stored. See [plan §9](docs/PROJECT_PLAN.md). Please report security issues privately through GitHub's security advisories.

## Contributing
Issues and ideas welcome on GitHub.

## Licence
[Apache-2.0](LICENSE) for firmware, CAD and docs (the engraved lettering uses the DejaVu Sans Bold font, free licence, see `hardware/freecad/fonts/`; the e-paper uses the MIT-licensed [PixelFonts](https://github.com/mcer12/PixelFonts) by mcer12, see `esphome/fonts/LICENSE-PixelFonts.txt`; the display icons are Material Design Icons by Pictogrammers, see `esphome/icons/LICENSE-MDI.txt`) (see [plan §10](docs/PROJECT_PLAN.md) for the open hardware-licence question).
