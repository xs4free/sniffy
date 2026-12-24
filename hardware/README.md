# Hardware

| Path | Content |
|---|---|
| `freecad/build_housing.py` | **Source of truth.** Parametric FreeCAD script (parameters at the top) that builds all parts, runs fit/interference checks and exports STL |
| `freecad/sniffy_housing.FCStd` | Generated FreeCAD document: assembled view + component mock-ups (`MOCK_*`) + `Parameters` sheet |
| `stl/` | Generated print files, already in print orientation |

| `freecad/build_jig.py` | **Solder jig** for the pin sockets: one printed plate with a pocket per socket at its exact position, so all 51 socket pins are in the PCB's holes at once (see below) |
| `freecad/build_housing_v2.py` | **Housing v2** around the carrier PCB (no dupont wires). Reads `pcb/sniffy-carrier/board_geometry.json`; reuses the v0.2 stand. See [`../docs/enclosure-v2.md`](../docs/enclosure-v2.md) |
| `pcb/` | Carrier PCB (KiCad 10): schematic, layout, Freerouting, DRC, Gerber export. See [`pcb/README.md`](pcb/README.md) |

## Rebuild
```bash
cd hardware/freecad
/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_housing.py   # macOS; or: freecadcmd build_housing.py
```
The script prints a report (including `SLIDE-IN` path checks for the boards and the divider): volumes, **interference of every component mock-up and dupont connector stack with the housing (must be 0)**, the clear tilt range and the stand stability (centre of mass, friction margin).
Keep `pivot_z` equal to the centre-of-mass height printed in the STABILITY report.
Edit the `P = dict(...)` block (e.g. after measuring your parts), re-run, re-print.

> The `.FCStd` contains plain `Part::Feature` solids, not a feature tree. Change dimensions in the script, not in the GUI.
> The `Parameters` sheet only documents the values used.

### Housing v2 (around the carrier PCB)
```bash
cd hardware/freecad
/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_housing_v2.py     # needs ../pcb/sniffy-carrier/board_geometry.json (run pcb/gen_pcb.py first if the PCB changed)
```
It writes `stl/sniffy2_front_shell.stl` and `stl/sniffy2_back_cover.stl` and prints the checks (interference, slide-in, plug/tilt, gaps). The stand, pivot pins, wall bracket and
cable clip are the v0.2 ones (run `build_housing.py` once to create them). Images: `SNIFFY_PREVIEW_DIR=/tmp/prev2 freecadcmd build_housing_v2.py`, then `python3 tools/render_docs_v2.py /tmp/prev2`.

## Solder jig (`build_jig.py`)
![solder jig](../docs/images/solder-jig.png)

```bash
cd hardware/freecad && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_jig.py   # -> ../stl/sniffy_solder_jig.stl
```
A 92.4 × 79.5 × 10.1 mm plate (5 mm margin, 1.6 mm floor, windows cut out of the free areas) with **9 pockets**, each at the socket's
own position and orientation (from `hardware/pcb/sniffy-carrier/board_geometry.json`):
- the **female sockets** J1, J2, J3, J4, J5, J6 (2×4), J9: **8.5 mm deep** and sized from the measured bodies — a 1×N socket is
  (n−1)×2.54 + 2×1.7 mm long (8-pin 21 mm, 5-pin 13.5, 4-pin 11), the 2×4 is 11 × 5 mm, and 2.5 mm thick (5 mm for two rows) — + 0.25 mm clearance per side;
- the **male headers** J7 and J10 on a 6 mm pedestal (body 2.5 mm; length n×2.54).

**Use:** drop the sockets in with the **pin face down, pins up**; the pocket depth puts every pin face exactly on the plate's top surface.
Lay the PCB on the plate: it rests flat on that surface and is aligned by **six Ø2 posts** — one in every mounting hole of the PCB — with all 51 pins
already in their holes. The posts are **1.6 mm tall = the PCB thickness** (they never stand up above the board and cannot snap off). Solder the tails on the back in one pass. The **Ø7.6 scallops** on the two long edges let you get a finger under the
board, and each pocket has a **hole in the floor** to push a socket out again. There are no per-pocket labels any more (they cost print time and space): seven big windows are cut out of the plate instead (the largest is 31 × 17.8 mm, under the radar), leaving only the pockets, their walls,
the six posts and a 5 mm frame. A dot **beside** each pocket still marks the pin-1 end (offset perpendicular to the row, so it can never be mistaken for a pin
position), and the plate is marked **`v1.0 Sniffy pcb`** in the top corner (readable from above, i.e. from the side you solder on).

