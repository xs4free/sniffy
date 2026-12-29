# Enclosure v2: housing around the carrier PCB

Second housing in this repo (the dupont version, [`enclosure.md`](enclosure.md), stays as it is). It is built around the carrier PCB in
[`hardware/pcb/`](../hardware/pcb/README.md): **one board, all modules plugged into sockets, no wires.**
Source of truth: `hardware/freecad/build_housing_v2.py`. Every position comes from `hardware/pcb/sniffy-carrier/board_geometry.json`, which
`gen_pcb.py` writes, so the PCB is the master and the housing follows it.

![front](images/housing2-front.png)
![inside, seen from the back: square posts, the brackets around the window, radar recess](images/housing2-inside.png)
![PCB with all modules fitted (simplified stand-ins), seen from the back; the USB-C plug leaves through the right wall](images/housing2-components-inside.png)
![on the v0.2 stand](images/housing2-stand.png)
![where every part sits in depth](images/housing2-heights.png)

Status: **modelled and checked, not printed.** Values marked *assumed* below are the first things to verify on a real part.

## Concept
- Outer size (W 94, H 76), pivot, side-wall detents, snap cover and the engraved dog + name are the same as v0.2, so **the v0.2 stand, pivot pins, wall
  bracket and cable clip are reused unchanged** (`sniffy_stand_*.stl`, `sniffy_pivot_pin.stl`, …). Only the shell and the cover are new — and the body is
  **5 mm thinner** than v0.2: D 25 instead of 30 (`Ds` 23, cover plate y 23…25). The back cavity only holds the solder joints (≤ 1 mm), so it is 3.9 mm deep
  (was 8.9); the snap tongues are shortened to 3.4 mm (`tongue_len`) to keep their grooves behind the PCB. The stand still fits (its arms only use y 2…18,
  the pivot is at y 10); the wall bracket gets 5 mm more standoff from the wall.
