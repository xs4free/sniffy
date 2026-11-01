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
| D6 | Display: **WeAct 2.13″ b/w e-paper**, module PCB 72 × 30 mm, panel 59.2 mm wide at the left edge, active area starts ~6 mm from the left edge (owner measured) | active, supersedes the 2.9″ plan | Owner ordered the 2.13″; 2.9″ (296×128) dropped for now |
| D6b | Display cable: via the module's **small white 8-pin connector** on the **back** of the PCB (long side along the PCB width, 3 mm tall, right side 26 mm from the PCB edge seen from the back, **cable leaves towards the display side**) with a cable that ends in 8 female dupont connectors; the **2×4 pin header is not used** (not soldered) | active | Owner (verified). Removes the 16.5 mm dupont stack at the display; cable runs over the back of the module |
| D6c | Display window stays **centred** on the front (module is shifted ~5.7 mm inside the housing); body stays 94 mm wide | active | Owner chose centred over a smaller asymmetric body |
| D7 | No visible LEDs (Sniffy must be dark at night): mask/remove module LEDs, opaque inner barrier | active | Owner |
| D8 | Pressure: no BMP280 in v1; fixed altitude setting; HA pressure entity later | active | Benefit explained (≈ ±3–4 % CO₂ from weather) – plan §6 |
| D9 | Display content: CO₂ value, temperature, presence; no colour bands, no history; smiley in v2; connection-lost symbol | active | Owner |
| D10 | Display refresh: on meaningful change or on an interval; both adjustable from HA; never faster than 120 s | active | Owner; e-paper life |
| D11 | Keeps measuring and showing values when HA is offline; local "AIR ME!" threshold alert | active | Owner |
| D12 | Provisioning: compile with ESPHome, flash via USB (web.esphome.io), Wi-Fi from `secrets.yaml`; no captive portal, no fallback AP | active | Simplest; security |
| D13 | Security: encrypted API, **OTA encrypted with the API key (no OTA password, since round 25)**, no web server, secrets git-ignored | active | Owner: security is an important topic |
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
| D25 | Top vents above the ESP32 too; outlet area ≥ 0.6 × inlet area (layout now 20 front-to-back slots, see D32) | active (amended by D32) | Owner question: heat rises, ESP32 is at the top |
| D26 | SCD40 gets its **own chamber**: divider plate above it, own inlet (bottom + rear low) and outlet (rear high + side walls); the electronics compartment gets its own rear inlet above the divider | active | Owner request; keeps warm air away from the CO₂/temperature sensor |
| D27 | The divider is **removable** (separate plate sliding from the back between **guide rails standing on the side walls**, so the outer wall stays solid; wire notch open to the back) and the SCD40 chamber gets **extra slots in the side walls** (2 × 5, at the rear) | active | Owner request; service access, more air exchange |
| D28 | **Board retention:** LD2410C and BH1750 in lipped slide-in rails (BH1750 left, LD2410C right of it); ESP32 held by ledge + cap, rigid front lips and matching lips on the back cover; no part relies only on corner locators | active | Owner question 'how do they stay in place / rails?'. Owner confirmed: **keep the rails for the BH1750**; the **LD2410C does not use rails** (photo: header along the long edge, parts within ~1 mm of the edges) but a locating tray + cover pressure blade (its two Ø3.2 mounting holes stay unused; pegs/M3 screws were offered as alternatives). Previous corner brackets did not stop boards moving backwards; edge rails are impossible for the ESP32 because its pins/dupont occupy the long edges |
| D29 | Display module retention: 2 pressure blades on the back cover (bare top strip) + the divider as bottom stop + corner brackets; mounting holes unused | active | Owner's photo of the module back: bare strips known, parts ≤ 2 mm except the white connector (3 mm) |
| D30 | The name **"Sniffy"** is engraved (0.6 mm blind recess, never through the 2.0 mm front wall) below the display, DejaVu Sans Bold | active | Owner request; font vendored with its licence for reproducible builds |
| D31 | A **line-art sitting dog** (continuous-line wire style, facing the name) is engraved before "Sniffy", same 0.6 mm blind depth, 0.8 mm lines | active | Owner request, first as a head outline, then restyled after the owner showed a wire-art dog sculpture as the look to follow (not copied: mirrored, own ear/paw/tail). Drawn as splines in `logo_dog.py`, no third-party artwork |
| D32 | **All wall vent slots run front-to-back** (top and bottom slots turned 90°, columns instead of rows, same open area) so they are vertical slits when the shell prints front-face-down: no supports. ESP32 arms/ledge/cap extended to the front wall for the same reason | active | Owner request: print without supports. A `PRINT` overhang report was added to the script; remaining marginal overhangs are listed in `enclosure.md` |
| D33 | **Review fixes for support-free printing:** pivot pins became separate upright-printed parts; yoke prints lying on its back edge; swivel stud moved to the base (hollow 4-finger snap); 45° gussets under SCD40 posts and pivot bosses; divider rails and ESP32 rails run to the front wall; V-carved engraving; 1 mm chamfers on bed-side edges; 0.2–0.3 mm sliding fits | active | Full review: the yoke (stud under the plate) could not be printed at all; shell had 8 failing overhangs. Verified with PrusaSlicer + `check_printability.py` (0 failures, no warnings) |
| D34 | **Firmware review fixes:** `wifi.reboot_timeout: 0s`; BLE scan 300/320 ms; OTA encryption instead of password; `safe_mode`; "warming up..." screen and immediate first value | active | Offline requirement (D11) was broken by the Wi-Fi default; ESPHome warnings |
| D35 | **Cover snaps only (no screws/glue):** 4 tongues (left, right, top, bottom), 45° release ramps instead of a 90° catch, coin notch at the bottom edge | active | Owner: snapping strongly preferred. The old 90° catch in a blind groove could never be opened again (breaks "repairable"), and only the sides held |
| D36 | **Accessories:** wall bracket (same pins/holes, ±40° tilt, wall 25 mm behind the cover), cable strain-relief clip on the arm, BH1750 stop clip | active | Owner approved hardware suggestions 1 and 2 |
| D37 | **Firmware quick wins:** humidity + CO₂ trend arrow on the display; temperature offset (with Magnus humidity correction) and lux factor as HA numbers; pressure compensation from an HA entity (optional package, falls back to altitude); display pause while the room is empty; LD2410C tuning entities; diagnostics (Wi-Fi signal, chip temperature, reset reason, version); HA ventilation blueprint | active | Owner approved quick wins 1–7. Compiles (flash 74 %), blueprint validated with HA 2026.10 `check_config` |
| D38 | **CAD CI:** GitHub Actions builds all parts with FreeCAD 1.1.3 (conda-forge), fails on any model-check or printability failure, uploads STLs; `v*` tags publish a release with the STLs | active | Owner approved project 1. Verified locally with the same conda-forge FreeCAD (found + fixed a kernel segfault, missing `networkx` dependency); workflow lint-checked with actionlint; first GitHub run still to be watched |
| D39 | **v2 PCB, step 1:** carrier-board schematic (KiCad 10, generated from a pin map) with sockets for the same modules, bulk caps, I²C expansion; verified with KiCad ERC + netlist-vs-pin-map check. Layout waits for the v2 housing architecture (recommended: carrier behind the display) and for 3 pin orders to be verified | active (layout open) | Owner asked for project 3. A board cannot replace the v1 wiring in the v1 housing (modules on 3 planes), so the layout needs an architecture decision first |
| D40 | **v2 PCB decisions:** architecture A (one carrier behind the display), **JLCPCB assembles the SMD passives** (LCSC: C15008 ×2, C45783, C14663 ×3, C23162 ×2 DNP), modules stay socketed (THT, hand-soldered), **SCD40 on a thermally isolated strip of the board** (milled slot) | active | Owner, round 30. MLCC instead of electrolytics (2 × 100 µF for DC-bias derating) |
| D41 | **Tilt detents** instead of plain friction: 2 radial V-ridges per arm + ring of radial V-grooves in the body side walls, 9 clicks every 10° (−40..+40°), ~57 N·mm holding torque; same on the wall bracket. Pins stay smooth | active | Owner asked about ribs on the pins for click-adjusting; ribs on the pins cannot click (rigid boss, nothing flexes) and do not print well at 5 mm, the face detents reuse the arm preload |
| D42 | Doc renders show the e-paper with typical content (texture mapped onto the active area, masked by the window); geometry for the renderer comes from `hardware/freecad/render_meta.json` (written by the build) | active | Owner request |
| D44 | **SHT40 as main temperature/humidity sensor (round 34):** SCD40's T/RH become disabled diagnostics (CO₂ only); SHT40 (0x44, heater off, High precision) feeds `Temperature`/`Humidity` with the HA offset (default now 0, range −5..10) and Magnus RH correction. Housing: own compartment at the left end of the lower chamber, partition wall (x = −12) hangs under the divider (divider is printed turned over: fin up), rear vents split around it, own bottom/side vents, own divider wire notch and back-cover pressure blade. Board 13 × 10 mm estimated from the owner's photo (pad pitch as scale); chip position from the front photo (round 35) | active | Owner: SCD40 less accurate; wants the SHT40 in the lower half in its own compartment |
| D43 | **First print review (round 32):** (1) display window = the measured visible frame (50.3 × 25 mm minus 0.25), module orientation as built (header −X), firmware `display_rotation`; (2) BH1750: rails replaced by a locating pocket + back-cover pressure arm (soldered header blocked the rails), light window = Ø5 through-hole, stop clip removed; (3) ESP32: spring stick on the pin side; (4) SCD40: real size ≈ 21 × 13 mm, lies against the front wall chip facing the back, pressure arm from the back cover, old posts removed | active | Owner printed the shell and sent photos with a ruler |
| D24 | Shared nets (3V3, GND, SDA/SCL) are split with a **home-made dupont splitter: male pin headers soldered together** (owner) | active | Resolves open item O1. Housing space for the splitter(s) is not modelled yet |
| ~~D1a~~ | ~~MCU: ESP32-H2 SuperMini~~ | superseded by D1 | no Wi-Fi |
| ~~D6a~~ | ~~Display: WeAct 2.9″~~ | superseded by D6 | owner has the 2.13″ |
| ~~D2a~~ | ~~Solder wires directly to the ESP32-C3~~ | rejected (D2/D19) | owner does not want soldering |

