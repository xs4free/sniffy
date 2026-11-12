# Sniffy v1 — Wiring

## Pinout Diagram
![Pinout diagram](images/pinout.svg)

The pin assignments are defined in `esphome/packages/board_esp32c3_supermini.yaml` and match the table below.

## Wiring Overview
![Wiring with splitters](images/wiring.svg)

The diagram above shows the complete wiring including the four home-made splitters for shared nets.

## Pin Assignments

| Function | Module Pin | ESP32-C3 SuperMini | Wire Colour (suggested) |
|----------|------------|-------------------|------------------------|
| **I²C Bus** ||||
| SDA | SDA (all sensors) | GPIO4 | Blue |
| SCL | SCL (all sensors) | GPIO5 | Green |
| **SCD40** ||||
| VCC | VCC | 3V3 (via splitter) | Red |
| GND | GND | GND (via splitter) | Black |
| **SHT40** ||||
| VCC | VCC | 3V3 (via splitter) | Red |
| GND | GND | GND (via splitter) | Black |
| **BH1750** ||||
| VCC | VCC | 3V3 (via splitter) | Red |
| GND | GND | GND (via splitter) | Black |
| **LD2410C** ||||
| VCC | VCC | 5V (direct from USB-C/ESP) | Red |
| GND | GND | GND (via splitter) | Black |
| TX | TX | GPIO20 (board RX) | Orange |
| RX | RX | GPIO21 (board TX) | Orange |
| **WeAct 2.13″ E-Paper** ||||
| VCC | VCC | 3V3 (via splitter) | Red |
| GND | GND | GND (via splitter) | Black |
| CLK | SCLK | GPIO6 | Purple |
| MOSI | SDA | GPIO7 | Purple |
| CS | CS | GPIO10 | Purple |
| DC | DC | GPIO3 | Purple |
| RST | RST | GPIO1 | Purple |
| BUSY | BUSY | GPIO0 | Purple |
| **Power** ||||
| USB-C 5V | USB-C | ESP32 USB-C port | Red |
| 3V3 | ESP 3V3 pin | → splitters | Red |
| GND | ESP GND pin | → splitters | Black |

## Shared Nets & Home-Made Splitters

Four shared nets fan out from the ESP32 to multiple sensors. Because the ESP32 has only one pin per net, we use **home-made splitters** made from male pin headers soldered together:

| Net | ESP32 Pin | Splitter Type | Outputs (to) | Note |
|-----|-----------|---------------|--------------|------|
| 3V3 | ESP 3V3 pin | 1→4 male header block | SCD40, SHT40, BH1750, Display | Add 470 µF cap near SCD40 |
| GND | ESP GND pin | 1→5 male header block | SCD40, SHT40, BH1750, Display, Radar | Star ground |
| SDA | GPIO4 | 1→3 male header block | SCD40, SHT40, BH1750 | I²C pull-ups on one board only |
| SCL | GPIO5 | 1→3 male header block | SCD40, SHT40, BH1750 | I²C pull-ups on one board only |

**Splitter construction**: Take a 1×N male header strip, cut it, and solder all pins together on the bottom side (or use a small perfboard). The input pin connects to the ESP32; the output pins go to the sensors. Keep wires ≥ 15 cm, bend radius ≥ 6 mm, nothing in front of the SCD40 or radar.

## Power Supply Notes

- **USB-C 5 V** enters the ESP32-C3 SuperMini via its USB-C port.
- The ESP32's on-board LDO generates 3.3 V for all 3.3 V sensors.
- The LD2410C radar runs directly from 5 V (VBUS) — it draws ~80 mA typical, 100 mA peak.
- **Bulk capacitors** (essential for 3.3 V rail stability during SCD40/EPD peaks):
  - 470 µF electrolytic/tantalum across 3V3 near the SCD40
  - 220 µF electrolytic across 5 V near the LD2410C
- The ESP32's 3.3 V LDO (~500 mA) is marginal at coincident peaks (Wi-Fi TX + SCD40 + EPD). The bulk caps absorb the peaks.

## I²C Pull-Ups

Many breakout boards already have 4.7 kΩ or 10 kΩ pull-ups on SDA/SCL. **Do not add more than needed** — combined pull-up resistance should be ≳ 2 kΩ. If multiple boards have pull-ups, the effective resistance drops; remove extras if the bus becomes unreliable.

## Cable Length & Routing

- Keep wires ~15 cm from ESP to sensors.
- Minimum bend radius 6 mm.
- Route wires behind the sensor boards, not in front of the SCD40 membrane or the radar lens.
- The display cable runs over the back of the module towards the left, then up/right to the ESP32.
- The SCD40's 4 wires go straight up through the divider notch.
- The radar's 5 wires exit towards the back cover.

## Verification Checklist

- [ ] All 3V3 pins measure 3.3 V under load
- [ ] All GND pins measure 0 V to USB-C shield
- [ ] I²C bus scans: 0x23 (BH1750), 0x44 (SHT40), 0x62 (SCD40)
- [ ] UART to LD2410C: 256000 baud, 8N1
- [ ] SPI to display: CLK/MOSI/CS/DC/RST/BUSY all toggle
- [ ] No shorts between 3V3, 5V, GND
- [ ] Pull-up resistance on SDA/SCL ≳ 2 kΩ