**Orientation - the jig is laid out like the board in your hand.** You solder on the **back** (the side with "Sniffy v1.0" on it), so the jig is
mirrored to match that view: **ESP32 on the left**, radar top right, display right, SCD40/SHT40 at the bottom - exactly as the board looks with the
text readable. (`SNIFFY_JIG_VIEW=front` builds the mirrored version if you ever want the other orientation.) The layout follows the board as you hold it: **ESP32 on the left**, radar top right, display right, SCD40/SHT40 at the bottom.

**Orientation - which side is which:** the PCB goes on with its **front (socket) side down**, so the sockets' pins project straight onto the
front-view positions the jig is built from: the ESP32 sockets are on the **right** (x ≈ +41), the display socket on the left (x ≈ −29) and the
SCD40/SHT40 sockets at the bottom - exactly as in the PCB front view. The jig's labels are engraved in that same front view and are readable
from above, while the *back* of the PCB (the side you look at while soldering) shows a mirrored silkscreen: go by the jig's labels, not by
the board's back print. Flipping a board does not reverse the order within a pin row, so only pin 1's end matters - hence the dot.
Watch out for the two traps: **J1 and J2 are both 8-pin rows** and **J3 and J9 are both 4-pin** - they fit in each other's pocket, so use the
labels. Quick self-check before soldering: the ESP32 rows must end up under the module's two header rows, pin 1 (the square pad) at the dotted
end next to the board edge.

Print flat, no supports, 0.2 mm layers, 3 perimeters; 15 % infill is plenty (the plate is mostly walls and floors). Compared with the first version the outline is
smaller, the floor is 1.6 mm instead of 2.0 and one window is cut out of the useless middle-left area. The part is watertight and all pockets/posts are checked to be clear;
our layer-by-layer checker flags 7 small 8 mm² "overhangs" in the first layers next to the floor holes — they are the Ø1.1 pin-1 dots and the
eject-hole rims, which any slicer prints fine (it is why the CI check skips this one file; PrusaSlicer reports no warnings).

## Header soldering jigs (`build_header_jigs.py`)
![header jigs](../docs/images/header-jigs.png)

```bash
cd hardware/freecad && /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_header_jigs.py   # -> ../stl/sniffy_header_jig_*.stl
```
One small plate per module (SCD40, SHT40, BH1750, DISPLAY, ESP32), so the **male headers** are soldered on straight. The LD2410C radar is
not included: it comes with its male header already soldered, so it needs no jig (its **socket** pocket in the carrier solder jig stays).
the header **stands on its long pins in an 8.1 mm deep pocket**, which puts the plastic body flush with the plate surface and holds it
square without a clamp; the short 2.9 mm pins stick up, the module lies flat on the plate with its holes over them, and you solder from above.
The locator walls are on every edge **except the one the header sits on** (so: right/top/bottom for the SCD40, left/right for the ESP32, …),
offset by 0.3 mm clearance; the ESP32's USB end gets 0.6 mm extra for its USB-C socket, and the **e-paper jig is U-shaped**: the plate is
open from 20 mm left of the module to its right end (where the white FPC connector and parts sit underneath), leaving 5 mm rails top and bottom.
Pockets are at the module's exact hole positions (from `board_geometry.json`), each has a small hole in its floor for a stray
solder blob, and the plate is marked with the module name.

**Orientation: the header is soldered on the module's COMPONENT side, so the module lies in the jig with its component side down.**
The plate therefore has clearance for the parts on that face (the rim next to the pockets stays as support):
| jig | parts on the underside → clearance in the plate |
|---|---|
| SCD40 | sensor lid 10.1 × 10.1, 6.5 tall, centre 15.6 mm from the header edge → **through opening** 11.2 × 11.2; R1/R2/C1 between header and lid → 1.0 mm recess |
| SHT40 | chip U1 (0.8) and R1/R2/C1 (0.6) → 1.2 mm recess over the interior (1 mm rim stays) |
| BH1750 | the sensor faces UP (to the light hole); the three small parts on the other side → 1.2 mm recess |
| ESP32 | component side down: SMD parts between the two header rows → **2.5 mm recess**; USB-C (3.4 tall, +x end) → **through opening** 6.9 × 15 mm (extends 0.9 into the USB-C) |
| DISPLAY | white FPC connector and parts from 20 mm → **U-shaped opening** to the right end, 5 mm rails top/bottom |

