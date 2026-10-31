# Sniffy v2 PCB (JLCPCB) – status: schematic done, layout waits for decisions

Goal of v2: no dupont wires or home-made splitters. You order one PCB (JLCPCB, 2 layers), solder sockets and two
capacitors, and plug in the same modules as v1. DIY-friendly: only through-hole soldering, no SMD.

## Done and verified
![schematic](../../docs/images/pcb-v2-schematic.png)

| File | What |
|---|---|
| `gen_schematic.py` | **Source of truth**: pin map → KiCad 10 schematic (real library symbols and footprints) |
| `check_schematic.py` | Runs **KiCad's ERC** and compares the netlist KiCad extracts with the pin map, pin by pin; exports PDF + BOM |
| `sniffy-carrier/` | Generated KiCad project: `.kicad_sch`, `.kicad_pro`, `pinmap.json`, `sniffy-carrier.pdf`, `sniffy-carrier-bom.csv` |

```bash
python3 hardware/pcb/gen_schematic.py && python3 hardware/pcb/check_schematic.py
# -> ERC: 0 error(s), 0 warning(s) / 52 pins checked, 13 nets / RESULT: schematic OK
```
The checker was tested with injected faults (a swapped pin and a removed no-connect marker): both are caught.

**Circuit:** ESP32-C3 SuperMini in 2 × 8 sockets (J1, J2); sockets for the SCD40 breakout (J3), BH1750 (J4) and LD2410C (J5);
an 8-pin header for the display cable (J6); an I²C expansion header in Qwiic order (J7) for a later SHT40/SGP41;
470 µF on 3V3 (C1), 100 µF on 5 V (C2), 100 nF (C3); optional I²C pull-ups R1/R2 (not fitted, the breakouts have them).
Same GPIOs as the v1 firmware (`esphome/packages/board_esp32c3_supermini.yaml`), so the firmware needs no change.

## Must be verified before ordering (from the real modules)
| Connector | Pin order used | Status |
|---|---|---|
| J4 BH1750 GY-302 | ADDR, SDA, SCL, GND, VCC | **verified** (owner's photo) |
| J6 WeAct 2.13″ cable | BUSY, RES, D/C, CS, SCL, SDA, GND, VCC | **verified** (board silkscreen photo) |
| J1/J2 ESP32-C3 SuperMini | left: 5V, GND, 3V3, 4, 3, 2, 1, 0 / right: 5, 6, 7, 8, 9, 10, 20, 21 (component side, USB up) | ASSUMED (common Tenstar pinout) |
| J3 SCD40 breakout | VCC, GND, SCL, SDA | ASSUMED – differs between breakouts |
| J5 HLK-LD2410C | TX, RX, OUT, GND, VCC (5 V) | ASSUMED |
The v1 bring-up (dupont) is the cheapest way to confirm these. Change a pin in `PARTS` in `gen_schematic.py`, re-run both scripts.

## Decision needed before layout: the v2 housing architecture
The board's shape and connector positions depend on how the housing is arranged. In v1 the modules sit on three different
planes (radar, light sensor and display on the front wall, ESP32 on the side wall, SCD40 on the floor), so **one board cannot
simply replace the v1 wiring inside the v1 housing.**

| Option | Idea | + | − |
|---|---|---|---|
| **A. Carrier behind the display** (recommended) | One PCB parallel to the front wall, ~10 mm behind it. LD2410C and BH1750 plug into its **front** (facing the front wall, in the forehead strip); display cable to J6; ESP32 socketed on the **back**, USB-C at the bottom edge towards the rear exit; SCD40 on a **tail** of the board that reaches into the bottom chamber, thermally isolated by a milled slot (or on a 4-wire cable) | Same modules, through-hole only, very simple assembly, housing gets simpler (no rails/lips for 3 boards) | New housing v0.3; SCD40 thermal isolation must be designed carefully |
| B. Small hub board | A board that only replaces the splitters, cables to every module | Fits the v1 housing | Still many cables; little gain |
| C. All-SMD board | ESP32-C3 module, SCD40, BH1750 soldered by JLCPCB assembly; LD2410C stays a module | Smallest, cheapest in volume | Not DIY-friendly, RF/antenna layout, assembly costs, less repairable |

Questions for the owner:
1. A, B or C? (recommendation: **A**)
2. SCD40 on a slotted board tail, or off-board on a short cable in its chamber?
3. Through-hole only (DIY) or JLCPCB SMT assembly for the passives?
4. Confirm the three ASSUMED pin orders (after the v1 bring-up).

## Next steps after the decisions
Board outline from the housing v0.3 → placement → routing (2 layers, ground pour) → KiCad DRC → Gerbers, drill and position
files for JLCPCB (can be scripted with `kicad-cli pcb export gerbers/drill` and checked in CI like the CAD).
