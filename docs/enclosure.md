# Enclosure design brief

Tool: FreeCAD (parametric spreadsheet: panel size, wall thickness, tolerances). Material: PLA or PETG, white. Printer settings and tolerances get documented after the first print.

## Requirements
- Desktop standing, minimal, white; cable exits at the **rear** (Alpstuga-style). Number-first front like the Aranet4.
- **Tilt + swivel:** separate stand; friction pivot yoke (tilt) on a rotating base, so the LD2410's ~±60° beam can be aimed. Housing must be stable at all tilt angles.
- **Snap-fit, tool-free and repairable**; supportless where practical (not required).
- One housing for 2.9″ in v1. Later: open-frame debug variant, 2.13″.

## Airflow & thermal (answer to "what works best")
- Chimney layout: **cool air enters low (rear-bottom slots), passes the SCD40 first, then rises past warmer parts, exits through top slots.** The SCD40 sits at the intake, below and apart from heat sources.
- Separate SCD40 compartment with a wall toward the ESP32/LD2410/regulator and a small air gap; no heat conduction via shared PCB/mount.
- Slots (not holes) sized to keep out fingers/dust; the SCD40's membrane must not be blocked or sealed.
- Software offset to finish the job (`temp_offset`).

## Radar
- Plastic only. Thin, flat window ~1.5–2 mm, in front of the LD2410 antenna side, small air gap, no curved "lens". No metal, carbon or conductive filament nearby; keep the display (large flat conductor) out of the beam path.

## Light & LEDs
- BH1750 behind a small thin/diffused window, facing the room (placed away from window direction by orientation). Keep out reflections from the display bezel.
- No visible light at night: remove or mask module LEDs; add an inner opaque (black) barrier – white PLA is translucent.

## To measure before CAD
Display outline, active area and FPC position (calipers), ESP32-C3 SuperMini (keep its PCB antenna clear of walls close to metal and of the radar module), SCD40 and LD2410 board dimensions, USB-C connector position.
