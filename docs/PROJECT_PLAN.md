# Sniffy – Project Plan

Status: **planning / pre-v1**. Items marked ⚠️ are risks or unverified assumptions that need bring-up testing.

> **TODO before ordering the v2 PCB: the paper test** (owner + assistant, planned together): print `hardware/pcb/sniffy-carrier/fab/sniffy-carrier-paper-test.pdf` at 100 % and check every module's pin order and orientation against it, then measure a real socket + module stack. See `docs/DECISIONS.md` O6 and `hardware/pcb/README.md`.

## 1. Goal
An open-source, DIY-friendly, USB-C-powered room sensor (bedroom, living room, office) built on ESPHome.
Primary use case: **decide if a room needs ventilation and automate a heat-recovery ventilation unit (WTW/HRV) via Home Assistant.**
Secondary: presence automations and occupancy statistics.

Design references (look & feel only): **Aranet4** (compact slab, number-first display) and **IKEA Alpstuga** (minimal, white, desktop, cable out the back).

## 2. Scope
| | v1 (MVP) | v2 | Later |
|---|---|---|---|
| Electronics | Dupont/perfboard wiring | JLCPCB PCB | BMP280, more variants |
| Firmware | ESPHome yaml, all sensors → HA, CO₂ on display | Smiley for CO₂ level, more local logic | Web installer on GitHub Pages |
| Enclosure | One white PLA/PETG housing for the WeAct 2.13″, snap-fit, tilt/swivel stand | Refinements from field use | 2.9″ variant, open-frame debug variant |
| Docs | README, plan, BOM, wiring | Assembly guide with photos | Contribution guide, issue templates |

**v1 definition of done:** all sensor values reach Home Assistant, display shows at least the CO₂ value, device keeps measuring/displaying with HA offline, housing prints and assembles with snap-fits, stable for 7 days.

