# Decision & feedback log

Single place that records **what was decided, by whom, and why**, plus the assumptions still to be verified.
Newest changes go at the bottom of the history; a decision that is replaced stays in the table as *superseded*.
Last updated: 2026-10-31

## Decisions
| ID | Decision | Status | Origin / rationale |
|---|---|---|---|
| D1 | MCU: **ESP32-C3 SuperMini** (Tenstar Robot), Wi-Fi 4 + BLE 5 | active | Owner: Wi-Fi coverage needed in the whole house; first choice ESP32-H2 (no Wi-Fi) dropped |
| D2 | Wiring v1 = **dupont** (headers + jumper wires, **no soldering of wires to the ESP32**); v2 = JLCPCB PCB | active | Owner. Soldering the ESP32 was my first suggestion and was rejected |
| D3 | CO₂: SCD40, ASC on, low-power periodic (30 s), manual calibration only via HA | active | Less self-heating; owner |
| D4 | Presence: **HLK-LD2410C** (5 pins, normal 2.54 mm pitch – owner) via ESPHome `ld2410`; module Bluetooth off | active | Primary use: HA automations + occupancy stats |
| D5 | Light: BH1750 behind the front wall, facing the room (away from a window) | active | Owner |
| D6 | Display: **WeAct 2.13″ b/w e-paper**, module PCB 72 × 30 mm, 2×4 header at the right edge, centred in height (owner measured) | active, supersedes the 2.9″ plan | Owner ordered the 2.13″ by mistake/choice; 2.9″ (296×128) dropped for now |
| D7 | No visible LEDs (Sniffy must be dark at night): mask/remove module LEDs, opaque inner barrier | active | Owner |
| D8 | Pressure: no BMP280 in v1; fixed altitude setting; HA pressure entity later | active | Benefit explained (≈ ±3–4 % CO₂ from weather) – plan §6 |
| D9 | Display content: CO₂ value, temperature, presence; no colour bands, no history; smiley in v2; connection-lost symbol | active | Owner |
| D10 | Display refresh: on meaningful change or on an interval; both adjustable from HA; never faster than 120 s | active | Owner; e-paper life |
| D11 | Keeps measuring and showing values when HA is offline; local "AIR ME!" threshold alert | active | Owner |
| D12 | Provisioning: compile with ESPHome, flash via USB (web.esphome.io), Wi-Fi from `secrets.yaml`; no captive portal, no fallback AP | active | Simplest; security |
| D13 | Security: encrypted API, OTA password, no web server, secrets git-ignored | active | Owner: security is an important topic |
| D14 | **Passive Bluetooth proxy** for Bermuda BLE trilateration (later) | active | Owner; passive = advertisements only |
| D15 | CAD: **FreeCAD** (parametric script), PLA or PETG, snap-fit, repairable, white, minimal | active | Owner |
| D16 | Housing form: desktop, cable exit at the rear, **tilt + swivel** stand, one housing for now (open-frame debug later) | active | Owner; Aranet4 / IKEA Alpstuga as look-and-feel reference |
| D17 | Layout: radar + light + ESP32 in a top "forehead" strip, display in the middle, SCD40 chamber at the bottom with chimney airflow | active | Radar cannot see through the e-paper; heat sources above the SCD40 |
| D18 | Pivot at centre-of-mass height + 1 mm arm preload for tilt friction | active | Stand analysis: original low pivot would have flopped under its own weight |
| D19 | ESP32 stands on its long edge against the right side wall, components towards the wall, dupont connectors pointing at the centre | active | Fits straight headers + dupont (16.5 mm stack); replaces the flat top-wall mount |
| D20 | Licence: single **Apache-2.0** for code, CAD, docs | active | Owner OK. Everything Presence One repo has no LICENSE file, nothing to follow; HA itself is Apache-2.0 |
| D21 | Repo layout: `esphome/ hardware/ docs/ BOM.md`; issues on GitHub; roadmap items added later | active | Owner |
| D22 | Validation: compare CO₂ with an Aranet4 (optional); goal: ventilation need + WTW/HRV automation in HA | active | Owner |
| D23 | v1 done = all values in HA, display shows at least CO₂, housing prints and assembles, 7-day stable | active | Owner |
| ~~D1a~~ | ~~MCU: ESP32-H2 SuperMini~~ | superseded by D1 | no Wi-Fi |
| ~~D6a~~ | ~~Display: WeAct 2.9″~~ | superseded by D6 | owner has the 2.13″ |
| ~~D2a~~ | ~~Solder wires directly to the ESP32-C3~~ | rejected (D2/D19) | owner does not want soldering |

## Assumptions to verify (not yet measured)
| Item | Assumption | Where it matters |
|---|---|---|
| WeAct 2.13″ panel | panel 59.2 × 29.2 × 1.05 at the **left** of the 72 × 30 PCB, active area 48.55 × 23.71 centred on the panel, PCB 1.6 mm | window size/position, module offset |
| Display header | 2 columns × 4 rows (5.08 × 10.16 mm) at ~4 mm from the right edge, **on the back of the PCB** pointing to the back cover | clearance to pivot boss and cover (if it is on the panel side, the design must change) |
| ESPHome display model | `2.13inv2` (250 × 122); alternatives `2.13inv3`, `2.13in-ttgo-b74` | first bring-up |
| ESP32-C3 SuperMini | 22.52 × 18, 2 × 8 header, 3.2 mm parts on the top side (≤16 mm wide), USB-C at one short end, LED on GPIO8 | mount, pins |
| LD2410C | 22 × 16, header on the back, 5 pins 2.54 mm | radar pocket |
| BH1750 / SCD40 breakouts | 18.5 × 13.9 and 26 × 18 | pockets |
| Masses | housing from volume at 1.24 g/cm³, electronics typical | pivot height, friction |
| PETG arm flex | E ≈ 2000 MPa, μ ≈ 0.35 | tilt friction margin ×3.7 – test and tune `arm_preload` |
| Front skins | 1.2 mm radar skin and 0.5 mm light skin work | radar range, lux calibration |

## History (what was asked → what changed)
1. **Initial grill** (32 questions) → scope, wiring plan, display/refresh/offline behaviour, security, CAD, licence, BOM, v1 definition (D2–D23 in first form).
2. **Round 2:** ESP32-H2 has no Wi-Fi and the Thread border router does not cover the house → switch to ESP32-C3 SuperMini (D1). Apache-2.0 confirmed (D20). Committed.
3. **Round 3:** add Bluetooth proxy for Bermuda (D14); remove ESP32-H2; start FreeCAD design → parametric housing v0.1 (D15–D17).
4. **Round 4:** owner asked about wires and stability → wiring/dupont check and stand analysis added to the script; pivot moved to the centre of mass, arm preload, depth +2 mm (D18).
5. **Round 5:** LD2410C is 2.54 mm (D4); ESP32 must use headers + dupont, no soldering (D2/D19); display is the **2.13″**, 72 × 30, header at the right edge middle (D6) → housing v0.2: 94 × 76 × 30 mm, ESP32 vertical on the right wall, display module offset so the window stays centred, firmware layout for 250 × 122; this log created.

## How this file is maintained
Every owner decision or correction is added here in the same commit as the change it causes. Risks live in `PROJECT_PLAN.md`, hardware details in `enclosure.md`.
