# Measured dimensions of the sensor boards

Source: six caliper photos by the owner (round 33). The caliper display was off, so every value was read from the
caliper's mm ruler (calibrated on its 1 mm ticks) and the jaw faces. Parallax and a slightly tilted camera give about
**±0.3 mm** for jaw-limited values and **±0.7 mm** for positions read off the board. Convention: "header edge" is the board
edge that carries the pin header.

| Board | Size (mm) | Photos |
|---|---|---|
| SCD40 breakout (4-pin: SDA, SCL, VCC, GND) | 22.1 × 13.9 | 1, 2 |
| BH1750 GY-302 (5-pin, V322) | 18.4 × 14.1 | 3, 4 |
| HLK-LD2410C (5-pin: TX, RX, OUT, GND, VCC) | 22.0 × 16.0 (long side 22.0–22.6) | 5, 6 |
| SHT40 breakout (4-pin), **estimated** | 13.0 × 10.0 | photos of back and front (rounds 34–35) |

## SCD40 breakout
- Board 22.1 (along the header edge's perpendicular) × 13.9.
- Metal lid of the sensor: about 10.1 × 10.1 mm (matches the datasheet). Its centre is 15.6 mm from the header edge and about
  0.3 mm below the board centre line in the photo.
- Header: 4 holes, 2.54 mm pitch, row about 1.0–1.2 mm from the short edge.
- Passives R1, R2, C1 sit between the header and the sensor.

## BH1750 (GY-302)
- Board 18.4 (long, header edge to mounting holes edge) × 14.1.
- Header: 5 holes, 2.54 mm pitch, centred on the short edge, row 1.3 mm from the edge.
- Two mounting holes Ø3.4, 9.0 mm apart, centres 2.6 mm from the edge opposite the header and 2.5–2.7 mm from the long edges.
- Sensor (black package ≈ 3.0 × 1.6) on the header side of the board (the side with the silkscreen "BH1750 / V322"):
  centre 12.0 mm from the header edge, 6.6 mm from the long edge nearest the 0 mm jaw in photo 3 (board centre line is 7.05 mm,
  so the sensor is 0.4 mm off-centre). This closes the earlier "BH1750 front photo" blocker.

## HLK-LD2410C
- Board 22.0 × 16.0 (photo 6 is jaw-limited on the 16.0 side).
- 5-pin header along a long edge, pitch 2.54 mm, silkscreen order TX, RX, OUT, GND, VCC.
- Antenna patches on the component side, MCU in the middle, passives along the edges (modelled as `radar_part_list`, re-measured in round 68 from four photos; part heights estimated).

## SHT40 breakout (estimate from photos of both faces, no caliper)
- Scale from the 4 header pads (2.54 mm pitch = 219 px on the front photo): board 13.0 × 10.0 mm (±0.3).
- Header: 4 plated holes (pad Ø≈2.0, drill ≈1.0) along the 10 mm edge, row 1.2 mm from the edge, silkscreen SDA, SCL, GND, VIN.
- Chip U1 (≈ 2 × 1.6 mm with pads, 0.5 mm tall): 11.2 mm from the header edge (1.8 mm from the far end), 3.1 mm from the SDA-side
  long edge (1.9 mm off the centre line towards SDA).
- R1, R2 (10 k, 0603) and C1 sit 5–8 mm from the header edge, ≈ 0.6 mm tall.
- Round cut-out Ø3.3 mm in the far corner on the VIN side (2.1 mm from the long edge, 2.5 mm from the far edge): thermal break.
- Bare area for the cover's pressure blade: beside C1, 6.5 mm from the header edge, 3.2 mm off the centre line towards VIN.

## ESP32-C3 SuperMini (owner's measurements, round 39, side photos)
- PCB thickness ≈ 1.1 mm.
- PCB + white plastic header body ≈ 4.0 mm → header body ≈ 2.9 mm (the model's `HDR` is now 2.9 for all headers).
- Tail + solder blob + PCB + header body ≈ 6.0 mm → tail + blob stick out ≈ 2.0 mm beyond the component face.
- Pin rows run along the long edges of the board.
- USB-C + PCB = 4.5 mm → USB-C is 3.4 mm above the PCB; antenna + PCB = 2.2 mm → antenna 1.1 mm.
- **Side photo with ruler (round 41), read at 25.65 px/mm:** PCB 1.0–1.05 mm; header body 2.9 mm (below the PCB); pins reach 5.1 mm below the body (8.0 mm below the PCB); tallest solder blob + tail 2.2 mm above the component face; the metal part at the end of the board (USB-C) reaches ≈ 3.3 mm above the PCB. → `esp_t` 1.05, `esp_blob` 2.2.
- Estimate for every sensor board with soldered header: tail + blob stick out ≈ 1.5 mm beyond the PCB (`pin_lift`).

### SHT40 caliper photos (round 62)
Two photos with the board between the caliper jaws (ruler scale: 0.1 inch = 2.54 mm ticks): jaw gap along the long side ≈ 13.3 mm (13.8 mm counting ruler parallax), across the header edge ≈ 10.5–10.8 mm; the board does not quite touch the jaws. These are larger than the earlier pad-pitch estimate (13.0 × 10.0), which is why the first compartment was a little too small. The model now uses **13.6 × 10.7 mm** and a pocket clearance of **0.5 mm** (was 0.2); the chip (11.2 mm) and blade (6.5 mm) positions stay measured from the header edge. Photo-based values, ±0.3 mm: please measure the board once more with the caliper display on and tell me the exact numbers.

## How this is used
`hardware/freecad/build_housing.py` reads these values as the `scd_*`, `bh_*` and `radar_*` parameters.
