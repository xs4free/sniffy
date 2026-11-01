# Sniffy v2 PCB (JLCPCB) – status: schematic done (SMD passives with LCSC numbers), layout next

Goal of v2: no dupont wires or home-made splitters. You order one PCB from JLCPCB (2 layers) **with the small SMD parts
assembled by JLCPCB**, solder the module sockets yourself (through-hole), and plug in the same modules as v1.

**Owner decisions (round 30):** architecture **A** (carrier behind the display), **JLCPCB assembles the SMD passives**,
**SCD40 on a strip of the board** (thermally isolated by a milled slot).

## Done and verified
![schematic](../../docs/images/pcb-v2-schematic.png)

| File | What |
|---|---|
| `gen_schematic.py` | **Source of truth**: pin map → KiCad 10 schematic (real library symbols and footprints) |
| `check_schematic.py` | Runs **KiCad's ERC** and compares the netlist KiCad extracts with the pin map, pin by pin; exports PDF + BOM |
| `sniffy-carrier/` | Generated KiCad project: `.kicad_sch`, `.kicad_pro`, `pinmap.json`, `sniffy-carrier.pdf`, `sniffy-carrier-bom.csv` (all parts) and **`sniffy-carrier-jlcpcb-bom.csv`** (only what JLCPCB assembles: SMD with an LCSC number, not DNP) |

```bash
python3 hardware/pcb/gen_schematic.py && python3 hardware/pcb/check_schematic.py
# -> ERC: 0 error(s), 0 warning(s) / 58 pins checked, 13 nets / RESULT: schematic OK
```
The checker was tested with injected faults (a swapped pin and a removed no-connect marker): both are caught.

**Circuit:** ESP32-C3 SuperMini in 2 × 8 sockets (J1, J2); sockets for the SCD40 breakout (J3), BH1750 (J4) and LD2410C (J5);
an 8-pin header for the display cable (J6); an I²C expansion header in Qwiic order (J7) for a later SHT40/SGP41;
bulk and decoupling capacitors and optional I²C pull-ups (not fitted, the breakouts have their own):

| Ref | Part | LCSC | Why |
|---|---|---|---|
| C1, C4 | 100 µF 6.3 V X5R 1206 (Samsung CL31A107MQHNNNE) | C15008 | 3V3 bulk; MLCC loses capacity under DC bias, so two of them replace v1's 470 µF electrolytic |
| C2 | 22 µF 25 V X5R 0805 (CL21A226MAQNNNE) | C45783 | 5 V bulk at the radar; 25 V rating keeps the DC-bias loss small |
| C3, C5, C6 | 100 nF 50 V X7R 0603 (CC0603KRX7R9BB104) | C14663 | decoupling at the SCD40 strip, the BH1750 and the display header |
| R1, R2 | 4.7 kΩ 1 % 0603 (0603WAF4701T5E) | C23162 | I²C pull-ups, **DNP** |
LCSC numbers were looked up in the JLCPCB parts index (all in stock in the millions, Oct 2026); JLCPCB shows basic/extended
and price when you upload the BOM. Sockets and headers stay through-hole, hand-soldered (JLCPCB THT assembly is possible but costs extra).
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

## Architecture (decided: A)
One PCB parallel to the front wall, ~10 mm behind it:
- **front side** (facing the front wall): LD2410C and BH1750 in their sockets, in the "forehead" strip above the display, behind the thin radar skin and the light hole;
- display cable to J6;
- **back side**: ESP32-C3 SuperMini in its sockets, USB-C at the bottom edge towards the rear cable exit;
- **SCD40 strip**: a narrow tongue of the board reaching down into the SCD40 chamber, connected to the main board only by a thin
  bridge carrying the 4 SCD40 traces; a **milled slot** around it stops heat conducting from the ESP32/regulator area through the
  copper and FR4. No copper pour on the bridge, C3 on the strip next to J3.
The other options (B hub board, C all-SMD) are kept for reference: B gains little; C is smallest but not DIY-friendly.

Still open: the three ASSUMED pin orders (verify during the v1 bring-up) and the exact board outline, which comes from the
housing v0.3 (the housing gets simpler: no rails/lips for 3 separate boards, one board slot instead).

## Next steps
1. v1 bring-up on dupont: confirm the 3 ASSUMED pin orders (update `PARTS` if needed).
2. Housing v0.3 in FreeCAD around one board (board slot, SCD40 strip through the divider, USB-C at the bottom edge) → board outline.
3. Placement and routing (2 layers, ground pour, slot around the SCD40 strip) → KiCad DRC.
4. Gerbers, drill and **CPL/position** files + `sniffy-carrier-jlcpcb-bom.csv` for JLCPCB assembly; scriptable with `kicad-cli pcb export ...` and checkable in CI like the CAD.
