# Sniffy v2 PCB – status: schematic and layout done (DRC clean, no SMD parts), pin orders to verify on paper, housing v2 done

Goal of v2: no dupont wires or home-made splitters. You order **one bare PCB** (2 layers, **no assembly: there is not a single SMD part on it**), solder every part yourself
(all through-hole) and plug in the same modules as v1. The cable goes into the **ESP32's own USB-C**, which points at the right side wall of the housing.

**Owner decisions:** architecture **A** (one carrier board), **no assembly service** (round 75: bare board only, cheaper), **SCD40 and SHT40 on thermally isolated tongues**
(milled slots), cable through the ESP32's USB-C (round 75).

**Circuit:** ESP32-C3 SuperMini in 2 × 8 sockets (J1, J2); sockets for the SCD40 breakout (J3), BH1750 (J4), LD2410C (J5), SHT40 (J9); a 2×4 socket for the e-paper's
own header (J6); an I²C expansion header in Qwiic order (J7); bulk and decoupling capacitors and optional I²C pull-ups (not fitted, the breakouts have their own).
**Power:** the ESP32's USB-C → its 5V pin → the `+5V` rail (LD2410C); 3V3 comes from the SuperMini's regulator. The same cable also flashes and updates the ESP32 (USB serial/JTAG), so nothing has to come out of the case.

