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
| SHT40 breakout (4-pin), **estimated** | 13.0 × 10.0 | photo of the back (round 34) |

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
- Antenna patches on the component side, MCU in the middle, passives along the edges (already modelled as `radar_part_list`).

## SHT40 breakout (estimate from a photo, no caliper)
- Scale taken from the 4 header pads (2.54 mm pitch = 251 px): board 13.0 × 10.0 mm (±0.3).
- 4 plated holes (pad Ø≈2.0, drill ≈1.0) along the 10 mm edge, row 1.2 mm from the edge, pin 1 about 1.0 mm from the corner.
- Round cut-out Ø3.3 mm near the far corner (2.1 mm from one long edge, 2.4 mm from the far short edge): thermal break or mounting hole.
- Silkscreen "SHT40" on the back. The sensor chip is on the other face; its position is **assumed** (centre 5 mm from the far end)
  until a photo of the front is available. Pressure blade position on the board is also assumed.

## How this is used
`hardware/freecad/build_housing.py` reads these values as the `scd_*`, `bh_*` and `radar_*` parameters.