Non-goals (v1): battery operation, history graph on device (Home Assistant's job), colour bands/LEDs, PM2.5/VOC.

## 3. Decisions
All decisions, owner feedback, superseded choices and unverified assumptions are tracked in **[`DECISIONS.md`](DECISIONS.md)** (single source of truth).

## 4. Decision R1 – MCU / connectivity (resolved: ESP32-C3, Wi-Fi)
v1 uses the ESP32-C3 SuperMini (Wi-Fi 4 + BLE 5). The ESP32-H2 was considered and dropped: it has no Wi-Fi and would depend on Thread border-router coverage.

**Bluetooth proxy (D14):** Sniffy runs a *passive* ESPHome Bluetooth proxy so Home Assistant can use it for room-level presence, e.g. the Bermuda BLE Trilateration integration (later). Passive = advertisements only; no GATT connections via Sniffy. Caveat (R10): the C3 has one radio shared by Wi-Fi and BLE, so continuous scanning can hurt Wi-Fi stability and adds to power; flash use rises to ~73 %.

C3-specific watch-outs: ⚠️ some C3 SuperMini boards have a weak PCB antenna and drop Wi-Fi at full TX power (try `output_power: 8.5dB`, keep antenna away from metal/the radar module); Wi-Fi TX bursts (~300 mA) add to the 3.3 V peak load.

Other risks:
| ID | Risk | Mitigation |
|---|---|---|
| R2 | SCD40 temp/humidity skewed by self-heating | Thermal compartment + chimney airflow, low-power mode, `temperature_offset` calibrated vs. reference |
| R3 | SuperMini may lack CC resistors → no power from USB-C↔USB-C PD chargers | Use USB-A→C cable, or verify 5.1 kΩ on CC1/CC2 |
| R4 | Pinout/silkscreen differs between SuperMini clones; on-board LED (GPIO8) and BOOT (GPIO9) are strapping pins | Verify pins in §5 against your board before wiring |
| R5 | WeAct 2.13″ ESPHome model string/driver mismatch | Resolved: `epaper_spi` model `Waveshare-2.13in-v3` (was `waveshare_epaper` `2.13inv2`; that component is deprecated) |
| R9 | C3 Wi-Fi drops (weak antenna) | Lower TX power, antenna placement, test in each room |
| R11 | Shared nets (3V3, GND, SDA/SCL) cannot share ESP pins with dupont | Splitter cables or a small hub board; see DECISIONS O1 |
| R12 | Closed SCD40 chamber may exchange air slowly (slow CO₂ response) | Check response time against the Aranet4 in the 48 h test; side slots already added, more rows possible |
| R10 | Wi-Fi + BLE share one radio on the C3 | Scan window reduced to 300/320 ms (ESPHome warned about 1100 ms); test with proxy on/off; fall back to an ESP32-S3/C6 or a dedicated proxy if needed |
| R6 | Radar sees through the wall (and through housing walls) | Tilt/swivel, tune gates/distance in HA |
| R7 | White PLA is translucent → module LEDs glow | Remove/mask LEDs, inner light barrier |
| R8 | 3.3 V rail dips on SCD40/EPD peaks | Bulk caps (§5), measure |

## 5. Hardware
### Bill of electronics
See [`../BOM.md`](../BOM.md).

### Power budget (estimates – measure in bring-up)
| Part | Rail | Typical | Peak |
|---|---|---|---|
| HLK-LD2410C | 5 V | ~80 mA | ~100 mA |
| ESP32-C3 (Wi-Fi, power-save) | 3.3 V | ~40–80 mA | ~300+ mA TX bursts |
| SCD40 (low-power periodic) | 3.3 V | ~3–5 mA avg | ~200 mA short peaks |
| WeAct e-paper | 3.3 V | ~0 idle | ~30 mA for 2–3 s |
| BH1750 | 3.3 V | 0.1 mA | – |
| **Total at 5 V input** | | **~150–220 mA (~1 W)** | **~500–600 mA if bursts coincide** |

Conclusion: any 5 V / ≥1 A supply works (IKEA Sjöss is far more than enough). The SuperMini 3.3 V LDO (commonly ~500 mA) is **marginal at coincident peaks** (Wi-Fi TX + SCD40 + e-paper), so add **~470 µF** (min. 220 µF) across 3V3 close to the SCD40 and **~100–220 µF** across 5 V for the LD2410. Internal heat ≈ 0.5–1 W → drives the airflow requirement.

### Proposed pin map – ESP32-C3 SuperMini (⚠️ verify against your board)
Avoids strapping pins GPIO2/8/9 (GPIO8 = on-board LED, GPIO9 = BOOT) and USB GPIO18/19. Logger uses USB-Serial-JTAG so UART0 pins are free. Defined in `esphome/packages/board_esp32c3_supermini.yaml`.

| Function | Pin |
|---|---|
| I2C SDA / SCL (SCD40 0x62, BH1750 0x23) | GPIO4 / GPIO5 |
| LD2410 UART: board TX→LD2410 RX / board RX←LD2410 TX (256000 baud) | GPIO21 / GPIO20 |
| E-paper SCLK / MOSI | GPIO6 / GPIO7 |
| E-paper CS / DC / RST / BUSY | GPIO10 / GPIO3 / GPIO1 / GPIO0 |
Power: LD2410 → 5 V; everything else → 3V3. Details in [`wiring.md`](wiring.md).

## 6. Pressure compensation (Q12 explained)
The SCD40's NDIR CO₂ reading depends on ambient pressure (~0.13 % of reading per hPa). Weather swings of ±20–30 hPa mean roughly **±3–4 % error (≈ ±30–40 ppm at 1000 ppm)**; altitude matters more (≈ 12 hPa ≈ 1.5 % per 100 m, handled by the fixed altitude setting); the SCD40's own accuracy spec is already about ±(40 ppm + 5 %). For ventilation control that is negligible, so v1 uses a fixed **altitude setting** (`altitude_m` substitution). Cheap upgrade without hardware: feed a Home Assistant weather-pressure entity into the SCD40's `ambient_pressure_compensation_source`. A BMP280 (pressure only) is the only sensor that would make sense; a BME280 adds humidity/temperature that would be wrong inside a warm housing. Not needed.

## 7. Firmware
- Layout: `esphome/sniffy.yaml` + `esphome/packages/{board,connectivity,base,sensors,presence,display}`.
- Exposed to HA: CO₂, temperature, humidity, illuminance, presence (+moving/still, distances), uptime, restart, CO₂-high flag; config entities for refresh delta/interval and CO₂ alert level; hidden by default: CO₂ forced calibration, factory reset.
- **Offline behaviour:** `api.reboot_timeout: 0s` and `wifi.reboot_timeout: 0s` (the defaults reboot after 15 min without HA or Wi-Fi). `safe_mode` gives an OTA-only recovery boot after repeated crashes. Display keeps updating; a crossed-circle symbol shows connection lost.
- **Display refresh:** a "warming up..." screen right after boot, the first value immediately, then redraw when |ΔCO₂| ≥ delta (default 50 ppm), presence changes, connection changes, or max interval (default 10 min) passes; never faster than 120 s; periodic full refresh against ghosting.
- **Local logic:** `CO₂ high` threshold (HA-adjustable) shows "AIR ME!" on the display even without HA.
- **ASC:** on. Needs ~400 ppm air at least once a week (ventilated bedroom normally ok). Manual forced calibration only via HA, outdoors.
- **Display:** CO₂ (large) with a trend arrow (↑ ↓ →, from the CO₂ trend over 10 min), temperature, humidity, presence; optionally paused while the room is empty.
- **Calibration from HA:** temperature offset (humidity corrected with it), illuminance factor; pressure compensation from an HA pressure entity (`pressure_entity`).
- **Radar tuning from HA** (`radar_tuning.yaml`) and **diagnostics** (`diagnostics.yaml`): Wi-Fi signal, chip temperature, reset reason, version.
- **HA blueprint** for the WTW/HRV automation: `homeassistant/blueprints/automation/sniffy_ventilation.yaml`.
- v2: smiley for CO₂ level.

## 8. Enclosure
Full brief in [`enclosure.md`](enclosure.md). Summary: white, minimal, desktop, cable out the rear; snap-fit, repairable; all parts print without supports; **tilt + swivel stand** to aim the radar; chimney airflow with the SCD40 at the intake and heat sources above/behind a wall; ~1.5–2 mm plastic radar window; BH1750 light window; no visible LEDs; FreeCAD, parametric.

## 9. Security
- API encryption key per device via `!secret`; **OTA uploads use the same key (Noise encryption, ESPHome's recommendation; no OTA password)**; `secrets.yaml` git-ignored, `secrets.yaml.example` committed.
- No `web_server`, no captive portal, no fallback AP.
- LD2410 Bluetooth switched off (`restore_mode: ALWAYS_OFF`); factory defaults of that module are otherwise weak.
- Wi-Fi credentials are secrets.
- Bluetooth proxy is passive (`active: false`); scan window 300 ms / interval 320 ms so Wi-Fi is not starved on the C3's shared radio.
- CI validates the config with dummy secrets; pin the ESPHome version when releasing.
- Later: ESP32-C3 flash encryption/secure boot (evaluate), signed releases.
- Repo hygiene: no credentials, SSIDs, serials or personal data in any committed file or photo.

## 10. Licence
Single licence for simplicity: **Apache-2.0** (`LICENSE`), covering firmware, CAD and docs.
- Home Assistant itself is Apache-2.0; ESPHome is MIT/GPLv3 (components). Everything Presence One: the repository currently has no LICENSE file I could find, so there is nothing to follow; re-check before release.
- Caveat: Apache-2.0 is a software licence. If you later want hardware-specific terms (patent/hardware definitions), CERN-OHL-P-2.0 (permissive) or CERN-OHL-S-2.0 (share-alike) for `hardware/` are the usual choices. Open decision; changing early is cheap.

## 11. Validation & test plan
1. Bring-up: each sensor alone, then combined; 24 h soak.
2. Connectivity: HA offline for 1 h → display/local alert still run; HA back → entities recover. Router reboot test.
3. CO₂: side-by-side with Aranet4 (optional) for 48 h, log offset/gain. Fresh-air check ≈ 420 ppm.
4. Temperature/humidity: compare against a reference with housing closed; set `temp_offset`.
5. Radar: test through the housing wall at several tilt angles; tune gates/ distance.
6. E-paper: count refreshes/day, check ghosting after a week.
7. Power: measure peaks on 5 V and 3.3 V; check brown-outs.

## 12. Milestones
| M | Deliverable |
|---|---|
| M0 | Repo, plan, README, BOM, ESPHome skeleton (this commit) |
| M1 | **Bring-up spike:** C3 + Wi-Fi + SCD40 + display (find correct display model) |
| M2 | All sensors on dupont/perfboard, firmware v0.1, HA entities verified |
| M3 | FreeCAD housing v0.2 modelled ✅, **support-free printability verified ✅** (PrusaSlicer + `check_printability.py`); printed + fit-checked: todo; airflow/thermal test |
| M4 | v1.0: housing v1, calibrated offsets, docs with photos, 7-day stability |
| M5 | v2: JLCPCB PCB (schematic ✅ ERC-clean; layout after housing decision, `hardware/pcb/`), CO₂ smiley, refinements |

## 13. WTW/HRV automation idea (HA)
Use hysteresis and presence: CO₂ > ~900 ppm for 5 min **or** presence + CO₂ > ~800 → boost; CO₂ < ~700 for 10 min and no presence → normal. See [`home-assistant.md`](home-assistant.md).

## 14. Open questions
1. ~~WeAct panel revision / ESPHome model string (see §4 R5)~~ resolved: `epaper_spi` with model `Waveshare-2.13in-v3`.
2. C3 SuperMini pin labels and LED/antenna behaviour on your exact board.
3. Hinge: friction pivot yoke with separate pins (current) vs. ball joint.
4. Open hardware licence for `hardware/` later (Apache-2.0 confirmed for now).
