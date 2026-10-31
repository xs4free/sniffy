# Wiring (v1, dupont) – ESP32-C3 SuperMini

⚠️ Pin numbers are a proposal – check your SuperMini's silkscreen. They live in `esphome/packages/board_esp32c3_supermini.yaml`.

| Module | Module pin | ESP32-H2 SuperMini |
|---|---|---|
| SCD40 | VCC / GND | 3V3 / GND |
| SCD40 | SDA / SCL | GPIO4 / GPIO5 |
| BH1750 | VCC / GND | 3V3 / GND |
| BH1750 | SDA / SCL, ADDR→GND | GPIO4 / GPIO5 |
| HLK-LD2410 | 5V / GND | 5V (VBUS) / GND |
| HLK-LD2410 | TX → | GPIO20 (RX) |
| HLK-LD2410 | RX ← | GPIO21 (TX) |
| WeAct 2.9″ | VCC / GND | 3V3 / GND |
| WeAct 2.9″ | SCK / DIN(MOSI) | GPIO6 / GPIO7 |
| WeAct 2.9″ | CS / D/C / RES / BUSY | GPIO10 / GPIO3 / GPIO1 / GPIO0 |

Notes
- Many SCD40/BH1750 breakouts already have I2C pull-ups; do not add more than needed (combined ≳ 2 kΩ).
- Add ~470 µF across 3V3 near the SCD40 and ~100–220 µF across 5 V near the LD2410.
- Powered via a USB-A→C cable if your board lacks CC resistors.
- LEDs: remove/mask the SuperMini power LED and user LED (GPIO8) and any LD2410 LED (Sniffy must be dark at night).
- Keep the SCD40 physically away from the regulator, ESP32 and radar module.
