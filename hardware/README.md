# Hardware

| Path | Content |
|---|---|
| `freecad/build_housing.py` | **Source of truth.** Parametric FreeCAD script (parameters at the top) that builds all parts, runs fit/interference checks and exports STL |
| `freecad/sniffy_housing.FCStd` | Generated FreeCAD document: assembled view + component mock-ups (`MOCK_*`) + `Parameters` sheet |
| `stl/` | Generated print files, already in print orientation |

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

## Parts (v0.2, untested – not printed yet)
| STL | Print orientation | Material | Notes |
|---|---|---|---|
| `sniffy_front_shell` | front face down | white PLA/PETG | vent slots are front-to-back vertical slits: no supports for them; see "Printing without supports" in `docs/enclosure.md` for the few marginal spots; 0.2 mm layers, 3 perimeters |
| `sniffy_back_cover` | outer face down | white PLA/PETG | snap tongues print vertically |
| `sniffy_divider` | flat | white PLA/PETG | slides between the guide rails on the side walls from the back; 4 perimeters, watch warping |
| `sniffy_stand_yoke` | plate down | **PETG** (arms flex to snap onto the pivots) | pins print horizontally |
| `sniffy_stand_base` | flat | any | add self-adhesive felt feet |

## Engraved name
The name on the front plate is engraved by the script from `freecad/fonts/DejaVuSans-Bold.ttf` (DejaVu fonts, free licence, text in `freecad/fonts/LICENSE-DejaVu.txt`). A line-art sitting dog (from `freecad/logo_dog.py`, each curve engraved as a constant-width stroke) is engraved before the text. Parameters `logo_text`, `logo_size`, `logo_depth`, `logo_zc`, `logo_dog`, `logo_dog_h`, `logo_dog_stroke`, `logo_gap` at the top of `build_housing.py`. Note: calling `removeSplitter()` after the engraving makes the shell invalid, so the script does not.

## Docs images
`tools/render_docs.py` regenerates `docs/images/` from the STLs (needs `numpy numpy-stl pillow`). The component images use simplified preview models exported with
`SNIFFY_PREVIEW_DIR=/tmp/prev freecadcmd freecad/build_housing.py`, then `python3 tools/render_docs.py /tmp/prev`.

Design brief and open items: [`../docs/enclosure.md`](../docs/enclosure.md).
