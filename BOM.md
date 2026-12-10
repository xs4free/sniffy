# Bill of materials (v1)

Prices intentionally omitted. Links are search links – check current listings/revisions.

| Qty | Part | Notes | AliExpress | EU shop |
|---|---|---|---|---|
| 1 | ESP32-C3 SuperMini (Tenstar Robot) | Wi-Fi 4 + BLE 5, USB-C | [search](https://www.aliexpress.com/wholesale?SearchText=esp32-c3+supermini) | Tinytronics, Botnroll – search "ESP32-C3 SuperMini" |
| 1 | Sensirion SCD40 breakout | CO₂ (its T/RH are diagnostics only), I2C 0x62 | [search](https://www.aliexpress.com/wholesale?SearchText=scd40+module) | Tinytronics, Eckstein-Shop, Mouser/DigiKey (chip) |
| 1 | Sensirion SHT40 breakout, 4-pin, ≈ 13 × 10 mm | Main T / RH, I2C 0x44 | [search](https://www.aliexpress.com/wholesale?SearchText=sht40+module) | Tinytronics, Eckstein-Shop |
| 1 | HLK-LD2410C | 24 GHz presence, 5 V, 5-pin 2.54 mm header | [search](https://www.aliexpress.com/wholesale?SearchText=hlk-ld2410c) | Tinytronics, Reichelt |
| 1 | BH1750 (GY-302) | Light, I2C 0x23 | [search](https://www.aliexpress.com/wholesale?SearchText=bh1750+gy-302) | Tinytronics, Reichelt |
| 1 | WeAct 2.13″ e-paper module, black/white | 250×122, SPI, PCB 72×30 mm, 2×4 header | [search](https://www.aliexpress.com/wholesale?SearchText=weact+2.13+epaper) | Search "WeAct 2.13 e-paper" at EU resellers |
| 1 | Electrolytic/tantalum cap 470 µF, 6.3 V+ | 3V3 near SCD40 | | Reichelt, Conrad |
| 1 | Electrolytic cap 100–220 µF, 6.3 V+ | 5 V near LD2410 | | Reichelt, Conrad |
| 1 | Display cable: small white 8-pin connector → 8 female dupont (you have it) | WeAct 2.13″; its 2×4 pin header is not used |
| 1 | Male pin headers 2.54 mm: 2×8 for the ESP32-C3 (soldered to the board), others as supplied | ESP32 needs headers for dupont | | Reichelt, Conrad |
| ~25 | Female-female dupont jumper wires, 10–15 cm | max. ~20 mm connector housing; prefer short | | |
| 1 | USB-A→C cable | | | |
| 1 | 5 V USB charger (e.g. IKEA Sjöss) | ≥1 A | | IKEA |
| – | Filament ≈ 135 g: white PLA/PETG for shell/cover/divider, **PETG** for yoke, base and pins | | | |
| – | Thin black barrier (tape/paper) behind module LEDs; foam tape for the cover blade tips; 4 felt feet | | | |

## Carrier PCB version (v2, `hardware/pcb/`): bare board, everything through-hole
Order the bare PCB (Gerbers only, no assembly). Parts to buy yourself, in addition to the modules above (SCD40, SHT40, BH1750, LD2410C, WeAct e-paper, ESP32-C3 SuperMini):
| Qty | Part | Notes |
|---|---|---|
| 1 | 470 µF 10 V radial electrolytic, Ø8 mm, pitch 3.5 mm, ≤ 12 mm tall (Panasonic) | C1, 3V3 bulk, **mind the polarity** (+ on the square pad) |
| 1 | 220 µF 10 V radial electrolytic, Ø6.3 mm, pitch 2.5 mm, ≤ 12 mm tall (Panasonic) | C2, 5 V bulk |
| 3 | 100 nF 50 V ceramic, radial, pitch 2.5 mm, body ≤ Ø5 mm | C3, C5, C6 |
| 2 | 1×8 female header 2.54 mm, 8.5 mm tall | ESP32-C3 (J1, J2) |
| 4 | female header 2.54 mm: 2 × 1×4 and 2 × 1×5 | SCD40 (J3), SHT40 (J9), BH1750 (J4), LD2410C (J5) |
| 1 | 2×4 female header 2.54 mm | e-paper (J6) |
| 1 | 1×4 male header 2.54 mm | J7, optional I²C expansion |
| 1 | 1×3 male header 2.54 mm | J10, the two target-temperature buttons (optional for now) |
| 2 | Tactile push button 6 × 6 × 5 mm | on the button board (`hardware/pcb/sniffy-button/`), with 3 wires to J10 |
| 1 | Button board PCB 19.5 × 8 mm | `hardware/pcb/sniffy-button/fab/sniffy-button-gerbers.zip` (order it together with the carrier via panelization, or as a tiny separate order) |
| – | Male pin headers on the modules (ESP32: **component side**, plastic on the USB-C side) | all other modules as in v1 |
| 1 | USB-A→C cable with a straight plug (≈ 12 × 6.5 mm overmould) | goes into the ESP32 through the side wall |
Not fitted: R1, R2 (4.7 kΩ pull-ups, the breakouts have their own).
The v2 housing also needs `stl/sniffy2_disp_support.stl` (a printed support for the free end of the e-paper, ~1 g).