## Assumptions to verify (not yet measured)
| Item | Assumption | Where it matters |
|---|---|---|
| WeAct 2.13″ back (owner's photo) | 4 mounting holes ≈ Ø3 at ≈ 66 × 24 mm; white connector ≈ 5.2 × 16 mm, 8 pins ≈ 2.0 mm pitch, right edge ≈ 25 mm from the end (owner: 26); parts on the back ≤ ~2 mm (inductor ≈ 1.8, FPC connector ≈ 2) in the right half; bare: top strip, vertical band between the connector and the parts, bottom strip | blades, divider band, connector stack |
| WeAct 2.13″ panel + frame | **measured from the owner's caliper/ruler photos (round 32, ±0.5 mm):** glass incl. tail 57.4 × 27.6 mm centred 1.1 mm towards the header end; visible frame 50.3 × 25.0 mm centred 2.8 mm towards the header end; PCB + e-paper 3.1 mm; **mounted with the header end towards −X** | window, module position |
| Display white connector | verified by owner: back of PCB, 3 mm tall, right side 26 mm from the PCB edge (back view), cable leaves towards the display side. **Assumed:** 5 mm deep, 12 mm long (along the width), vertically centred, plug 6 mm long | cable clearance (current stack: 3.5 mm behind the module, 6 mm bend) |
| ESPHome display model | `2.13inv2` (250 × 122); alternatives `2.13inv3`, `2.13in-ttgo-b74` | first bring-up |
| ESP32-C3 SuperMini | 22.52 × 18, 2 × 8 header, 3.2 mm parts on the top side (≤16 mm wide), USB-C at one short end, LED on GPIO8 | mount, pins |
| LD2410C | **from the owner's photo:** ≈ 22 × 16 mm, 5-pin 2.54 header on the component side along a **long** edge, ≈ 3.6 mm from one corner and ≈ 0.5 mm from the edge; regulator at one short edge, 4 pads (VIN … GND) at the other, crystal and other parts ~1 mm from the bottom edge; bare strip under the silkscreen text in the middle (used by the pressure blade); thickness assumed 1.0 | tray, blade, header stack |
| BH1750 (GY-302) | **verified from the owner's photo:** ≈ 13.8 × 18.2 mm (scale from the 2.54 mm header pitch, ±0.5 mm), 5-pin header on the short edge with the plastic on the label/back side, pins ADDR-SDA-SCL-GND-VCC, long edges free of components, **2 mounting holes ≈ Ø3.2, 9.0 mm apart, 2.5 mm from the long edges and 3.1 mm from the end opposite the header** (not used yet). Board thickness assumed 1.6 | rails/lips, option to use the holes |
| SCD40 breakout | **≈ 21 × 13 mm** (estimated from the dry-fit photo, ±1 mm; chip ≈ 10 mm square, pads on one short edge, bare strip between pads and chip) – exact numbers wanted | pocket, blade |
| Masses | housing from volume at 1.24 g/cm³, electronics typical | pivot height, friction |
| PETG arm flex | E ≈ 2000 MPa, μ ≈ 0.35 | tilt friction margin ×3.7 – test and tune `arm_preload` |
| Front skins | 1.2 mm radar skin and 0.5 mm light skin work | radar range, lux calibration |

## Open items
| ID | Item | Notes |
|---|---|---|
| O1 | ~~**Shared nets with dupont**~~ → resolved by D24; splitters go behind the display module (wiring.md); not modelled | 3V3 feeds 3 modules (SCD40, BH1750, display), GND 5, SDA/SCL 2 each, but one male pin takes one dupont connector. The ESP32 has 16 pins and the build needs 13 unique ones, so it fits, yet the shared nets need a splitter: 1→2 dupont splitter cables, a small perfboard hub, or stacking headers. Needs a decision and space in the housing. |

| O2 | ~~Display module retention in y~~ → resolved by D29 | |

| O3 | ~~v2 PCB architecture~~ → decided (D40); remaining: board outline from housing v0.3 | see `hardware/pcb/README.md` |
| O4 | Verify pin orders: ESP32-C3 SuperMini rows, SCD40 breakout, LD2410C header | before ordering any PCB |

## History (what was asked → what changed)
1. **Initial grill** (32 questions) → scope, wiring plan, display/refresh/offline behaviour, security, CAD, licence, BOM, v1 definition (D2–D23 in first form).
2. **Round 2:** ESP32-H2 has no Wi-Fi and the Thread border router does not cover the house → switch to ESP32-C3 SuperMini (D1). Apache-2.0 confirmed (D20). Committed.
3. **Round 3:** add Bluetooth proxy for Bermuda (D14); remove ESP32-H2; start FreeCAD design → parametric housing v0.1 (D15–D17).
4. **Round 4:** owner asked about wires and stability → wiring/dupont check and stand analysis added to the script; pivot moved to the centre of mass, arm preload, depth +2 mm (D18).
5. **Round 5:** LD2410C is 2.54 mm (D4); ESP32 must use headers + dupont, no soldering (D2/D19); display is the **2.13″**, 72 × 30, header at the right edge middle (D6) → housing v0.2: 94 × 76 × 30 mm, ESP32 vertical on the right wall, display module offset so the window stays centred, firmware layout for 250 × 122; this log created.
6. **Round 6:** the 2×4 display header is **not used**; the display is wired through its small white connector with a cable ending in 8 dupont connectors (D6b); panel 59.2 mm at the left edge, active area starts ~6 mm from the left (D6); centred window kept (D6c) → display module offset recalculated (5.7 mm), display-side connector stack reduced from 16.5 mm to 9 mm.
7. **Round 7:** owner verified the display connector: on the back, 26 mm from the edge (back view), cable leaves towards the display side; module thickness 3.1 mm, connector adds 3 mm → model updated (cable runs over the back of the module, no clash; previous right-edge risk resolved).
8. **Round 8:** images refreshed; a render with component models was requested. No redistributable 3D models were found (candidate repos have no licence or no model files), so simplified preview models were built from public dimensions (`SNIFFY_PREVIEW_DIR` export in `build_housing.py`, renderer in `hardware/tools/render_docs.py`). Building the illustration exposed open item O1.
9. **Round 9:** splitter will be home-made from soldered male pin headers (D24). Pressure sensor question answered: not needed (D8 confirmed; altitude figure in the plan corrected to ~1.5 % per 100 m).
10. **Round 10:** question whether the top needs ventilation → it already had 4 slot rows but none above the ESP32 and the outlet was only 0.38 × the inlet; now 10 rows (544 mm²), ratio 0.62 (D25). Real validation is the 48 h temperature comparison.
11. **Round 11:** SCD40 own chamber (D26): divider at z = 26 mm, wire slot, separate vent paths; cover tongues moved up 3 mm to clear the divider; pivot retuned to 39 mm (friction margin ×4.2).
12. **Round 12:** removable divider + side-wall slots for the SCD40 chamber (D27); chamber outlet 346 → 458 mm² (out/in 0.70); pivot unchanged at 39 mm, friction margin ×4.3.
13. **Round 13:** divider guides changed from grooves cut into the walls to rails above/below on the inner wall faces (solid outer wall); cover tongues raised 0.5 mm to clear the upper rails; slide-in path check added.
14. **Round 14:** retention review → D28. Radar/BH1750 order swapped so the taller board enters first; ESP32 lips on shell and cover; cover tongue shortened to 22 mm (clears the ESP32 ledge); slide-in path checks added for all three boards. Open: X-retention of the sliding boards at the open end is friction only.
15. **Round 15:** owner photo of the BH1750 recorded (size, pin order, mounting holes); decision: keep the rails, holes unused.
16. **Round 16:** LD2410C photo → rails do not work for it (header + parts at the edges). Replaced by a locating tray + cover pressure blade (D28 amended); header modelled along the long edge; component layout from the photo added to the model and renders.
17. **Round 17:** owner noticed the SCD40 board floated in the render: the posts had lips on top but **no ledge underneath** (bug, the model had the board unsupported). Ledges added under all four post positions; a `SUPPORT` gravity check now runs for every board (it flags the old SCD40, passes all five now).
18. **Round 18:** owner asked whether the divider can serve as the display's back stop → no: 0.6 mm gap, one height only, collision risk with parts on the module's back; display retention is an open item (O2).
19. **Round 19:** photo of the display module's back → real connector size (16 mm long), parts and bare strips in the model; display retention solved with 2 cover blades + divider (D29, O2 closed); `RETAIN` check added for all boards (cover on, divider in).
20. **Round 20:** owner asked what keeps the ESP32 from moving sideways / needing a blade → six-direction check added to the script, all blocked; no blade needed.
21. **Round 21:** engraved "Sniffy" on the front plate (D30); check confirms the recess does not reach the cavity (1.4 mm wall left).
22. **Round 22:** dog-head outline added before the name (D31); fixed an invalid-shell problem (`removeSplitter` after the engraving); eye/nose moved off the outline stroke.
23. **Round 23:** owner photo of a wire-art sitting dog → logo redrawn as a continuous-line sitting dog in that style, altered (mirrored, pointed ear, curled paw, up-curling tail); strokes are built as polygon outlines (FreeCAD's offset gave invalid faces); the ear is an open stroke because a closed ring was too small.
24. **Round 24:** vents turned front-to-back for support-free printing (D32); top outlet 544 → 560 mm², bottom inlet unchanged; overhang analysis added (73 → 69 shell overhang faces, mostly engraving floors); ESP32 arms/ledge/cap extended to the front wall. Not pushed to GitHub yet.
25. **Round 25 (full review):** printability verified for real (PrusaSlicer CLI + new layer-by-layer checker) → yoke was unprintable, 8 shell overhangs failed → D33; firmware review → Wi-Fi reboot bug, BLE/Wi-Fi starvation warning, OTA encryption, safe_mode, boot screen → D34; stale docs fixed (LD2410C, OTA, pivot height, stand, splitters).
26. **Round 26:** cover snapping reviewed (D35); wall bracket, cable clip, BH1750 stop clip added (D36); all 9 parts verified support-free (checker + PrusaSlicer, no warnings; cable clip lowered to 5 mm for bed adhesion).
27. **Round 27:** firmware quick wins + HA blueprint (D37).
28. **Round 28:** CAD CI + release workflow (D38).
29. **Round 29:** v2 PCB schematic (D39); open items O3/O4.
30. **Round 30:** pushed; CAD CI ran green on GitHub on its first run. v2 PCB decisions (D40): SMD passives with LCSC numbers, JLCPCB-only BOM export, SCD40 strip, architecture A.
31. **Round 31:** e-paper content in the front renders (D42); tilt detents (D41).
32. **Round 32:** first print: display offset (my model put the glass against one PCB end; the photos show it nearly centred, frame 2.8 mm off-centre, and the module sits header-end −X) fixed from the measurements and cross-checked against the old print (content cut ≈ 3 mm at +X, gap at −X); BH1750 rails → pocket + arm + through-hole; ESP32 stick; SCD40 resized and moved (D43). Open: exact SCD40 size, BH1750 sensor position (front photo).
33. **Round 33:** owner caliper photos of SCD40, BH1750 and LD2410C → all values stored in `docs/measurements.md`; SCD40 resized to 22.1 × 13.9 (chip 15.6 mm from the header edge), BH1750 to 18.4 × 14.1; LD2410C 22 × 16 confirmed; BH1750 sensor position found (12.0 mm from header edge). Model rebuilt, all checks pass, all parts support-free.
33. **Round 33:** caliper photos stored in `docs/measurements.md` (SCD40, BH1750, LD2410C).
34. **Round 34:** SHT40 added (D44). Open: PCB v2 schematic not updated yet (carrier needs SHT40 footprint or header), real-print test of the compartment.
35. **Round 35:** SHT40 front photo → chip position (11.2 mm from the header edge, 1.9 mm off-centre), small parts and pressure blade beside C1 set from the photo; chip height 0.8 mm. All checks pass.

## How this file is maintained
Every owner decision or correction is added here in the same commit as the change it causes. Risks live in `PROJECT_PLAN.md`, hardware details in `enclosure.md`.

