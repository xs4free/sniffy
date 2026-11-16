# Design references

| Project | What Sniffy took from it | Licence / how used |
|---|---|---|
| [Airtile](https://github.com/dbkcode331/Airtile) (dbkcode331) | Display behaviour: smart refresh (redraw only on a change that matters, partial refreshes, a full one every 20 updates), dark mode (no refresh below 1 lx, redraw when the lights come on), alert cells inverted white on black, total and daily refresh counters. Also the idea of walling the sensors off from the ESP32 (Sniffy: divider plate + own SHT40 compartment) | No licence file in the repository: used as a **design reference only**, nothing copied. Sniffy's implementation (`esphome/packages/display*.yaml`) is written independently |
| [PixelFonts](https://github.com/mcer12/PixelFonts) (mcer12) | 3D pixel fonts on the e-paper | MIT, vendored in `esphome/fonts/` with its licence |
| [Ambien-ESP32](https://github.com/mcer12/Ambien-ESP32) (mcer12) | Look of the 3D pixel fonts on e-paper (photo in the README) | Reference only |
| [Material Design Icons](https://pictogrammers.com/) | Trend and presence icons | Pictogrammers Free License, see `esphome/icons/LICENSE-MDI.txt` |
| Aranet4, IKEA Alpstuga | Looks (minimal, white) | Inspiration only |

## What Sniffy does differently from Airtile
- Sniffy has a small date/time top right (switchable, "Display clock"); like Airtile it redraws when the minute changes. The Home Assistant time is also used for the daily refresh counter.
- Refresh also reacts to presence changes, the CO₂ trend arrow and alert flips; `min_refresh_s` (default 120 s) still caps the refresh rate and the "pause when the room is empty" switch is kept.
- Sniffy has no replace-a-reading-by-an-HA-entity feature, no VOC/NOx/PM2.5 cells and fixed English labels.