The ESP32 is soldered with its **header on the component side** (pins pointing the same way as the USB-C): plugged into J1/J2 the component side faces
the carrier and the USB-C sits in the 11.4 mm gap between the ESP32 PCB and the carrier (socket 8.5 + header 2.9), pointing at the right wall; its flat
back with the solder joints faces the front wall.

Print flat (as exported: floor on the bed), no supports, 0.2 mm layers — each jig is 9.6 mm thick (8.1 mm pocket + 1.5 mm floor) and prints in ~15 minutes;
the five fit on one plate. Checks: every pin inside its pocket, watertight, and our layer checker reports **no** unsupported features.

## Parts (v0.2, not printed yet) – all support-free
| STL | Print orientation | Material | Notes |
|---|---|---|---|
| `sniffy_front_shell` | front face down | white PLA/PETG | ~3 h 56 m; 0.2 mm layers, 3 perimeters |
| `sniffy_back_cover` | outer face down | white PLA/PETG | snap tongues print vertically |
| `sniffy_divider` | flat | PLA/PETG | slides between the guide rails on the side walls from the back |
| `sniffy_stand_yoke` | lying on its back edge (as exported) | **PETG** | arms press on the body (preload) |
| `sniffy_pivot_pin` | upright, head down | PETG/PLA | **print 2**; press fit in the yoke arms |
| `sniffy_stand_base` | flat, stud up | **PETG** | snap stud fingers flex; add felt feet |
| `sniffy_wall_bracket` | lying on its bottom face (as exported) | PETG | optional, instead of yoke + base; uses the same pins |
| `sniffy_cable_clip` | flat | PETG | optional, clips onto a yoke/bracket arm |

Check printability after every change:
```bash
pip install -r tools/requirements.txt
python3 tools/check_printability.py        # layer-by-layer support check of all STLs, exit code 1 on failure
```

## CI and releases
`.github/workflows/cad.yml` runs on every change under `hardware/` (and on pull requests / manually):
FreeCAD 1.1.3 (conda-forge) builds all parts → the model checks must pass (collisions, fits, tilt, retention, snaps, wiring) →
the support-free printability check must pass → the STLs, the `.FCStd` and the build log are uploaded as the `sniffy-stl` artifact.
Pushing a tag `v*` (e.g. `git tag v0.2.0 && git push origin v0.2.0`) also publishes a **GitHub release** with the STLs and a zip.

Note: the conda-forge geometry kernel segfaults on `makeOffset2D` of a circle face; the script shrinks circles directly (eye/nose of the logo).
Details and print times: [`../docs/enclosure.md`](../docs/enclosure.md) ("Printing").

## Engraved name
The name on the front plate is engraved by the script from `freecad/fonts/DejaVuSans-Bold.ttf` (DejaVu fonts, free licence, text in `freecad/fonts/LICENSE-DejaVu.txt`). A line-art sitting dog (from `freecad/logo_dog.py`, each curve engraved as a constant-width stroke) is engraved before the text. Parameters `logo_text`, `logo_size`, `logo_depth`, `logo_zc`, `logo_dog`, `logo_dog_h`, `logo_dog_stroke`, `logo_gap` at the top of `build_housing.py`. Note: calling `removeSplitter()` after the engraving makes the shell invalid, so the script does not.

## Docs images
`tools/render_docs.py` regenerates `docs/images/` from the STLs (needs `numpy numpy-stl pillow`). The component images use simplified preview models exported with
`SNIFFY_PREVIEW_DIR=/tmp/prev freecadcmd freecad/build_housing.py`, then `python3 tools/render_docs.py /tmp/prev`.

Design brief and open items: [`../docs/enclosure.md`](../docs/enclosure.md).