| Ref | Part (all through-hole, standing on the front face, soldered from the back; the value is printed in the board's silkscreen and appears on the paper test) | Why |
|---|---|---|
| C1 | 470 µF 10 V radial electrolytic, Ø8 (pitch 3.5), ≤ 12 mm tall (Panasonic), **+ on the square pad** | 3V3 bulk (a Ø16 × 17 mm cap does not fit) |
| C2 | 220 µF 10 V radial electrolytic, Ø6.3 (pitch 2.5), ≤ 12 mm tall (Panasonic), + on the square pad | 5 V bulk at the radar (a Ø17 body does not fit next to C1) |
| C3, C5, C6 | 100 nF 50 V ceramic, radial, pitch 2.5 (Ø3.8 × 2.6 footprint, check the body of the one you buy) | decoupling at the SCD40 tongue, the BH1750 and the display socket |
| R1, R2 | 4.7 kΩ axial, mounted vertically, **not fitted** | I²C pull-ups (the breakouts have their own) |
| J1…J7, J9 | female 2.54 mm sockets (8.5 mm) as before; J7 is a male header | modules and expansion |

Same GPIOs as the v1 firmware (`esphome/packages/board_esp32c3_supermini.yaml`), so the firmware needs no change.

## USB-C: the ESP32's own port (round 75; replaces the carrier's own J8)
The earlier carrier USB-C (J8 with fuse and CC resistors, rounds 72–74) is gone: it was the only reason for SMD parts. Now the cable plugs straight into the SuperMini.
- **The SuperMini is fitted component side DOWN**, i.e. with the header soldered on the component side (plastic body on the same side as the USB-C and the antenna). Its USB-C then
  sits between the module and the carrier, pointing at the right wall, and the plug passes through the housing's side-wall notch (`docs/enclosure-v2.md`). The flat side with the header tails faces the front wall.
- Seen from the front this swaps the two header rows: **J1 is the bottom row, J2 the top row**, pin 1 stays at the USB end (right). The paper test shows it.
- **Power backwards through the 5V pin:** USB 5 V reaches the carrier through the SuperMini's 5 V pin (as in v1, where the radar got its 5 V from that pin). The radar needs 5 V and takes ≈ 100 mA; if your
  SuperMini has a Schottky diode in that path (some do) the radar sees ≈ 4.7 V; the LD2410C is specified for 5–12 V, so check that it works on your board.
- No fuse on the carrier: the cable/charger protects. Keep the **antenna keep-out** under the SuperMini's PCB antenna (both layers, no copper, tracks or vias); the antenna now faces the PCB across ≈ 8 mm of air.
- Flashing: first flash on the bench or through the same cable before closing the case; later updates go over the air or through the cable.

## Ordered: v1.0, 2026-12-11
**This is the revision that is being ordered** (bare board, no assembly). The file that goes to the fab is
`hardware/pcb/sniffy-carrier/fab/sniffy-carrier-gerbers.zip`, sha256 `b8152f591785acebe51014df2f7b9bea…`. Board data: **87.4 × 70.2 mm, 2 layers, 1.6 mm, HASL lead-free,
6 × Ø2.2 mounting holes, two 1 mm milled slots** around the SCD40/SHT40 tongues. Ask the fab to keep the slots (say so in the order notes; it is not an extra option).
Re-running `gen_pcb.py` routes the board again and therefore produces a *different* zip (the checksum above then no longer matches) - copy this zip aside before re-running the scripts.
Anything changed after this point is a **new revision**: bump the version, re-run `gen_pcb.py` and `export_fab.py`, and re-check the paper test.

## Silkscreen labels (round 92)
Every socket pin carries the module's own pin **name** on the board's silkscreen, so the board can be probed without the paper drawing: LD2410C `TX RX OUT GND VCC`, BH1750
`VCC GND SCL SDA ADDR`, SHT40 `VIN GND SCL SDA`, SCD40 `SDA SCL VCC GND`, ESP32 `5V GND 3V3 4 3 2 1 0` (J1) and `5 6 7 8 9 10 20 21` (J2), J10 `3V3 GND IO2 IO8 IO9`, and
the e-paper socket numbered `1…8` (its names are too long to sit between the pads; they are on the paper test and on the module itself). The capacitors show `C1 470uF`,
`C2 220uF`, `C3/C5/C6 100nF`. Pin 1 is always the square pad.
- **No label touches another one:** each label runs away from its row (rotated 90° beside a horizontal row, upright beside a vertical one), so it only occupies 0.8 mm of a
  2.54 mm pitch. KiCad's silk checks are part of the DRC run and must stay at zero — the current board passes `pcb drc` with 0 violations and 0 unconnected items.

## Layout (round 73): `gen_pcb.py`, `export_fab.py`
![front (the side facing the front wall: sockets)](../../docs/images/pcb-v2-layout-front.png)
![back (copper only; seen from behind, so mirrored)](../../docs/images/pcb-v2-layout-back.png)

88 × 70 mm, 2 layers, 1.6 mm, corner radius 3, 3 × Ø2.2 mounting holes. **Every part is through-hole on the front face; the back carries only copper and the solder joints** (no SMD, no assembly).
The SCD40 and SHT40 sockets sit on two 8 mm **tongues** (1 mm milled slots on both sides, 19 mm long): no copper pour there, so heat from the ESP32 side
can only travel through a few traces. A keep-out under the ESP32's PCB antenna (no copper, tracks or vias on either layer). The ESP32's own USB-C points at the right wall (z = 63.6, above the stand's pivot, so the plug never meets the stand arm when tilting).
Rules: tracks 0.25 mm (power 0.4), clearance 0.3 mm, vias 0.6/0.3, copper to edge 0.3 mm; GND pour on both layers.

```bash
python3 hardware/pcb/gen_schematic.py                       # schematic + pin map
KICAD_PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
$KICAD_PY hardware/pcb/gen_pcb.py                            # placement + Freerouting + GND pour; verifies every pad's net against the pin map
python3 hardware/pcb/export_fab.py                           # DRC (must be clean), Gerbers + drill zip, position file, 1:1 paper test
```
The router is [Freerouting](https://github.com/freerouting/freerouting) 2.x (headless). The macOS `.app` brings its own Java:
download the `.dmg` from the release page, copy `freerouting.app` to `~/tools/freerouting/` (or set `FREEROUTING=/path/to/freerouting.app/Contents/MacOS/freerouting`).
Result: **DRC 0 violations, 0 unconnected; 78 pads match the pin map.** Positions of all modules come from `hardware/freecad/build_housing.py` (front view, x right, z up).

### Paper test (do this before ordering)
Print `sniffy-carrier/fab/sniffy-carrier-paper-test.pdf` at **100 % / actual size** (A4). The drawing is the **FRONT side** of the board, and every part lives on that side
(the back has only copper and solder joints), so there is nothing to flip. Lay a module over its drawing with its **pins pointing DOWN into the holes**; which face is up depends
on the module (table below). Pin 1 of every socket is the square pad; every pad is labelled with its number and the module's pin name.

| Module | Which face is up (towards you) |
|---|---|
| LD2410C, BH1750, e-paper | component side up (antenna / sensor chip / glass towards you) |
| ESP32, SCD40, SHT40 | **plain side up** (component side towards the paper) |

The header pins must land in the holes AND the module's pin names must match the labels. If a label does not match your module, tell me which one: the orders are parameters
(`PARTS` / `SOCKETS`), one line to flip.

**Checked on your modules (rounds 76–90):** the LD2410C header is 3.6 mm from the LEFT corner measured to the **pad edge** (TX left) – confirmed, so the TX pin centre is 4.87 mm from the module's left edge; the whole forehead group moved 1.1 mm right in round 82, so pin 1 is at x = −37.33 and the module (x −42.2 … −20.2) sits 1.5 mm inside the board's left edge; the BH1750 reads VCC, GND, SCL, SDA, ADDR top to
bottom; the SHT40 VIN, GND, SCL, SDA; the SCD40 SDA, SCL, VCC, GND; the ESP32's power row (5V, GND, 3V3, 4, 3, 2, 1, 0) is the TOP row and the GPIO row (5…21) the bottom one,
both reading leftwards from the USB end. All socket pin orders in the schematic are now exactly that reading order, so the paper test and the silkscreen agree.
If a module still disagrees, tell me which pad: it is one line in `PARTS` / `SOCKETS`.

**Sockets and capacitors (rounds 77–78):**
- Sockets: **8.5 mm** (spec sheet; the model uses 8.5 + 2.9 mm header → the module PCB sits 11.4 mm in front of the carrier). Any 8.5–9 mm socket works; a taller one only moves that module 0.5 mm closer to the wall.
- C1 = **470 µF, Ø8 mm, pitch 3.5 mm, 11.5 mm tall** (CP_Radial_D8.0mm_P3.50mm), C2 = **220 µF, Ø6.3 mm, pitch 2.5 mm, 11.2 mm tall** (CP_Radial_D6.3mm_P2.50mm). Both are Panasonic-style radial caps and **fit**: 15.5 mm is available in front of the carrier, their tops end ≈ 4–4.5 mm behind the wall's inner face.
  Bigger bodies do not fit: a Ø16 mm 470 µF is 17 mm tall and would poke through the front wall; a Ø17 mm 220 µF does not fit next to C1.
- Headers to buy (all 2.54 mm, female unless stated): **2 × 1×8** (ESP32 J1/J2), **2 × 1×5** (BH1750 J4, LD2410C J5), **2 × 1×4 female** (SCD40 J3, SHT40 J9), **1 × 2×4** (e-paper J6), **1 × 1×4 male** for the optional I²C expansion (J7) and **1 × 1×3 male** for the buttons (J10). Nothing is "2 per sensor": the ESP32 needs two rows, every sensor one.
  Separately, every module needs its own **male** header soldered on (they usually come with the breakout; the e-paper needs a 2×4 male, the ESP32 two 1×8 male).

## Expansion header J10 (round 87)
The three ESP32-C3 pins that were left over, plus **3V3 and GND**, are on one **labelled 1×5 male header (J10)**, bottom middle of the board (x −8, z 11), so something can be added later without
touching the sockets:

| J10 pin | ESP32 pin | SuperMini header | Note |
|---|---|---|---|
| 1 | **3V3** | J1 pin 3 | 3.3 V from the SuperMini's regulator |
| 2 | GND | J1 pin 2 | |
| 3 | **GPIO2** | J1 pin 6 | strapping pin: pulled up, keep it high at boot |
| 4 | **GPIO8** | J2 pin 4 | has a pull-up through the on-board blue LED's resistor |
| 5 | **GPIO9** | J2 pin 5 | BOOT pin; low at reset = flash mode |

The silkscreen prints **3V3 / GND / IO2 / IO8 / IO9** next to the pads (see "Silkscreen labels") and the paper test repeats them, so there is no guessing. All five are routed (DRC 0/0); IO2 needed one hand-placed track, because J1 pin 6 is boxed in by the antenna keep-out.
- For buttons: GPIO8 and GPIO9 already have pull-ups, so a plain switch to GND works; add a 10 kΩ pull-up on GPIO2. Do **not** hold a button while powering up.
- The 2.54 mm pitch also takes a Dupont/JST housing if you prefer a plug over soldering.
- ESPHome example: `pin: {number: GPIO8, mode: INPUT, inverted: true}` with a `delayed_on: 20ms` filter.

## Direct-mount sensors instead of sockets? (decision pending, round 74; note: since round 75 the board has NO assembly at all, so this would bring it back)
Question: which sensors could PCBWay solder onto the board instead of plugging in the breakouts? Short answer: **three of the four sensor chips can be placed by machine,
but only two are worth it on this board.**

| Part | What PCBWay would place | Worth it? |
|---|---|---|
| **SHT40** | the chip itself (DFN-4, 1.5 × 1.5 × 0.5 mm, a few euros at most) + a 100 nF cap | **Yes.** Cheap, tiny, no socket, almost no thermal mass on its tongue. |
| **SCD40** | the chip itself (10.1 × 10.1 × 6.5 mm LGA-type, by far the most expensive part, roughly ten times the others; ask for the current price) | **Maybe.** It cannot be hand-soldered (pads under the package), so assembly is the only way without the breakout. It would stand in the front cavity like the module does. |
| **BH1750** | the chip (WSOF6I, 3.0 × 1.6 mm) + support parts | **No, not on this board.** On the socket stack the chip sits **3.6 mm** behind the outside of the wall (±48° view). Mounted on the PCB it would be **17.5 mm** behind it (view ±13° through the Ø5 hole). It would need a light pipe. |
| LD2410C | nothing (it is a module with a 5-pin header; only the *socket* is a through-hole part) | No |
| ESP32-C3 SuperMini | nothing (a module, not made for reflow). An ESP32-C3-MINI-1 module could be placed instead, but then the carrier needs its own USB data lines, boot/reset buttons and a 3V3 regulator: a different board. | No (later, maybe) |
| e-paper | nothing (the WeAct module has a 2×4 header; the bare panel needs an FPC connector and a boost converter) | No |
| 0603/0805/1206 passives, USB-C | already assembled | yes (current plan) |

Facts and limits:
- PCBWay offers SMT, through-hole and mixed assembly and states 0.25 mm fine pitch / 0201 passives / BGA 0.3 mm; **it does not list LGA or DFN explicitly**, so ask Service@pcbway.com about the SCD40 and SHT40 before relying on it
  ([capabilities page](https://www.pcbway.com/assembly-capabilities.html)).
- PCBWay shows the assembly price only after you upload Gerbers, BOM and position file; a third-party comparison (checked 4 Nov 2026) lists no separate setup or stencil fee for PCBWay (it is in the quote)
  and one sample quote of 2 boards with 20 unique parts at $29 (promotional) against $170.91 list ([Protoship](https://protoship.dev/compare/one-off-pcb-assembly)). For a handful of parts the **fixed fee and the parts
  handling dominate, not the number of chips.** Get a real quote with the two chips before deciding.
- A direct-mount board needs the breakout's support circuitry (decoupling, and for the SCD40 the datasheet land pattern) and removes the swap-out repairability of the sockets.
- You already own all the breakouts, so the sockets cost nothing extra now: **order this board first as it is, verify the paper test and the housing, and decide on direct-mounting SHT40 (and maybe SCD40) for the next revision** once the quote is known.
  Nothing in the housing blocks it: the two tongues are where those chips would go.

## ESP32 placement and the e-paper header (round 72)
- **ESP32 on the front side of the carrier, in the forehead strip** (right of the BH1750), long edge horizontal (22.5 × 18 mm; the strip is ≈ 21 mm tall, z 52.5–73.6). It then lies in the same plane as the other modules, so it adds no depth; the back of the carrier carries only copper. Its USB-C points at the right wall (see the USB-C section above).
- **Mirror rule for J6 (layout):** the pad numbers above are the module's own, seen from its back. On the carrier the socket is seen from the front, which mirrors it. With the module as built (header end towards −X) the left column of the socket gets the odd pads **7, 5, 3, 1 from top to bottom** and the right column 8, 6, 4, 2 (a standard footprint has 1, 3, 5, 7 top to bottom). Use a custom footprint with these pad numbers, or renumber, otherwise the display is wired upside down. If the module orientation (or `display_rotation`) changes, redo this.
- The module's 2×4 pads are on the same face as the white connector: solder the header with its plastic on that (back) face, pins pointing away.
- The module VCC jumpers (SB3/SB4/SB5): leave as delivered; we feed 3.3 V.

## Must be verified before ordering (from the real modules)
| Connector | Pin order used | Status |
|---|---|---|
| J4 BH1750 GY-302 | ADDR, SDA, SCL, GND, VCC | **verified** (owner's photo) |
| J6 WeAct 2.13″ **2×4 header** (replaces the cable) | pads 1…8 = BUSY, RES, D/C, CS, SCL, SDA, GND, VCC (same order as the white connector) | **verified** (owner's photo, round 72) |
| J9 SHT40 breakout | SDA, SCL, GND, VIN | silkscreen order from the owner's photo (`docs/measurements.md`); check the direction |
| J1/J2 ESP32-C3 SuperMini | power row: 5V, GND, 3V3, 4, 3, 2, 1, 0 / GPIO row: 5, 6, 7, 8, 9, 10, 20, 21 | **verified** on the paper test (round 77: power row on top, both rows leftwards from the USB end) |
| J3 SCD40 breakout | SDA, SCL, VCC, GND (read top to bottom in the front view) | **verified** on the paper test (round 77) |
| J5 HLK-LD2410C | TX, RX, OUT, GND, VCC, TX at the left end | **verified** (rounds 76/79: header 3.6 mm from the left corner, measured to the pad edge) |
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

Superseded by the layout section above: the ESP32 is now on the front in the forehead strip (D55), not behind the display on the back.

## Next steps
1. ~~Paper test and the pin orders~~ done (rounds 76–90, all five modules and the ESP32 rows verified). Still worth doing once you have the sockets in hand: measure a real socket + module stack (the housing assumes 8.5 + 2.9 mm).
2. ~~Housing around this board~~ done: [`docs/enclosure-v2.md`](../../docs/enclosure-v2.md) (`freecad/build_housing_v2.py`, reads `board_geometry.json`).
3. Order: `fab/sniffy-carrier-gerbers.zip` as a **bare board** at PCBWay (2 layers, 1.6 mm, HASL lead-free; say in the notes that the board has **milled slots** and that no assembly is wanted). Nothing else to upload:
   no BOM, no position file, no stencil. Buy the through-hole parts in the table above (470 µF and 220 µF radial electrolytics, 3 × 100 nF radial ceramic) and the 2.54 mm sockets.
