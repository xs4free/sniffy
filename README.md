# 🐶 Sniffy

**An open-source, DIY-friendly room sensor that sniffs out stale air.**
CO₂ · temperature · humidity · light · presence — on an e-paper display and in Home Assistant, powered by a plain USB-C charger.

> **Status: planning / pre-v1.** The ESPHome config compiles; hardware is not yet built or field-tested. See the [project plan](docs/PROJECT_PLAN.md).

## Why
Know when a room needs ventilation, and let Home Assistant automate your heat-recovery ventilation (WTW/HRV). Presence data drives automations and occupancy stats.
Looks: minimal and white, inspired by the Aranet4 and IKEA Alpstuga, with a rear cable exit and a tilt/swivel stand so the radar can be aimed.

## Hardware
| Part | Function |
|---|---|
| ESP32-C3 SuperMini | MCU (Wi-Fi + BLE) |
| Sensirion SCD40 | CO₂, temperature, humidity |
| HLK-LD2410 | 24 GHz presence radar |
| BH1750 | Illuminance |
| WeAct 2.9″ e-paper (b/w) | Local display |
| USB-C 5 V charger | Power (<1 W, any ≥1 A charger) |

Full list with sourcing: [BOM.md](BOM.md) · Wiring: [docs/wiring.md](docs/wiring.md)

> The ESP32-H2 (Thread only, no Wi-Fi) and Thread connectivity are kept as an optional, hardware-untested alternative — see [plan §4](docs/PROJECT_PLAN.md).

## Features
- All values to Home Assistant over an **encrypted** ESPHome API
- Display shows CO₂ (large), temperature and presence; "connection lost" symbol
- Keeps measuring and displaying when Home Assistant is offline
- Local "ventilate" alert; thresholds and refresh behaviour adjustable from HA
- E-paper refreshes on meaningful change or on an interval (not every reading)
- No LEDs, no web server, no fallback AP, radar Bluetooth disabled

## Quick start
```bash
git clone <this repo> && cd Sniffy/esphome
cp secrets.yaml.example secrets.yaml      # fill in API key, OTA password, Wi-Fi
$EDITOR sniffy.yaml                        # name, room, altitude
esphome run sniffy.yaml                    # first flash via USB, then OTA
```
Alternatively compile in the ESPHome Builder and flash the binary with <https://web.esphome.io>.

## Repository layout
```
esphome/     ESPHome config (sniffy.yaml + packages/)
hardware/    FreeCAD source + STL (planned)
docs/        Project plan, wiring, enclosure brief, Home Assistant notes
BOM.md       Bill of materials with sourcing
```

## Roadmap
- **v1:** dupont-wired build, one white snap-fit housing (2.9″) with tilt/swivel stand
- **v2:** JLCPCB PCB, CO₂ smiley, refinements
- **Later:** 2.13″ and open-frame debug housings, pressure compensation, web installer

## Security
Per-device API key and OTA password via `secrets.yaml` (never committed). See [plan §9](docs/PROJECT_PLAN.md). Please report security issues privately through GitHub's security advisories.

## Contributing
Issues and ideas welcome on GitHub.

## Licence
[Apache-2.0](LICENSE) for firmware, CAD and docs (see [plan §10](docs/PROJECT_PLAN.md) for the open hardware-licence question).