- The PCB sits parallel to the front wall on **six printed posts** (square shoulder + Ø2 pin through the board's mounting holes). The back cover
  clamps the board (0.2 mm gap, no screws) with **two square posts with a Ø2.6 pin hole** at (−6.0, 18.0) and (6.0, 55.5) plus **five plain square
  clamping pads** on empty PCB spots — see the posts paragraph below. The cover snaps on exactly like in v0.2.
- Every module is plugged into its socket on the PCB's front face and hangs in the cavity between the board and the front wall; the sockets fix them in
  x/z. **Corner brackets** on the wall (locating in x/z only) are printed only around the e-paper: its visible frame is just 0.25 mm wider than the
  window. No brackets around the other five modules (they were only needed before the carrier PCB): the Ø5 light hole over the BH1750 chip leaves about
  ±1 mm, the radar skin (20 × 14) and the USB-C port (13 × 7) about 1 mm. No clips, no pressure blades, no wires.
- The back cavity holds nothing but the solder joints (every part on the PCB is through-hole on the front face).

## Dimensions (y = depth from the outside of the front wall)
| Item | y (mm) | Note |
|---|---|---|
| inner face of the front wall | 2.0 | wall 2.0 mm |
| module PCB back face (fully seated) | 6.1 | = PCB front face − (socket **8.5** + male header body 2.9) |
| PCB front face | 17.5 | `stack_d` 15.5 mm behind the wall |
| PCB back face | 19.1 | 1.6 mm board |
| cover posts end | 19.3 | 0.2 mm gap: the board floats 0.2 mm between shoulders and cover |
| USB-C plug (11 × 7 mm, owner's cables) | 4.35 … 11.35 | centred on the SuperMini's USB-C (3.4 mm tall on the module PCB's component face at y 6.1 → centre 7.8) |
| USB-C port in the right wall | closed 13 × 7 mm hole, R1 corners, 45° lead-in, centred at y 7.85, z 63.6 | plug 11 × 7 + 1 mm in z only; front edge at y 4.35 as before, the rear 2 mm filled; the cable stays outside the case |
| cover inner face | 23.0 | cover plate 23 … 25 (body depth D 25) |

The script prints these as `GAP` lines. Wall-side surface of every module, with the model's numbers:
| Module | Distance to the wall's inner face | What it means |
|---|---|---|
| **WeAct e-paper** | glass 1.0 mm behind the wall | window has a **45° bevel on the outside** (1.0 mm), so the 3 mm tunnel does not hide the edges when seen from the side |
| **BH1750** | chip 1.6 mm | hole **Ø7.2** (was Ø5) = the dog's left eye; chip 1.6 mm behind the inner face, 3.6 mm to the outside → about **±45°** for a point on the chip (±55° incl. the 1.5 mm window). No recess: the dog's outline is 4.4 mm from the hole centre |
| **LD2410C** | antenna 3.1 mm | air gap to the 0.8 mm radar skin: **4.3 mm**. The module sits 1.5 mm inside the board's left edge (x −42.2, board edge −43.7) and **2.4 mm** from the inner side wall, so its 22.0–22.6 mm width always fits; 1.0 mm stays to the BH1750 even at 22.6 mm |
| ESP32-C3 SuperMini | header tails and solder blobs 0.85 mm | fitted component side down: the flat side faces the wall, its USB-C is between the module and the PCB |
| SCD40, SHT40 | PCB 2.5 mm | chips face the PCB, in the air that comes up through the bottom slits |

**Socket height is the knob.** The model uses **8.5 mm** sockets (the spec of the ones being ordered). A taller socket moves that module *closer* to the wall (11 mm: −2.5 mm);
`SOCK_OVERRIDE = {"LD2410C": 11.0}` re-computes the brackets and all checks. The radar profits most; the display must not go above ≈ 9.2 mm (glass would touch the wall).
`stack_d` can be reduced further as long as the ESP32's header tails keep ≥ 0.3 mm from the wall.

**Peeking dog (round 82, eyes equalised round 131):** the light hole is the BH1750's left eye and the dog's head is drawn relative to it (`logo_eye_gap`). The head sits **6.75 mm** right of the light hole (`logo_eye_gap` 13.5, was 15); the **right eye ring** has centreline radius 3.2 + 0.8 stroke = outer **Ø7.2**, the same as the light hole, mirrored about the head centre (xc ± 6.75), arc 75…355° (the highlight). The face outline keeps 0.37 mm to the Ø7.2 hole and the left ear is 0.35 mm clear of the 0.8 mm radar-skin step — the `LOGO vs radar skin` check measures the engraved volume inside the skin and requires 0 (the ear groove and the recess step are also at different depths: 0…0.6 vs 0.8…2.0).

**Radar distance to the front wall.** The module's antenna patches face the wall and sit **3.1 mm** behind it (4.3 mm to the outside through the 0.8 mm skin). At 24 GHz the wavelength is
12.5 mm, so a few millimetres of air barely matter: the plastic must be thin, flat, uniform and metal-free, which it is. Moving the module closer (a 11 mm socket → 2.3 mm air) gains
nothing measurable and risks a strong reflection right at the aperture plus a blind spot in the near field; more distance (10 mm) starts to cost range. So leave it.
**The display is mounted "upside down"** (header end at −X) because that is how it was built; the firmware's `display_rotation` handles it in the driver, so it costs exactly nothing:
the same number of pixels/bytes is sent per refresh, no extra RAM or CPU, and the e-paper's partial refresh behaves identically.

**Bulk capacitors:** C1/C2 are through-hole Ø8 mm, 3.5 mm pitch, ≤ 12 mm tall, in the forehead gap; their tops end 4.5 mm behind the wall's inner face. A 17 mm tall 470 µF would
poke through the front wall (16 mm is all there is) – see `hardware/pcb/README.md` for what to buy.

**Light sensor aperture (first measurements, then enlarged in round 131):** the BH1750 (the 6-pin SMD chip with the clear window above the "BH1750" silkscreen) sees the room
through a hole in the 2.0 mm front wall with 1.6 mm of air to the chip (3.6 mm total). With the original **Ø5** hole only light within about **±35°** of the front normal reached a
point on the chip: fine for a diffusely lit room but it cut most of an overhead lamp out of a vertically standing device — the owner's readings dropped from 111 lx (bare) to 11 lx
(in the housing). The chip is centred under the hole (12.0 mm from the header edge = 10.6 mm from the pin row, checked against the module photo). The hole is now **Ø7.2** (the
same as the dog's right eye ring, so both eyes look alike): **±45°** for a point on the chip (±55° incl. the 1.5 mm window) → **sin² 45° / sin² 35° ≈ 1.5×** more light on
diffuse illumination, and less tube clipping of oblique rays (the bigger opening). **No wall recess:** the dog's face outline runs 4.4 mm from the hole centre and the radar skin
sits right behind the left ear, so thinning the wall around the hole would cut the engraving; an earlier Ø8 + recess attempt was reverted (it touched the outline).
Because the aperture is still finite, expect the reading to stay below a bare sensor — tilt the device up on the stand (±40°) for ceiling light and calibrate with the
*Illuminance calibration factor* in HA if you want room-lux values (note `dark_lux`, the dark-mode threshold, is compared with the calibrated value).

**Six mounting posts** (square shoulder, **6.5 × 6.5 mm**, + Ø2 pin in a Ø2.2 hole; the pin only locates - the shoulder and the cover post carry the load) carry the PCB:
(−40.5, 8.0), (−6.0, 18.0) and (42.5, 12.0) along the bottom edge, (42.0, 45.0) in the right middle, and **(−42.0, 47.0) left of the display** and **(6.0, 55.5) above the
display, right of the BH1750**. The display area was the largest unsupported span, so these two stiffen exactly there.
The posts of the front shell **and** the back cover are **square** (owner: easier and sturdier to print): 6.5 mm side = 42 mm² of cross-section against 28 mm² for the old Ø6 round shoulder, with flat faces.
**Front-shell posts are unchanged** (owner: they are good). **Back-cover posts, after the first print:** the four posts at mounting holes near the
edges (at (−40.5, 8.0), (42.5, 12.0), (42.0, 45.0) and (−42.0, 47.0)) are **removed** — being so close to the side walls, the square posts at
(42.5, 12.0), (42.0, 45.0) and (−42.0, 47.0) even dipped 0.4–1.15 mm into the side walls, so the front shell's rim hit the posts before the snap
arms could engage and the cover could not be closed. The two interior posts at (−6.0, 18.0) and (6.0, 55.5) stay (square, with the Ø2.6 pin hole).
The clamping that moved inwards: **five plain square pads** (6.5 × 6.5 mm, flat on the PCB's back at the same 0.2 mm gap, no hole) at
**(−20, 27), (28, 30), (28, 50), (−18, 54.5)** and **(−34, 54)** — all on empty PCB spots: no socket pin, through-hole lead or mounting pin behind
them (checked against `board_geometry.json`), and clear of the cover vents and snap arms. The four unused pin tips at the removed holes simply
stand uncovered in the back cavity.
The post at **(42.0, 45.0)** is capped at **6.0 mm in x** (6.0 × 6.5): the display module's right edge is at x 38.8 (0.2 mm gap, same as before). A round Ø7 shoulder
touched the display glass at (6.0, 55.5) (0.9 mm³, checked); the 6.5 square keeps 0.5 mm there and at (−6.0, 18.0). Ø3 pins would not fit at the two posts that sit 1.7 mm
from a board edge; bigger pins add no strength anyway - they only locate. The back cover's pads and two pierced posts clamp the board from behind with a 0.2 mm gap – that is what
really holds it (no screws).
**Locating pins, after the first print:** only **three** of the six front-shell posts carry their Ø2 pin — **(−6.0, 18.0), (−42.0, 47.0) and (6.0, 55.5)** (a non-collinear
triangle). The pins at (−40.5, 8.0), (42.5, 12.0) and (42.0, 45.0) broke off during the owner's first assembly and are not needed: the three remaining pins locate the board in
x/z, the six square shoulders and the cover pads hold it. The other three posts are plain square shoulders. Front-shell posts are otherwise unchanged (owner: they are good).
**Side snap tongues lower:** the two side tongues of the cover snap (and the blind grooves in the shell side walls) sit lower than in v0.2: centre z = 32 (`tongue_dz = -6`), arm
z 21..39. They used to be buried under the square carrier posts at (42.0, 45.0) and (−42.0, 47.0) (z ≥ 41.75); now the full 14 mm side tongues (bump z 32..38) are clear of them.
The top/bottom tongues are unchanged.

**Depth (D 25, was 30):** the back cavity held 8.9 mm of air behind the PCB while the solder joints stick out at most 1 mm. The body is now 25 mm deep
(`Ds` 23): the back cavity is 3.9 mm, the cover's clamping posts are 3.75 mm long instead of 8.75, the rear vent slits in the top/bottom walls are 2 mm
long (was 7.6). The side snap tongues are 3.4 mm deep (`tongue_len`; front face at y 19.6, 0.5 mm behind the PCB's back face at 19.1) and their
grooves sit at y 19.3…21.6 with 1.4 mm wall behind them. Everything on the front side (window, light hole, radar skin, USB-C port at y 7.85, pivot at
y 10) is unchanged.

**Display support (new part `sniffy2_disp_support.stl`):** the e-paper hangs on its 2×4 socket at one end only. A **U-shaped** printed wall (3.0 mm thick)
stands on the carrier in the gap behind the module: the base bar at the module's right end (x 35.8, z 22.7…50.8) presses on the module's PCB back face
and has **two Ø3 × 2 mm pins** into the module's **two holes at its right end** (z 24.75 / 48.75; through the 1.6 mm module PCB, 0.4 mm proud, small
tip chamfer); the two legs run under the module's top and bottom edges (z 22.7…25.7 and 47.8…50.8) from the bar to the module centre (x 2.8), so they
support **half the e-paper**. Printed carrier-side down it now stands on a 34.5 × 28 mm U footprint instead of a 2.5 mm wide blade (the first print
fell over). It is trapped between board and module and located by those holes (no glue). Position assumes Ø3 holes 66 × 24 mm apart (u = 69 mm from the
header end): if that differs, change `_sup_x` / `_sup_z`. Push it in from the back.

**Display header recess (after the first print):** the e-paper's 2×4 header is soldered on the panel side and its solder joints stick out a little further than the glass, so they
hit the front wall and pushed the display off the wall at the left end. The inner face of the front wall is now pocketed to **0.8 mm** (`disp_header_skin`) over
**x −33.7…−26.6, z 30.7…42.8** (7.1 × 12.2 mm, around the header pins, left of the window; `disp_header_clear` 1.0 mm); the outer face stays flat and white. The glass can now
sit at its nominal 1.0 mm from the wall.

## USB-C
There is no USB-C port on the PCB any more: **the cable plugs into the ESP32's own USB-C**, which points at the right wall at the height z = 63.6. The SuperMini is fitted **component side down**
(header soldered on the component side), so its USB-C sits between the module and the PCB and its flat side with the header tails faces the front wall. The plug goes through a **closed, rounded hole in the right wall** — no slot, no cable channel: the overmould passes through the wall and the cable stays outside.
The hole is **13 × 7 mm** (plug 11 × 7: 1 mm margin in z, none in y; it was 13 × 9) with **R1 corners** and a **45° lead-in** on the outside, centred at
y 7.85 / z 63.6 (if the CAD kernel cannot build the lead-in loft, the script falls back to a straight cut and says so). The front edge stays where it
was (y 4.35) and the rear 2 mm is filled (owner's first print: the 9 mm hole had spare room at the back only). The old R2.5 corners would pinch the
plug's corners in a 7 mm deep hole (at the plug's 11 mm height the hole was only 8 mm wide at the y edges), hence R1. In print orientation its roof is a
11 mm bridge, which is fine (the checker allows 15 mm) - that is why it can be a real hole instead of a slot.

Why up there: a straight plug cannot leave downwards (the stand's base is only ~10 mm below the body) and a plug lower on the side would hit the stand arm as soon as the body tilts.
**Above the pivot the plug stays clear of the arm at every angle** (checked −40…+40° in 5° steps; plug 19.2 mm from the pivot axis). The same cable powers, flashes and updates the ESP32.
The ESP32 has no corner brackets (its socket fixes it and the USB-C port has ±1 mm margin); earlier the two left ones existed because the right ones were in the plug's way.

**USB-C port test piece:** `hardware/stl/sniffy2_usb_port_test.stl` is a 5 × 22 × 14 mm cut-out of the right side wall around the port, cut from the finished shell and printed in the same orientation (front face down, no supports). The front wall is included as the datum: its outer face is the bed (y = 0 in the body frame), so the hole's front edge sits **4.35 mm above the bed**, the hole is 13 mm wide (z) × 7 mm high and the rear edge is at 11.35 mm. Print this first to check the plug fit without printing the whole front shell.

## Parts (all support-free, checked with `hardware/tools/check_printability.py`)
| STL | Print orientation | Material | Mass (solid estimate) |
|---|---|---|---|
| `sniffy2_front_shell` | front face down | white PLA/PETG | 36 g (29.3 cm³) |
| `sniffy2_back_cover` | outer face down | white PLA/PETG | 18 g (14.3 cm³) |
| `sniffy2_disp_support` | carrier side down (as exported) | white PLA/PETG | 4 g (3.1 cm³): U with two Ø3 × 2 mm pins in the e-paper's Ø3 holes, 24 mm apart |
| `sniffy2_usb_port_test` | front face down (like the shell) | white PLA/PETG | 1 g (0.6 cm³): USB-C port check piece |
| stand, pivot pins, wall bracket, cable clip | unchanged, see [`enclosure.md`](enclosure.md) | PETG | – |

Print times are not measured yet (the shell is a little lighter than v0.2's 3 h 49 m).

## Print settings (slicer)
The model is designed and checked for **0,2 mm layers at 45°** (`hardware/tools/check_printability.py` slices at 0,2 mm); the thinnest features are the radar skin
(0,8 mm = 4 layers), the snap bumps (0,6 mm = 3 layers) and the grooves (0,9 mm).

| Setting | Value | Why |
|---|---|---|
| Layer height | **0.2 mm** (0.15 mm optional, 0.1 mm only for the engraving) | 0.2 is the fastest and matches the printability check; 0.15 gives slightly crisper bevels/letters/detents (+30-40 % time). The V-engraved dog + "Sniffy" is modelled in six 0.1 mm steps: at 0.2 mm it becomes 3, at 0.15 mm ~4, at 0.1 mm exact 6 |
| Infill | **20 %** grid / gyroid / cubic (15-25 % all fine) | almost everything is a 2.0-2.4 mm wall filled by the perimeters; infill only matters in the 6.5 mm square posts, the pivot bosses and the snap roots |
| Perimeters | **3** (0.4 mm nozzle = 1.2 mm); 4 makes the 2.0 mm walls nearly solid | more useful for stiffness than a higher infill % |
| Top/bottom solid layers | 4-5 (0.8-1.0 mm) | with 3 perimeters the 2.0-2.4 mm walls become effectively solid |
| Nozzle / extrusion width | 0.4 mm / 0.4-0.45 mm | |
| First layer | 0.2 mm (0.25 for adhesion) | large flat first layer, **no brim** needed; a 3 mm brim is only useful for the tiny `sniffy2_disp_support` |
| Orientation | **as exported** (front shell front face down, back cover outer face down, display support flat side down) | **no supports** (checked layer by layer) |
| Bridges/cooling | normal cooling; the USB-C port in the right wall is an 11 mm bridge (limit 15 mm) | fine at 0.2 mm |
| Material | **white PLA or PETG** | PLA is fine for the snap arms (they bend in the plane, not across the layers); PETG is tougher and more forgiving for repeated opening; stand parts PETG. The colour does not change the BH1750 reading: the sensor looks through the **open Ø5 hole**, so the light is direct and the lux factor is ≈ 1 (see [enclosure.md](enclosure.md)); white only reflects a little more oblique light in the bore and is slightly translucent, black would be marginally more light-tight — neither is needed |

## Assembly
1. **Solder the header onto the ESP32's component side**, then plug it into J1/J2 *component side down* (flat side with the tails towards the front wall). Flash it first on the bench (or later through the side cable).
2. Plug all modules into the PCB's sockets, fully seated (the male header body rests on the socket). Pin 1 and the orientation of every module: see the paper test in
   [`hardware/pcb/README.md`](../hardware/pcb/README.md).
3. Slide the PCB with all modules into the shell **from the back** (checked in the model: `SLIDE-IN … clear`): the display and the BH1750 enter their corner brackets, the six pins find the
   mounting holes. Press until the board rests on the post shoulders. Then push the display support in from the back, between the board and the e-paper's right end, its two
   pegs into the module's holes.
4. Plug the USB-C cable into the ESP32 through the side notch, close the cover (4 snap arms, coin notch at the bottom edge to open it again).

## Buttons / expansion (round 87)
There are **no buttons in the housing** any more: the separate button board and the two printed caps are gone (a second PCB made the order twice as expensive). The three free
ESP32 pins (GPIO2, GPIO8, GPIO9) plus GND are on header J10 on the carrier instead, in the free area below the display; if something is added there later it can be wired through
the existing vent gap, or the front wall below the window can get a hole then.

## Airflow
The front cavity (between the wall and the PCB) is a chimney: **intake slits in the bottom wall** (under the SHT40 and SCD40), **outlet slits in the top wall** (above radar, BH1750 and ESP32);
269 mm² in, 296 mm² out. The PCB's two slots around the sensor tongues let a little air through to the back, which has its own slits in the top/bottom walls and 3 + 3 rows in the cover.
All slits run front-to-back (vertical slits when printed). The two sensor tongues carry no copper pour, so heat from the ESP32 side can only creep through a few traces.
The temperature offset in the firmware stays; validate with a 48 h comparison.

## What the script checks (`build_housing_v2.py`, also in CI)
- PCB, sockets, the through-hole parts, every module and the USB-C plug do not touch the shell or the cover (`INTERFERENCE …`, must be 0).
- The whole PCB with all modules slides in from the back without touching the shell (`SLIDE-IN`).
- The plug against the stand arm over the tilt range, and its distance to the pivot (`PLUG`, `TILT`).
- Every module's distance to the wall (`GAP`), the vent areas, the logo engraving, `valid=True` for both parts.
- CI also runs the layer-by-layer printability check on both STLs: **0 failing features**.

## Verify on the first print (assumptions)
1. **Socket + module stack** (8.5 + 2.9 = 11.4 mm): measure a real socket with a module plugged in; change `socket_h` / `hdr_body` and `stack_d` if it differs.
2. **Radar air gap 4.3 mm** to the skin: test the detection range; if poor, a taller socket for the LD2410C (`SOCK_OVERRIDE`) or a thinner skin.
3. **USB-C plug overmould:** the notch is sized for 11 × 7 mm (your two cables) with 2 mm play: 15 mm wide, open to the back edge, 1.5 mm clear in front of the plug.
4. **ESP32 header height**: the model assumes the header body (2.9 mm) is on the component side and the tails/blobs are 2.2 mm (your measurement); the tails then stand 0.85 mm from the wall.
5. **Light sensor** field of view and lux factor (same calibration as v1).
6. The corner brackets (display only) leave 0.25 mm around the board; if the display sits visibly off in the window, open the bracket a little with a knife or shift the module. The light hole is placed over the chip (Ø5; about ±1 mm margin) and does not need a bracket.
7. Pins of the six posts are Ø2.0 in Ø2.2 holes; the board is also held by the cover posts, so the pins only locate.

## Changes from v0.2
No dupont wires, splitters, rails, lips, ESP32 spring arm, sensor clips, display blades, divider plate or SHT40 partition. New: six square carrier posts, corner brackets only
around the window, window bevel, USB-C side notch, cover clamp posts, new vents. The stand and the exterior (dog, name, window, light hole, radar skin) are unchanged.
