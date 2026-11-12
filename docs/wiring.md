# Wiring (v1, dupont) – ESP32-C3 SuperMini

⚠️ Pin numbers are a proposal – check your SuperMini's silkscreen. They live in `esphome/packages/board_esp32c3_supermini.yaml`.

| Module | Module pin | ESP32-C3 SuperMini |
|---|---|---|
| SCD40 | VCC / GND | 3V3 / GND |
| SCD40 | SDA / SCL | GPIO4 / GPIO5 |
| SHT40 | VCC / GND | 3V3 / GND |
| SHT40 | SDA / SCL | GPIO4 / GPIO5 (I2C 0x44) |
| BH1750 | VCC / GND | 3V3 / GND |
| BH1750 | SDA / SCL | GPIO4 / GPIO5 |
| BH1750 | ADDR | not connected (module default 0x23, as the ESPHome config assumes; confirm in the I2C scan) |
| HLK-LD2410C | 5V / GND | 5V (VBUS) / GND |
| HLK-LD2410C | TX → | GPIO20 (RX) |
| HLK-LD2410C | RX ← | GPIO21 (TX) |
| WeAct 2.13″ | VCC / GND | 3V3 / GND |
| WeAct 2.13″ | SCK / DIN(MOSI) | GPIO6 / GPIO7 |
| WeAct 2.13″ | CS / D/C / RES / BUSY | GPIO10 / GPIO3 / GPIO1 / GPIO0 |

Notes
- **Shared nets (3V3, GND, SDA, SCL)**: one male pin takes one dupont connector, so use home-made splitters (male headers soldered together, D24): GND 1→5 (radar, SCD40, BH1750, display + ESP32), 3V3 1→3, SDA 1→2, SCL 1→2. Insulate them (heat-shrink) and park them in the open space behind the display module, away from the SCD40 chamber.
- **ESP32-C3: solder 2×8 male headers to the board** (pins pointing away from the components), then plug dupont connectors on. The housing holds the board on its long edge with the pins facing the housing centre (see docs/enclosure.md).
- BH1750 (GY-302) header order, seen from the label side: ADDR, SDA, SCL, GND, VCC. Only 4 dupont wires are needed.
- LD2410C: 5 pins, 2.54 mm pitch → plain dupont. BH1750 and SCD40: dupont on their headers.
- WeAct 2.13″ white connector (8 pins, ≈ 2.0 mm pitch, JST-PH-like) pin order from the board silkscreen: 1 BUSY, 2 RES, 3 D/C, 4 CS, 5 SCL (=SCK), 6 SDA (=MOSI), 7 GND, 8 VCC. The board accepts 3.3–5 V (solder bridges SB3/SB4/SB5), I/O is 3.3 V.
- WeAct 2.13″: use the small white 8-pin connector with your cable (8 dupont ends); the 2×4 pin header stays unsoldered. Check the pin order on the module silkscreen/cable before connecting – the dupont ends go to the ESP32 pins listed above.
- Keep wires ~15 cm, ≥6 mm bend radius, nothing in front of the SCD40 or the radar.
- Many SCD40/BH1750 breakouts already have I2C pull-ups; do not add more than needed (combined ≳ 2 kΩ).
- Add ~470 µF across 3V3 near the SCD40 and ~100–220 µF across 5 V near the LD2410.
- Powered via a USB-A→C cable if your board lacks CC resistors.
- LEDs: remove/mask the SuperMini power LED and user LED (GPIO8) and any LD2410 LED (Sniffy must be dark at night).
- Keep the SCD40 physically away from the regulator, ESP32 and radar module.

## Pinout Diagram
![Pinout diagram](images/pinout.svg)

The pin assignments are defined in `esphome/packages/board_esp32c3_supermini.yaml` and match the table above.
